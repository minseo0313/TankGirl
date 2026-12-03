# 농경지 순찰 로봇 (팀 탱크걸 캡스톤디자인)

농경지의 관찰 지점을 순회하며 야생동물(대표 시나리오: 고라니)을 발견하고, 음향·LED 자극으로 대응한 뒤
재관찰 결과를 관리자에게 기록·제공하는 자율주행 로봇입니다.
기존 aicar(Raspberry Pi + OpenCV + Nvidia CNN 조향각 예측)의 카메라 기반 주행 기능을 그대로 유지하고, 그 위에 순찰 서비스 기능을 더합니다.

<p align="center">
  <img src="assets/images/patrol-robot-concept.png" alt="35cm급 무한궤도 순찰 로봇 콘셉트 - 주행·차체, 제어·인식, 경고·전원 부품 구성" width="640">
</p>
<p align="center"><sub>외형·부품 구성 콘셉트 (제작 도면 아님, 실측 후 CAD 확정)</sub></p>

<p align="center">
  <img src="assets/images/patrol-robot-component-layout.png" alt="무한궤도 순찰 로봇 부품 배치도 - 라즈베리파이·아두이노·모터 드라이버·배터리·DC-DC 등 내부 배치와 위에서 본 모습" width="640">
</p>
<p align="center"><sub>내부 부품 배치 개념도 (실제 부품 치수·방열·배선 공간 확인 후 확정)</sub></p>

## 동작 개요

```
주행      카메라 → 영상 전처리 → CNN 조향각 예측 → 좌우 모터 속도 제어 → 모터드라이버 → 바퀴
장애물    VL53L0X → 전방 장애물 판단 → 주행 정지
서비스    관찰 영상·구역 번호 → 동물/사람 탐지 → 작동 허용 판단 → 음향·LED 출력
          → 재관찰 → 결과 판정(잔류 / 이탈 / 관찰 불가) → 저장 · Wi-Fi 원격 조회
```

안전 원칙
- 사람이 탐지되거나 분류가 불확실하면 자극을 작동하지 않고 기록·알림만 남깁니다.
- 수동 정지와 장애물 정지가 서비스 동작보다 항상 우선합니다.
- 대상이 화면에서 사라졌다는 이유만으로 퇴치 성공으로 기록하지 않습니다.

## 사용 기술 및 부품

### 하드웨어

| 구분 | 사용 부품 | 비고 |
|------|-----------|------|
| 메인 컴퓨터 | Raspberry Pi 4B 4GB, microSD 32GB 이상 | 공통 필수 |
| 카메라 | 기존 aicar 카메라 | 야간 기능은 기존 카메라의 적외선 감도 확인 후 NoIR 카메라 + IR 조명 적용 여부 결정 |
| 거리센서 | VL53L0X ToF (I²C) | 전방 장애물 감지 전용 (동물 거리 측정용 아님) |
| 구동부 | 모터 + 모터드라이버 (기존 aicar: DC 모터 2개 + TB6612FNG) | Pi GPIO 에서 좌우 모터를 직접 PWM 제어. 구동부 부품은 조사 후 선정 |
| 기피 출력 | 소형 스피커 + 구동용 증폭 회로, LED | 기피용 가시광 LED 와 야간 IR 조명은 목적이 다른 장치로 구분 |
| 기존 입출력 | 부저, 네오픽셀 전조등, 방향지시·브레이크 램프, CdS 조도센서 | 원본 aicar 구성 |
| 전원 | 배터리 및 전원부 | 모터·출력장치 최대 소비전류 검토 후 선정 |
| 차체 | 3D 프린팅 차체 및 케이스 (CAD → STL) | 무게중심·카메라 시야·발열·정비 접근성 고려 |
| 디스플레이 | 사용 안 함 | Wi-Fi 원격 접속으로 운용 |

### 소프트웨어

