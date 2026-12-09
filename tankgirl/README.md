# tankgirl

라즈베리파이 차량의 실행 파일, 공용 모듈, 수집 데이터 위치를 정리한 폴더. `aicar/`는 원본 보관용이고, 고친 코드는 모두 이 폴더에 있음. 갱신 2026-12-08.

## 1. 폴더 구조

```
tankgirl/
├── tankgirl.py        기능 시험: 주행·탐지·서보·자극을 하나씩 켜고 끄며 확인
├── autotank.py        자동 동작: 학습한 주행 모델로 자율주행 + YOLO 동물 탐지 (tankgirl.py 코드를 같이 씀)
├── gtank.py           사진 수집: 주행 사진(자율주행 학습용)과 탐지 사진(YOLO 학습용)을 [M] 으로 바꿔 가며 수집
├── label.py           탐지 사진에 상자를 그려 YOLO 라벨 생성, 학습용 zip 생성
├── settings_gui.py    설정·실험 창 (tankgirl.py·autotank.py 와 함께 실행)
├── lib/               실행 파일이 불러 쓰는 모듈 (직접 실행하지 않음)
│   ├── paths.py           데이터·모델 폴더 위치 (모든 실행 파일이 이 값을 씀)
│   ├── yolo_detect.py     YOLO 탐지 스레드
│   ├── aim.py, stimulus.py, scenario.py    조준, 자극, 시나리오
│   ├── settings.py, control.py             설정값, 설정 창과 주고받는 파일
│   ├── event_log.py, event_server.py       이벤트 기록, 원격 조회
│   ├── NEOPIXEL.py, power_check.py         전조등, 전원 상태
│   └── plain_pickle.py    설정 pickle 을 기본 값만 읽음 (sudo 로 실행해도 파일 속 코드가 돌지 않게)
├── models/
│   ├── detection/     YOLO 5클래스 학습 도구(PC·Colab), benchmark/(Pi 추론 시간), 라즈베리파이용 NCNN 모델 폴더 2개
│   └── driving/       주행 모델 안내
├── sounds/            자극 소리 파일
├── events/            탐지 기록과 사진 (git 제외, 실행하면 생김)
├── data/              수집 데이터 (git 제외, 실행하면 생김)
│   ├── drive/<프로젝트>/    주행 사진 P0001__+12.png, 차선 영역 _<프로젝트>_track.pickle, 주행 모델 _<프로젝트>_*.pt
│   └── detect/
│       ├── raw/<이름>_<월일>_v<번호>/   탐지 사진 .jpg + 같은 이름의 라벨 .txt (gtank.py 실행마다 새 폴더)
│       ├── deleted/         label.py [D] 로 치운 사진
│       └── <이름>_<월일>_v<번호>.zip   label.py --zip 결과 (예전 zip 은 덮어쓰지 않음)
└── runtime/           실행 중 설정·상태 파일 (git 제외)
```

- 실행 파일은 시작할 때 작업 폴더를 `tankgirl/`로 바꾸고 `lib/`를 불러옴. 그래서 어느 폴더에서 실행해도 같은 `data/`에 저장하고 읽음
- 저장소에 없는 라즈베리파이 전용 파일: `ts.py`(신호등 인식), `VL53L0X` 라이브러리(거리 센서), `_IMAGE/`(화면 테두리 그림). `tankgirl/` 바로 아래에 두면 됨

## 2. 실행

모두 라즈베리파이의 `~/tankgirl`에서 실행함. 하드웨어(PWM, 전조등)를 쓰는 파일은 `sudo`가 필요함.

| 하는 일 | 명령 | 주요 키 |
|---|---|---|
| 사진 수집 | `sudo python3 gtank.py wayA` | 시작할 때 1 주행 / 2 탐지 선택, `M` 모드 전환, 방향키·마우스 주행, 마우스 왼쪽 두 번째 클릭 녹화, `p` 탐지 사진 1장, `X` 종료 |
| 라벨링 | `python3 label.py` | `0`~`4` 클래스, 마우스로 상자, `Space` 다음, `E` 배경, `D` 치우기, `X` 종료 |
| 학습용 zip | `python3 label.py --zip` | 이름을 물은 뒤 `data/detect/<이름>_<월일>_v<번호>.zip` 생성 |
| 자동 동작 | `sudo python3 autotank.py wayA` | `G` 동물 정지 모드 켬 + 자율주행 시작(한 번 더 누르면 모드 끔), 마우스 왼쪽 클릭 마우스 주행(오른쪽 클릭 정지), `Space` 정지, `X` 종료 |
| 기능 시험 | `sudo python3 tankgirl.py wayA` | 파일 머리 주석의 키 표 참고 |

- `wayA`는 주행 프로젝트 이름. 주행 사진, 차선 영역, 주행 모델이 모두 `data/drive/wayA/`에 모임
- 탐지 사진만 모을 때는 프로젝트 이름 없이 `sudo python3 gtank.py`로 실행해도 됨

### autotank.py 와 tankgirl.py 의 차이

