# 주행 모델 (NvidiaModel) PC 학습: aicar/aicarA.ipynb 와 같은 모델·설정, aicar/dl.py 기본값(Z 키)과 같은 분할
# 실행: python train_local.py <wayA_*.zip> <결과 폴더>
#       EPOCHS=300 PATIENCE=30 (기본, 노트북과 같음). PATIENCE 를 크게 주면 조기 종료 없이 끝까지 학습
# zip 안의 wayA_1/, wayA_2/ ... 폴더를 합침 (n 번째 폴더는 사진 번호에 1000*n 을 더해 겹치지 않게)
import glob, os, shutil, sys, time, zipfile
import cv2, numpy as np, torch, torch.nn as nn, torch.optim as optim
from sklearn.metrics import mean_squared_error, r2_score

ZIP, OUT = sys.argv[1], sys.argv[2]
EPOCHS, LR, VT_RATE = int(os.environ.get("EPOCHS", 300)), 0.001, 0.2  # dl.py 기본값
PATIENCE = int(os.environ.get("PATIENCE", 30))  # 노트북 30
BINS = [(-99, -47), (-46, -22), (-21, -6), (-5, 5), (6, 21), (22, 46), (47, 99)]  # dl.py A~G

# 1. 폴더 합치기: n 번째 폴더는 번호에 1000*n 을 더해 겹치지 않게
src, data = os.path.join(OUT, 'src'), os.path.join(OUT, 'wayA')
os.makedirs(data)  # 결과 폴더가 이미 있으면 FileExistsError 로 멈춤 (덮어쓰지 않음)
zipfile.ZipFile(ZIP).extractall(src)
for k, d in enumerate(sorted(os.listdir(src))):
    for f in glob.glob(f'{src}/{d}/P*__*.png'):
        n = os.path.basename(f)
        shutil.copy(f, f'{data}/P{int(n[1:5]) + 1000 * k:04d}{n[5:]}')
files = sorted(os.path.basename(f) for f in glob.glob(f'{data}/*__?[0-9][0-9].png'))
assert files, '사진(P0001__+12.png 꼴)이 없습니다'

# 2. dl.py fileSep/split: 구간마다 0번 T, 1번 V, 2번 E, 나머지는 VT_RATE 로 V/T
T, V, E = [], [], []
for lo, hi in BINS:
    S = [f for f in files if lo <= int(f[-7:-4]) <= hi]
    for i, f in enumerate(S):
        (T if i == 0 else V if i == 1 else E if i == 2 else V if i < int(VT_RATE * len(S)) + 2 else T).append(f)
ang = lambda L: [int(f[-7:-4]) for f in L]
print(f'사진 {len(files)}  훈련 {len(T)}  평가 {len(V)}  시험 {len(E)}')

# 3. 노트북 NvidiaModel 그대로
class NvidiaModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.layer1 = nn.Sequential(
            nn.Conv2d(3, 24, 5, 2), nn.ELU(True), nn.Conv2d(24, 36, 5, 2), nn.ELU(True),
            nn.Conv2d(36, 48, 5, 2), nn.ELU(True), nn.Conv2d(48, 64, 3), nn.ELU(True), nn.Dropout(0.2),
            nn.Conv2d(64, 64, 3), nn.ELU(True))
        self.layer2 = nn.Sequential(nn.Dropout(0.2), nn.Linear(18 * 64, 100), nn.ELU(True),
                                    nn.Linear(100, 50), nn.ELU(True), nn.Linear(50, 10), nn.ELU(True))
        self.layer3 = nn.Sequential(nn.Linear(10, 1))
    def forward(self, x):
        return self.layer3(self.layer2(self.layer1(x).view(x.shape[0], -1)))

def load(L):
    x = np.stack([cv2.imread(f'{data}/{f}') / 255 for f in L]).astype(np.float32)
    return torch.from_numpy(x).permute(0, 3, 1, 2).contiguous(), torch.tensor(ang(L), dtype=torch.float32)[:, None]

torch.manual_seed(0)
dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
(xt, yt), (xv, yv), (xe, ye) = load(T), load(V), load(E)
xt, yt, xv, yv = xt.to(dev), yt.to(dev), xv.to(dev), yv.to(dev)
model = NvidiaModel().to(dev)
opt, crit = optim.Adam(model.parameters(), lr=LR), nn.MSELoss()
best, wait, ckpt, hist = np.inf, 0, f'{OUT}/_wayA_model_check.pt', []
t0 = time.time()
for ep in range(1, EPOCHS + 1):              # 노트북처럼 한 번에 전체 배치, 조기 종료 patience 30
    model.train(); opt.zero_grad(); loss = crit(model(xt), yt); loss.backward(); opt.step()
    model.eval()
    with torch.inference_mode(): vl = crit(model(xv), yv).item()
    hist.append((loss.item(), vl))
    if vl < best: best, wait = vl, 0; torch.save(model.state_dict(), ckpt)
    else:
        wait += 1
        if wait >= PATIENCE: break
print(f'에폭 {ep}에서 멈춤, 최소 평가 손실 {best:.1f} (에폭 {int(np.argmin([h[1] for h in hist])) + 1}), {time.time() - t0:.0f}초')

# 4. 시험(E) 사진으로 확인 (노트북 resultShow 와 같은 지표)
model.load_state_dict(torch.load(ckpt)); model.eval()
def evalset(name, x, y, L):
    with torch.inference_mode(): p = model(x.to(dev)).cpu().numpy().ravel()
    y = y.numpy().ravel()
    print(f'{name}: MSE {mean_squared_error(y, p):.1f}  R2 {r2_score(y, p):.2%}  평균 절대 오차 {np.abs(y - p).mean():.1f}도')
    return p
evalset('훈련', xt.cpu(), yt.cpu(), T); evalset('평가', xv.cpu(), yv.cpu(), V)
p = evalset('시험', xe, ye, E)
for f, a in zip(E, p): print(f'  {f}  정답 {int(f[-7:-4]):+3d}  예측 {a:+6.1f}')
np.save(f'{OUT}/hist.npy', np.array(hist))