| 영역 | 사용 기술 | 기반 코드 | 상태 |
|------|-----------|-----------|------|
| 주행 이미지 수집 | 수동 주행(키보드·마우스) 중 200x66 YUV 이미지 + 조향각 파일명 저장 | `gi.py` | 원본 |
| 서보모터 수동 조작 | `gi.py` 에 서보모터 2개(`gpiozero` `AngularServo`) 키 조작 추가, 10° 단위·계속 이동, 0~180° | `gi.py`, `ar.py` | 추가 — 서보 용도 확정 필요 |
| 데이터 편집·학습 | 조향각 7구간 분류, 훈련/평가/시험 분리, 증강, Pi 단독 학습 또는 ZIP 생성 | `dl.py` | 원본 |
| 모델 학습 (GPU) | PyTorch Nvidia CNN 조향각 회귀, Google Colab T4 | `aicarA.ipynb` | 원본 |
| 자율주행 | CNN 조향각 → 좌우 모터 PWM (`RUN_SPEED ± angle`), VL53L0X 경적·정지, 신호등 인식 | `ar.py` | 원본 |
| 동물·사람 탐지 | OpenCV DNN + SSD (COCO 91종: 사람·새·고양이·개·말·양·소·곰 등) | `od.py` | 원본 — 고라니·사슴 클래스 없음 → 모델 교체/추가 학습 검토 |
| 구역 인식 | 시각 표식으로 관찰 지점 번호 확인 (GNSS·자유 경로 탐색 제외) | | 예정 |
| 서비스 로직 | 상태 기반 동작 (순찰 → 관찰 → 자극 → 재관찰 → 기록 → 복귀), 최근 자극 이력을 고려한 규칙 기반 자극 선택 | | 예정 |
| 기록·조회 | 이벤트 기록(시각·구역·탐지 종류·신뢰도·자극·판정·사진) + Wi-Fi 로컬 조회 화면 | | 예정 — 외부 서비스 비의존 |

## 진행 현황

| 기능 | 상태 |
|------|------|
| 주행 이미지 수집 / 데이터 편집 / 학습 / 자율주행 | ✅ 원본 aicar 코드 확보 (실차 미검증) |
| 전방 장애물 정지 (VL53L0X) | ✅ 원본 `ar.py` 에 포함 — 정지 거리 조정 필요 (현재 110mm, 목표 초기값 200mm) |
| 동물 · 사람 탐지 | 🔶 `od.py` 기반 COCO 탐지 — 목표 동물 대응 필요 |
| 관찰 지점 정차 · 구역 인식 | ⬜ 예정 |
| 음향 · LED 기피 자극 제어 | ⬜ 예정 |
| 재관찰 결과 판정 | ⬜ 예정 |
| 기록 저장 · Wi-Fi 원격 조회 화면 | ⬜ 예정 |

## 정량 목표 (초기 설계값, 예비시험 후 조정)

| 항목 | 목표 |
|------|------|
| 자율주행 성공률 | 모사 코스 20회 중 충돌·이탈·수동 개입 없이 90% 이상 |
| 장애물 대응 | 전방 20cm 정지 (속도별 제동거리 시험으로 조정) |
| 목표 동물 탐지 | 분리된 평가 데이터에서 재현율 85% 이상 (정밀도·주야간 함께 보고) |
| 사람 동반 시 대응 | 사람 단독·동시 등장 시험에서 자극 작동 0회 |
| 결과 판정 | 잔류·이탈·가림 시나리오 각 10회, 정확도 90% 이상 |
| 연속 동작 | 주행·탐지·간헐적 자극 포함 20분 이상 |

## 폴더 구조