| 항목 | tankgirl.py (시험) | autotank.py (자동) |
|---|---|---|
| YOLO 사용 질문 | 시작할 때 `[Y/n]` | 묻지 않고 항상 사용 |
| 탐지하는 동물 | 고라니·멧돼지·꿩·곰인형 (`lib/yolo_detect.py`의 `ANIMAL_NAMES`) | 같음 |
| 동물을 봤을 때 | `G` 모드 켬: 자율주행·방향키·마우스 어느 주행이든 사람이 같이 보여도 보이는 동안 부저 + 전조등 + 정지, 사라지면 하던 주행을 이어 감. `G` 모드 꺼짐: 사람 없이 동물만 보일 때 부저 + 전조등, 바퀴는 그대로 | 같음 |
| 신호등 정지 | `s` 키로 켬 (기본 꺼짐) | 같음 |
| 사람 | 상자만 표시, 정지하지 않음 (`PERSON_ON = False`) | 같음 |

## 3. 데이터 흐름

### 주행 모델 (자율주행 CNN)

1. `sudo python3 gtank.py wayA` → 1 주행 모드로 트랙을 돌며 녹화 → `data/drive/wayA/`에 사진과 `_wayA_track.pickle` 저장
2. 학습: 기존 `aicar/dl.py`, `aicarA.ipynb` 순서. `dl.py`를 `data/drive/` 폴더에서 실행해도 되는지는 [확인 필요: dl.py 의 상대 경로]
3. 학습 결과 `_wayA_model_check.pt`를 `data/drive/wayA/` 또는 `~/Downloads/`에 둠
4. `sudo python3 autotank.py wayA` → `G`

### 탐지 모델 (YOLO)

1. `sudo python3 gtank.py` → 2 탐지 모드 → 사진 이름 입력(예: `doll`, 엔터 = `pi`) → 녹화 → `data/detect/raw/doll_1209_v1/*.jpg`. 같은 날 다시 실행하면 `v2` 폴더
2. `python3 label.py` → 같은 폴더에 라벨 `.txt` 저장. 껐다 켜면 아직 안 한 사진부터 이어서 함
3. `python3 label.py --zip` → zip 이름 입력(엔터 = `yolo_dataset`) → `data/detect/doll_1209_v1.zip` (train/val/test 7:2:1, 파일 이름 앞에 `pi_`). 다시 묶으면 `v2`가 새로 생김
4. PC로 가져와 `tankgirl/models/detection/datasets/animals/`에 풀어 기존 데이터셋과 합침. 풀기 전에 예전 zip 에서 온 `pi_` 파일을 지움 (사진이 늘면 train/val/test 나눔이 바뀌어, 덮어 풀면 같은 사진이 train 과 test 에 함께 남음)
   ```powershell
   scp pi@<라즈베리파이 IP>:/home/pi/tankgirl/data/detect/doll_1209_v1.zip .
   Get-ChildItem tankgirl\models\detection\datasets\animals -Recurse -Filter 'pi_*' | Remove-Item
   Expand-Archive doll_1209_v1.zip -DestinationPath tankgirl\models\detection\datasets\animals -Force
   ```
5. [models/detection/README.md](models/detection/README.md) 2절대로 Colab 학습 → `evaluate.py`로 멧돼지 recall 확인(목표 0.85) → NCNN 변환
6. 결과 폴더로 PC 저장소의 `tankgirl/models/detection/animal_yolo26n_ncnn_model/`을 교체해 커밋·푸시 → 라즈베리파이에서 `cd ~/TankGirl && git pull`

- 연속 촬영 사진은 거의 같은 사진이라 train 과 test 에 섞이면 점수가 부풂. test 용 사진은 다른 날·다른 장소에서 찍은 폴더를 따로 두는 것을 권장함
- 클래스 번호: 0 `person`, 1 `water_deer`, 2 `wild_boar`, 3 `pheasant`, 4 `teddy_bear`(시연용 곰인형, 2026-12-09 추가). 데이터셋 `data.yaml`, 라즈베리파이 모델과 같은 순서. 예전 3클래스(`roe_deer` 노루) 모델과 학습 자료는 2026-12-08에 삭제함

## 4. 라즈베리파이 폴더를 이 구조로 옮기기 (한 번만)

`~/tankgirl`이 git 저장소가 아니면 새로 받아 필요한 파일만 옮김.

```bash
mv ~/tankgirl ~/tankgirl_old
git clone https://github.com/minseo0313/TankGirl.git ~/TankGirl
ln -s ~/TankGirl/tankgirl ~/tankgirl
cd ~/tankgirl
# 탐지 모델은 저장소에 들어 있으므로 옛 폴더의 모델(3클래스)은 옮기지 않음
cp -r ~/tankgirl_old/_IMAGE ~/tankgirl_old/ts.py .
cp -r ~/tankgirl_old/VL53L0X* . 2>/dev/null   # 거리 센서 라이브러리가 이 폴더에 있었을 때만
cp -r ~/tankgirl_old/runtime . 2>/dev/null
cp -r ~/tankgirl_old/events . 2>/dev/null    # 탐지 기록과 사진
cp -n ~/tankgirl_old/sounds/* sounds/ 2>/dev/null   # 직접 넣은 소리 파일 (저장소 파일은 덮어쓰지 않음)
```

- 이후 업데이트는 `cd ~/TankGirl && git pull`
- 예전 주행 프로젝트 폴더(예: `~/tankgirl_old/wayA/`)가 있으면 `data/drive/wayA/`로 옮김
- 실행되고 `ls events sounds`로 기록·소리 파일이 옮겨진 것을 확인한 뒤 `~/tankgirl_old`를 지움
