#############################################################################################
#
# <yolo_detect.py>  YOLO 동물·사람 탐지 (tankgirl.py 에서 사용)
#
# 사람 모델(person_yolo26n_ncnn_model)과 동물 모델(animal_yolo26n_ncnn_model, 5클래스: person·water_deer·wild_boar·pheasant·teddy_bear)을 별도 스레드에서 돌립니다.
# 주행 루프는 submit() 으로 최신 화면만 넘기고 기다리지 않으므로 조향이 늦어지지 않습니다.
# 탐지가 주행보다 느리면 그 사이 화면은 건너뜁니다.
#
# 모델 폴더는 저장소의 tankgirl/models/detection/ 에 있습니다 (새로 학습하면 animal_yolo26n_ncnn_model 폴더를 바꿔 넣음)
# (폴더 이름은 PERSON_DIR, ANIMAL_DIR 과 같아야 합니다).
#
# 자체 점검: python3 yolo_detect.py  (모델·ultralytics 없이 탐지 상태 판단만 확인)
#
#############################################################################################
import os
import threading
import time

PERSON_DIR = 'person_yolo26n_ncnn_model'      # COCO 사전학습 모델 (person 만 사용)
ANIMAL_DIR = 'animal_yolo26n_ncnn_model'      # person·water_deer·wild_boar·pheasant·teddy_bear 5클래스 학습 모델
PERSON_IMGSZ = 416                      # 모델을 만든 크기와 같아야 합니다 (metadata.yaml)
ANIMAL_IMGSZ = 416                      # 640 과 test 재현율이 같고 계산은 약 42% (2026-12-09 비교)
DETECT_CONF = 0.25                      # 이 신뢰도 이상만 탐지로 봅니다 (벤치마크와 같은 값)
DETECT_MIN_GAP_SEC = 0.25               # 추론 사이 최소 간격: 쉬지 않고 돌면 4코어를 다 써서 주행·화면이 느려짐
DETECT_OVERLAP_IOU = 0.5               # 동물 모델 상자끼리 이만큼 겹치면 같은 물체로 보고 하나만 남김 (곰인형이 person 으로도 잡혀서)
DETECT_HOLD_SEC = 1.0                   # 마지막 탐지 후 이 시간 동안 탐지 상태를 유지 (한두 장 놓쳐도 깜빡이지 않게)
# shortcut: 시험을 위해 멧돼지(2)와 시연용 곰인형(4)만 동물로 탐지. 고라니·꿩도 쓰려면 'water_deer', 'pheasant' 를 넣기
ANIMAL_NAMES = ('wild_boar', 'teddy_bear')
# shortcut: 시험을 위해 사람 모델을 끔 → 사람을 봐도 차가 서지 않음(SAFE-03, SAFE-06 꺼짐). 사람 근처에서 주행하기 전에 True 로
# 꺼져 있으면 동물 모델의 person 클래스로 사람 상자만 화면에 그리고, 정지·자극 판단(lastPerson)에는 쓰지 않습니다.
PERSON_ON = False

def hasModels(modelDir):
    '''modelDir 안에 사람·동물 모델 폴더가 모두 있으면 True.'''
    return all(os.path.isdir(os.path.join(modelDir, d)) for d in (PERSON_DIR, ANIMAL_DIR))

def detectState(now, lastPerson, lastAnimal, hold=DETECT_HOLD_SEC):
    '''마지막 탐지 시각으로 지금 (사람 있음, 동물 있음) 을 판단합니다.'''
    return (now - lastPerson < hold, now - lastAnimal < hold)

def iou(a, b):
    '''두 상자 (x1, y1, x2, y2, ...) 의 겹친 넓이 / 합친 넓이.'''
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    inter = w * h
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)

def oneBoxPerObject(boxes, overlap=DETECT_OVERLAP_IOU):
    '''겹친 상자는 하나만 남깁니다: 동물이 사람보다 먼저, 같은 쪽끼리는 신뢰도가 높은 것.
    (YOLO 는 클래스마다 따로 겹침을 정리해서 곰인형 하나에 teddy_bear 와 person 상자가 함께 나옴)'''
    kept = []
    for b in sorted(boxes, key=lambda b: (b[4] != 'person', b[5]), reverse=True):
        if all(iou(b, k) < overlap for k in kept):
            kept.append(b)
    return kept