```
aicar/              원본 aicar 코드 (수정하지 않고 사용)
  gi.py             주행 이미지 수집 + 서보모터 2개 키 조작
  script/           팀 추가 점검·도구 스크립트 (aicar 폴더에서 python3 script/<파일> 로 실행)
    servo_test.py   서보모터 배선 점검 (서보만 0→90→180° 왕복)
    mg90s_test.py   MG90S 서보 단독 테스트 (자동 점검 + 키 조작)
    motor_test.py   DC 모터 점검 (왼쪽·오른쪽 따로, 직진·후진·회전 단계별)
    power_check.py  Raspberry Pi 전압 부족 경고 (gi.py, ar.py, servo_test.py, mg90s_test.py 에서 사용)
  dl.py             이미지 편집 · 데이터 분리 · 학습(Pi 단독) · Colab 용 ZIP 생성
  aicarA.ipynb      Colab GPU 학습 노트북
  ar.py             자율주행 + 서보모터 2개 키 조작 + YOLO 탐지
  yolo_detect.py    YOLO 동물·사람 탐지 스레드 (ar.py 에서 사용)
  label.py          YOLO 라벨링 도구 (Pi 안에서 OpenCV 창으로 상자 그리기, --zip 으로 학습용 zip)
  scenario.py       시나리오 시험 (시퀀스를 이어 순서대로 실행, 설정 창 시나리오 탭)
  settings.py       실험 설정값 (기본값 = docs/business-rules/parameters.md)
  settings_gui.py   설정과 실험 창 (tkinter). 저장하면 실행 중인 ar.py 에 바로 반영
  control.py        설정 창 ↔ ar.py 실험 명령, 상태 (runtime/ 파일)
  aim.py            서보 조준 (동물 쪽으로 서보 1 위아래, 서보 2 좌우)
  stimulus.py       기피 자극 (소리, LED)
  event_log.py      이벤트 기록 (events/ 에 저장, git 제외)
  event_server.py   원격 조회 API (조회 전용)
  od.py             객체(동물·사람) 탐지
yolo/               노루·멧돼지·사람 탐지 YOLO 학습·벤치마크 (docs/software/YOLO.md)
  train/            주행 + 탐지 한 번에 학습하는 Colab 노트북(train_all.ipynb), data.yaml
  benchmark/        Pi 추론 시간 측정
  models/           모델 기록 README (모델 파일은 git 제외)
assets/images/      README·문서용 이미지
docs/               캡스톤 문서 (안내: docs/README.md)
  planning/         수행계획서
  hardware/         모터, 모터 드라이버, 서보, 카메라, LCD
  software/         YOLO 학습·탐지, 인터페이스 명세
  business-rules/   주행 비즈니스 규칙
  scenarios/        동작 시나리오
  issues/           문제 해결 기록
```

`aicar/` 의 원본 파일은 `.gitattributes` 로 줄바꿈 변환 없이 그대로 보관합니다.

## 사용 방법 (Raspberry Pi, `aicar/` 폴더에서 실행)

모든 프로그램은 `./_IMAGE/`, `./<프로젝트>/` 같은 상대 경로를 쓰므로 반드시 `aicar/` 폴더 안에서 실행합니다.

```bash
cd aicar

# 1. 이미지 수집 - 시작하면 터미널에서 모드를 고름
python3 gi.py wayA
#    1 주행 이미지: 차선 영역(사각형)만 잘라 wayA/ 에 P0001__+12.png 형식으로 저장 (자율주행 CNN 학습용)
#    2 객체 탐지 이미지: 카메라 원본 640x480 을 yolo_raw/<날짜>/ 에 저장 (YOLO 라벨링용, 프로젝트 이름 필요 없음)
#      [P] 또는 마우스 가운데 = 1장, 마우스 왼쪽(녹화) = 1초마다 1장, 오른쪽 = 멈춤
#    서보1 [1]/[2] 왼쪽·오른쪽 계속 (한 번 더 누르면 정지)  [3]/[4] 왼쪽·오른쪽 10°  [5] 정지  (서보2 는 Q W E R T, gi.py 는 [0] 둘 다 정지)

# 2. 데이터 편집 후 학습
python3 dl.py wayA
#    [Z] → wayA.zip 생성 (Colab 학습용)   [P] → Raspberry Pi 에서 바로 학습

# 3. (Colab 학습 시) aicarA.ipynb 에 wayA.zip 업로드 → T4 GPU → 모두 실행
#    → _wayA_model_check.pt 를 Pi 의 ~/Downloads 또는 aicar/wayA/ 에 복사
#    주행 + 탐지를 함께 학습하려면 yolo/train/train_all.ipynb (docs/software/YOLO.md)
#    → wayA_models.zip 을 aicar/ 에서 풀기 (wayA/ 에 .pt 와 YOLO 모델이 함께 놓임)

# 4. 자율주행 - [G] 시작, [D] 거리센서, [O] YOLO 탐지 켜기·끄기, [9] 탐지 켜기, [0] 탐지 끄기, [Space] 정지, [X] 종료
#    wayA/ 에 YOLO 모델이 있으면 탐지도 함께: 사람 → 정지, 노루·멧돼지 → 경적
python3 ar.py wayA

# 5. 설정과 실험 창 - VNC 데스크톱에서 다른 터미널을 열어 실행 (ar.py 와 함께 켜 둠)
python3 settings_gui.py
#    설정 탭: 값을 바꾸고 [저장] (Ctrl+S) → 실행 중인 ar.py 가 0.5초 안에 반영
#    실험 탭: 서보 각도, 가상 위치 조준, 자극 시작·정지, 기록 남기기 (ar.py 가 실행 중일 때)
#    tkinter 가 없으면: sudo apt install python3-tk
#    맥에서 미리 보기: uv run --no-project --managed-python --python 3.9 python settings_gui.py
#      (맥 기본 Python 3.9 의 Tk 8.5 는 최신 macOS 에서 창이 비어 보이므로 uv 관리 Python 을 씀)

# 6. 객체 탐지
python3 od.py

# 7. YOLO 라벨링과 학습 (자세한 순서는 docs/software/YOLO.md)
python3 label.py          # gi.py 2번 모드로 찍은 yolo_raw/ 사진에 상자 그리기 (sudo 없이)
python3 label.py --zip    # yolo_dataset.zip 생성 → Colab 에서 yolo/train/train_detect.ipynb 로 학습
```

