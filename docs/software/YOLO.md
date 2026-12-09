# 주행 + YOLO 동물·사람 탐지

차 한 대에서 주행 CNN(조향)과 YOLO 탐지를 함께 돌림. 갱신 2026-12-08.

- 탐지 모델: YOLO26n 5클래스. 0 `person` 사람, 1 `water_deer` 고라니, 2 `wild_boar` 멧돼지, 3 `pheasant` 꿩, 4 `teddy_bear` 시연용 곰인형(2026-12-09 추가)
- 예전 3클래스 모델(`person / roe_deer / wild_boar`)과 그 학습 자료(`yolo/` 폴더)는 2026-12-08에 삭제함
- 실행 명령과 데이터 위치는 [tankgirl/README.md](../../tankgirl/README.md), 학습·평가 순서는 [tankgirl/models/detection/README.md](../../tankgirl/models/detection/README.md)가 원본임. 이 문서는 전체 흐름과 키만 정리함

```
[Pi]    gtank.py           2 탐지 모드(또는 [M])로 녹화 → data/detect/raw/<이름>_<월일>_v<번호>/*.jpg
[Pi]    label.py           상자 그리기 → label.py --zip → data/detect/<이름>_<월일>_v<번호>.zip
[PC]    datasets/animals   zip 을 기존 데이터셋에 합침 (이전 pi_ 파일은 먼저 지움)
[Colab] train_colab.ipynb  학습 → best.pt → evaluate.py 로 클래스별 recall 확인 → NCNN 변환
[Pi]    autotank.py wayA   models/detection/animal_yolo26n_ncnn_model/ 을 읽어 주행 + 탐지
```

## 1. 사진 모으기 (Pi)

```
cd ~/tankgirl
sudo python3 gtank.py        # 시작할 때 "2. 객체 탐지 이미지 수집" 선택 (프로젝트 이름 없어도 됨)
```

- 주행 사진(1번 모드)은 차선 영역만 200x66으로 줄인 것이라 탐지 학습에 쓰지 않음. 탐지용은 2번 모드로 찍음
- 2번 모드는 시작할 때 사진 이름을 묻고(예: `doll`, 엔터 = `pi`), 카메라 화면 전체(640x480)를 `data/detect/raw/doll_1209_v1/<시각>.jpg`로 저장함. 실행마다 번호가 하나씩 올라간 새 폴더에 저장함
  - `[P]` 또는 마우스 가운데 버튼: 1장
  - 마우스 왼쪽 버튼(녹화): 1초마다 1장(`DETECT_SHOT_SEC`), 오른쪽 버튼: 멈춤
- 동물 모형이나 사람이 화면에 보일 때 찍음. 낮·밤(IR), 가까이·멀리, 여러 각도로 고르게 모음

## 2. 라벨링 (Pi 안에서)

```
python3 label.py                                  # sudo 없이. 아직 안 한 사진부터 (껐다 켜면 이어서)
python3 label.py data/detect/raw/doll_1209_v1     # 그 폴더 사진만
```

| 키 | 하는 일 |
|----|---------|
| 마우스로 끌기 | 상자 그리기 (지금 고른 클래스로) |
| `0`~`4` | 클래스: 0 `person` 사람(노랑), 1 `water_deer` 고라니(초록), 2 `wild_boar` 멧돼지(빨강), 3 `pheasant` 꿩(파랑), 4 `teddy_bear` 곰인형(보라) |
| `Z` / `C` | 마지막 상자 지우기 / 이 사진 상자 모두 지우기 |
| `Space` `N` / `B` | 저장하고 다음 / 이전 사진 |
| `E` | 동물 없음(배경 사진)으로 저장하고 다음 |
| `D` | 흐린 사진을 `data/detect/deleted/`로 치우기 (지우지 않고 옮김) |
| `X` `ESC` | 저장하고 끝내기. 저장에 실패하면 한 번 더 눌러야 끝남 (그린 상자는 버려짐) |