class Detector:
    def __init__(self, modelDir):
        '''모델은 탐지 스레드가 불러옵니다 (ultralytics 를 불러오는 데 몇 초 걸려 주행 화면이 늦게 뜨므로).
        불러오는 동안 loading 이 True 이고 탐지 결과는 없습니다. 실패하면 error 에 원인이 남습니다.'''
        self.modelDir = modelDir
        self.loading = True                # 모델을 불러오는 중: 사람을 확인할 수 없음
        self.lock = threading.Lock()
        self.ready = threading.Event()     # 새 화면이 오면 깨움. 탐지가 꺼져 화면이 안 오면 스레드는 잠든 채 CPU 를 안 씀
        self.conf = DETECT_CONF            # tankgirl.py 가 설정(settings.py)이 바뀌면 다시 넣습니다
        self.hold = DETECT_HOLD_SEC
        self.frame = None                  # 다음에 탐지할 화면 (주행 루프가 계속 덮어씀)
        self.boxes = []                    # [(x1, y1, x2, y2, 이름, 신뢰도), ...] 카메라 640x480 좌표
        self.lastPerson = 0.0              # 마지막으로 사람을 본 시각
        self.lastAnimal = 0.0              # 마지막으로 고라니·멧돼지를 본 시각
        self.inferMs = 0                   # 마지막 탐지 1회 소요 시간
        self.error = None                  # 탐지 스레드가 멈춘 원인
        threading.Thread(target=self._run, daemon=True).start()

    def submit(self, frame):
        '''주행 루프에서 화면 1장마다 부릅니다. 기다리지 않습니다.'''
        with self.lock:
            self.frame = frame
        self.ready.set()

    def state(self):
        '''(사람 있음, 동물 있음, 박스 목록, 탐지 시간 mS) 를 돌려줍니다.'''
        with self.lock:
            person, animal = detectState(time.time(), self.lastPerson, self.lastAnimal, self.hold)
            return person, animal, self.boxes, self.inferMs

    def _predict(self, model, frame, ids, imgsz):
        r = model.predict(source=frame, classes=ids, conf=self.conf, imgsz=imgsz,
                          device='cpu', verbose=False)[0]
        return [(int(x1), int(y1), int(x2), int(y2), str(model.names[int(c)]), float(p))
                for (x1, y1, x2, y2), c, p in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]

    def _load(self):
        t0 = time.time()
        from ultralytics import YOLO       # 무거운 라이브러리라 탐지 모델이 있을 때만 불러옵니다
        self.person = YOLO(os.path.join(self.modelDir, PERSON_DIR), task='detect') if PERSON_ON else None
        self.animal = YOLO(os.path.join(self.modelDir, ANIMAL_DIR), task='detect')
        self.personIds = [k for k, v in self.person.names.items() if v == 'person'] if PERSON_ON else []
        self.animalIds = [k for k, v in self.animal.names.items() if v in ANIMAL_NAMES]
        # 사람 모델이 꺼지면 동물 모델의 person 도 함께 찾아 상자만 그림 (표시 전용)
        self.animalBoxIds = self.animalIds + ([] if PERSON_ON else
                                              [k for k, v in self.animal.names.items() if v == 'person'])
        if (PERSON_ON and not self.personIds) or not self.animalIds:
            raise ValueError('모델 클래스가 예상과 다릅니다. person=%s animal=%s'
                             % (self.person and self.person.names, self.animal.names))
        if not PERSON_ON:
            print('[탐지] 사람 모델 꺼짐 (yolo_detect.py PERSON_ON) → 사람은 상자만 그리고, 사람을 봐도 서지 않습니다')
        print('[탐지] YOLO 모델을 읽었습니다 (%.1f초): %s' % (time.time() - t0, self.modelDir))
        self.loading = False

    def _run(self):
        try:
            self._load()
            while True:
                self.ready.wait()
                with self.lock:
                    frame, self.frame = self.frame, None
                    self.ready.clear()
                if frame is None:
                    continue
                t0 = time.time()
                boxes = ((self._predict(self.person, frame, self.personIds, PERSON_IMGSZ) if self.person else [])
                         +oneBoxPerObject(self._predict(self.animal, frame, self.animalBoxIds, ANIMAL_IMGSZ)))
                now = time.time()
                with self.lock:
                    self.boxes = boxes
                    self.inferMs = int((now - t0) * 1000)
                    if self.person and any(b[4] == 'person' for b in boxes): self.lastPerson = now   # 사람 모델이 꺼지면 표시만
                    if any(b[4] in ANIMAL_NAMES for b in boxes): self.lastAnimal = now
                time.sleep(DETECT_MIN_GAP_SEC)   # 추론이 길어도 매번 쉼: 안 쉬면 코어를 계속 써서 주행 루프·카메라가 밀림
        except Exception as e:             # 스레드 밖으로는 전달되지 않으므로 원인을 남기고 알립니다
            self.error = e
            print('[탐지 오류] 탐지를 멈춥니다 → 사람 정지·동물 경적이 동작하지 않습니다.')
            print('  원인: %s: %s' % (type(e).__name__, e))
            if self.loading:
                print('  확인: pip install ultralytics ncnn, 모델 폴더에 model.ncnn.param·bin 이 있는지')

if __name__ == '__main__':
    assert detectState(10.0, 9.5, 0.0) == (True, False)    # 0.5초 전 사람 → 아직 있음
    assert detectState(10.0, 8.9, 9.9) == (False, True)    # 1.1초 전 사람 → 없음, 동물 있음
    assert detectState(10.0, 0.0, 0.0) == (False, False)   # 아무것도 본 적 없음
    bear, ghost = (100, 100, 200, 300, 'teddy_bear', 0.6), (105, 95, 205, 310, 'person', 0.9)
    assert oneBoxPerObject([ghost, bear]) == [bear]                       # 곰인형에 겹친 person 은 지움 (신뢰도가 더 높아도)
    far = (400, 100, 500, 300, 'person', 0.7)
    assert oneBoxPerObject([bear, far]) == [bear, far]                    # 떨어진 사람은 남김
    boar = (100, 100, 200, 300, 'wild_boar', 0.4)
    assert oneBoxPerObject([boar, bear]) == [bear]                        # 동물끼리 겹치면 신뢰도 높은 하나
    assert oneBoxPerObject([]) == []
    print('yolo_detect 자체 점검 통과')