설정과 실험 창에서 바꾼 값은 `aicar/runtime/settings.json` 에 저장되고 git 에 올라가지 않습니다. 실험으로 찾은 좋은 값은 [parameters.md](docs/business-rules/parameters.md) 와 `aicar/settings.py` 기본값에 옮겨 적습니다. 주고받는 형식은 [인터페이스 명세 IF-12](docs/software/interfaces.md#if-12-설정-gui--arpy-후기반영) 참고.

## YOLO 탐지 모델 학습부터 Pi 실행까지

학습 노트북은 Pi 가 아니라 **Google Colab** 에서 돌립니다. Pi 에는 결과 모델(`detect_models.zip`)만 올립니다. 아래 `wayE` 는 `ar.py` 를 실행할 때 넘기는 프로젝트 폴더 이름으로 바꿔 씁니다.

1. **Pi**: `python3 label.py` → `python3 label.py --zip` 으로 `~/aicar/yolo_dataset.zip` 생성
2. **PC**: zip 가져오기 `scp pi@192.168.137.195:/home/pi/aicar/yolo_dataset.zip C:\AutoTank\`
3. **Colab**: `yolo/train/train_detect.ipynb` 업로드 → 런타임 유형 **T4 GPU** 로 먼저 바꿈 → 연결된 뒤 파일 창에 zip 업로드 → 모두 실행 (Drive 연결은 결과 백업용이라 허용) → `detect_models.zip` 내려받기
4. **PC**: 모델과 코드 올리기
   ```powershell
   scp C:\AutoTank\detect_models.zip pi@192.168.137.195:/home/pi/aicar/
   scp C:\AutoTank\aicar\ar.py C:\AutoTank\aicar\yolo_detect.py pi@192.168.137.195:/home/pi/aicar/
   ```
5. **Pi**: 풀고, 처음 한 번 라이브러리 설치, 실행
   ```bash
   cd ~/aicar && unzip -o detect_models.zip -d wayE
   ls wayE | grep yolo        # animal_yolo26n_ncnn_model, person_yolo26n_ncnn_model
   sudo pip3 install ultralytics==8.4.211 ncnn     # 처음 한 번 (ar.py 를 sudo 로 돌리므로 sudo 로 설치)
   sudo python3 ar.py wayE
   ```
6. `Out` 창을 클릭하고 Enter 로 주행 모델을 고르면 터미널에 `[탐지] YOLO 모델을 읽었습니다` 가 나옵니다. 카메라에 대상이 보이면 `Out` 화면에 상자와 이름이 자동으로 그려집니다(사람 노란색, 멧돼지 빨간색, 오른쪽 위 `YOLO xxx mS`). 터미널에는 따로 출력되지 않습니다.

| 증상 | 원인 → 할 일 |
|------|--------------|
| `[탐지] 탐지 모델이 없어 켤 수 없습니다` (`O` 키) | 시작할 때 모델을 못 읽음. 터미널 위쪽의 `[탐지]` 줄을 보고 아래 항목 확인 |
| `... 폴더가 없어 탐지 없이 주행만 합니다` | zip 을 다른 폴더에 풀었음 → `ar.py` 에 넘긴 폴더에 다시 풀기 |
| `No module named 'ultralytics'` | 5번의 `sudo pip3 install` 실행 |
| `TypeError: model='.../person_yolo26n_ncnn' is not a supported model format` | Ultralytics 는 NCNN 폴더 이름이 `_ncnn_model` 로 끝나야 읽음. 2026-11-25 이전 zip 이면 폴더 이름을 `..._ncnn_model` 로 `mv` |
| `Out` 창이 안 뜨거나 Qt 오류 | ultralytics 설치 때 들어온 `opencv-python` 과 충돌 → `sudo pip3 uninstall -y opencv-python` |
| `ls detect_models.zip` 에서 없다고 나옴 | `~` 가 아니라 `~/aicar` 에서 확인. 그래도 없으면 4번 다시 |

설치할 때 `torch` 를 새로 받으면 멈춥니다. 주행 모델은 PyTorch 2.0.1 기준이라 버전이 바뀌면 `.pt` 를 못 읽을 수 있습니다. 자세한 학습 순서는 [docs/software/YOLO.md](docs/software/YOLO.md).

## 저장소에 아직 없는 원본 파일

원본 코드가 import 하거나 읽는 파일입니다. aicar 키트/수업 자료에서 받아 `aicar/` 에 넣어야 실행됩니다.

| 파일 | 사용하는 코드 | 용도 |
|------|---------------|------|
| `VL53L0X.py` (+ 관련 라이브러리) | `ar.py` | ToF 거리센서 |
| `ts.py` | `ar.py` | 신호등 인식 |
| `NEOPIXEL.py` | `ar.py`, `gi.py` | 네오픽셀 전조등 |
| `_IMAGE/armL.png`, `armR.png`, `gimL.png`, `gimR.png`, `controlBox.png`, `dashBoard.png` | `ar.py`, `gi.py`, `dl.py` | 화면 UI 이미지 |
| `od_ssd.pbtxt`, `od_graph.pb`, `od_coco.names` | `od.py` | SSD 탐지 모델·클래스 이름 |

## 원본 코드 GPIO 배선 (BCM 번호)

| 신호 | 핀 | | 신호 | 핀 |
|------|----|-|------|----|
| 왼쪽 모터 PWM | 12 | | 경적(부저) | 23 |
| 왼쪽 모터 방향 | 5 | | 후진 사운드 | 24 |
| 오른쪽 모터 PWM | 13 | | 우측 방향지시등 | 20 |
| 오른쪽 모터 방향 | 6 | | 좌측 방향지시등 | 26 |
| CdS 조도센서 | 25 | | 브레이크 램프 | 21 |

VL53L0X 는 I²C, 네오픽셀은 GPIO 18(물리 12번, `NEOPIXEL.py`)입니다.

서보모터 추가 배선 (`gi.py`, `ar.py`) (확장보드 글씨 기준): 서보모터 1 → `P17` (물리 11번 핀), 서보모터 2 → `P27` (물리 13번 핀), 빨강 → `+5.0V`, 갈색 → `GND`.
서보를 P12·P13(좌우 모터 PWM 핀)에 꽂으면 `gi.py` 실행 시 서보가 모터 신호를 받아 오동작하므로 꽂지 않습니다.

## 확인이 필요한 항목

- [ ] 위 "저장소에 아직 없는 원본 파일" 확보
- [ ] Raspberry Pi 에 필요한 패키지: OpenCV, NumPy, PyTorch, scikit-learn, RPi.GPIO, gpiozero(`gi.py`, `ar.py` 서보), rpi_ws281x(네오픽셀, sudo 로 실행), VL53L0X 라이브러리
- [ ] 서보모터 용도 확정 (카메라 방향 조정이면 이미지 수집 중 각도가 바뀌지 않도록 고정 필요)
- [ ] `gi.py` 종료 시 `sudo chown pi:pi` 를 실행하므로 Pi 사용자 이름이 `pi` 가 아니면 확인 필요
- [ ] LCD 를 쓰지 않으므로 전체화면 OpenCV 창은 VNC 원격 화면에서 확인
## OV5647 카메라로 gi.py 실행

`gi.py`는 libcamera에서 인식된 CSI 카메라를 Picamera2로 읽습니다. 카메라 입력은 640×480 BGR이며 기존 OpenCV 영상 처리를 유지합니다. OS 설정 변경은 [OV5647 카메라 인식 이슈](docs/issues/2026-11-06-ov5647-camera.md)를 참고하세요.

라즈베리파이의 `~/aicar`에서 먼저 모터를 제어하지 않는 카메라 검사부터 실행합니다.

```bash
cd ~/aicar
python3 check_camera.py
```

카메라 검사가 성공하면 VNC 데스크톱의 터미널에서 실행합니다. 모터를 제어하는 프로그램이므로 바퀴가 바닥에 닿지 않게 준비하세요.

```bash
sudo python3 gi.py
```

`No module named picamera2`가 나오면 Raspberry Pi OS 시스템 패키지를 설치하세요. 기존 OpenCV는 재설치하지 않습니다.

```bash
sudo apt update
sudo apt install python3-picamera2
```

## 코드 전송과 접속

아래 명령은 **PC의 Windows PowerShell**에서 실행합니다. IP는 모바일 핫스팟의 **연결된 장치**에서 확인해 바꾸세요. 비밀번호는 라즈베리파이 로그인 비밀번호입니다.

### PC → 라즈베리파이

`aicar` 폴더 전체 업로드 (`-r`: 하위 폴더 포함):

```bash
scp -r "C:\AutoTank\aicar" pi@192.168.137.195:/home/pi/
```

파일 하나만 업로드:

```bash
scp "C:\AutoTank\aicar\gi.py" pi@192.168.137.195:/home/pi/aicar/
```

### 라즈베리파이 → PC

`aicar` 폴더 전체 가져오기:

```bash
scp -r pi@192.168.137.195:/home/pi/aicar C:/AutoTank/
```

**같은 이름의 파일은 덮어씁니다.** 별도로 수정한 파일은 먼저 백업하세요. 폴더 전송에는 모델·사진 등도 포함되며, 목적지에만 있는 파일은 삭제하지 않습니다.

- `scp` 명령은 **PC PowerShell**(`PS C:\...>`)에서 칩니다. Pi 창(`pi@raspberrypi`)에서 치면 `Could not resolve hostname c:` 가 납니다.
- `remote setstat ".../__pycache__": Permission denied`: Pi 에서 `sudo python3` 로 실행해 `__pycache__` 가 root 소유가 된 것입니다. Pi 에서 `sudo chown -R pi:pi ~/aicar` 후 다시 올리고, 폴더 통째(`-r`)보다 바뀐 파일만 올립니다.
- `pi@192.168.137.195` 대신 `pi@raspberrypi.local` 도 됩니다(IP 가 바뀌어도 그대로). 이름을 못 찾으면 IP 를 씁니다.

### SSH 접속

```bash
ssh pi@192.168.137.195
```

접속 후 `pi@raspberrypi`가 표시되면 라즈베리파이 터미널입니다. SCP 업로드 명령은 별도 PowerShell 창에서 실행하세요. 접속 시간이 초과되면 핫스팟 연결과 현재 IP부터 확인합니다.

핫스팟·VNC 설정 과정과 로그는 [접속 이슈 기록](docs/issues/2026-11-06-raspberry-pi-access.md)을 참고하세요. 이슈별 문서는 [docs/issues](docs/issues/)에 모읍니다.