- 라벨은 사진 옆에 같은 이름의 `.txt`(YOLO 형식)로 저장됨. 빈 `.txt`는 배경 사진임
- 저장에 실패하면(저장 공간 부족, 폴더 권한) 화면 위에 `SAVE FAILED`가 뜨고 다음 사진으로 넘어가지 않음
- 사람이 찍혀 있으면 `person` 상자도 그림 (안 그리면 사람을 배경으로 배움)
- 배경 사진은 전체의 10% 안팎. 클래스마다 상자 50개 이상을 권장함

```
python3 label.py --zip      # 이름을 물음 → train/val/test 7:2:1 → data/detect/doll_1209_v1.zip (예전 zip 은 남김, 파일 이름 앞에 pi_)
```

PC(Windows PowerShell)로 가져오기. 받을 폴더에서 실행하고, Pi 비밀번호를 물으면 입력함. Pi IP 는 Pi 터미널에서 `hostname -I` 로 확인함

```
scp pi@<라즈베리파이 IP>:/home/pi/tankgirl/data/detect/black_teddy_bear_1209_v1.zip .
```

- Pi 에서 모은 zip 은 저장소 `tankgirl/models/detection/data_zips/`에 커밋해 두면 Colab 노트북이 GitHub 에서 받아 데이터셋에 합침([models/detection/README.md](../../tankgirl/models/detection/README.md) 2절)
- 사진이 늘면 나눔이 바뀜. 새 zip 을 풀기 전에 데이터셋의 예전 `pi_*` 파일을 지워야 같은 사진이 train 과 test 에 함께 들어가지 않음 ([tankgirl/README.md](../../tankgirl/README.md) 3절 4단계)

## 3. 학습 (Colab)

- [tankgirl/models/detection/README.md](../../tankgirl/models/detection/README.md) 2~5절 순서를 따름. 목표는 test 재현율 85% 이상([PROJECT_PLAN.md](../planning/PROJECT_PLAN.md))
- 사람 모델은 학습하지 않고 COCO 사전학습 `yolo26n.pt`를 416px NCNN으로 변환만 함

## 4. 주행 + 탐지 (Pi)

```
sudo python3 autotank.py wayA     # 자동: 고라니·멧돼지·꿩·곰인형을 보면 부저 + 전조등
sudo python3 tankgirl.py wayA     # 기능 시험: 시작할 때 YOLO 사용 여부를 묻고, 같은 동물 4종 탐지
```

- 동물이 보이는 동안 두 파일 모두 부저 + 전조등. `G` 동물 정지 모드가 켜져 있으면 자율주행·방향키·마우스 어느 주행이든 사람이 같이 보여도 부저를 울리고 정지했다가, 동물이 사라지면 하던 주행을 이어 감. `G`를 한 번 더 누르면 모드가 꺼지고, 꺼져 있으면 사람 없이 동물만 보일 때 부저 + 전조등, 바퀴는 멈추지 않음
- 시작할 때 화면에 `YOLO LOADING`이 뜨고, 모델을 다 읽으면 탐지가 켜짐. 모델이 없거나 읽지 못하면 이유를 출력하고 주행만 함
- 사람은 상자만 표시하고 정지·자극에는 쓰지 않음(`lib/yolo_detect.py`의 `PERSON_ON = False`)
- 화면 오른쪽 위 `YOLO ... mS`가 탐지 1회 시간임. 탐지는 별도 스레드라 조향은 매 화면 계속됨
- `[O]`로 탐지를 끄고 주행만 할 수 있음

## 5. 벤치마크 (Pi, 모델만)

```
cd ~/tankgirl/models/detection
python3 benchmark/dual_ncnn_pi_benchmark.py --source images --images <사진 폴더>
python3 benchmark/dual_ncnn_pi_benchmark.py --source video --video <녹화 영상.mp4>
```

- 기본 모델 경로는 `tankgirl/models/detection/`의 두 `*_ncnn_model` 폴더임. 다른 모델은 `--person-model`, `--animal-model`로 지정함
- 결과는 `benchmark/results/`에 CSV·JSON으로 저장됨 (git 제외)
- 이 차의 카메라는 CSI라 `--source camera`(OpenCV `VideoCapture`)로는 열리지 않음([IR_camera.md](../hardware/IR_camera.md))
- 측정값은 모델 추론만의 시간임. 실제 주행 중 탐지 시간은 화면의 `YOLO ... mS`로 봄
