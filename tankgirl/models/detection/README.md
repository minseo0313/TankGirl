# 탐지 모델 (models/detection): 사람·고라니·멧돼지·꿩·곰인형 탐지 (PC·Colab 학습)

`tankgirl/models/detection/datasets/animals` 데이터셋으로 YOLO26n 을 학습하고, 결과 모델을 확인해서 Pi 에 올리기까지의 순서입니다.
Pi 에서 사진을 찍고 라벨링하는 흐름은 [tankgirl/README.md 3절](../../README.md) 을 봅니다.

```
[PC]    tankgirl/models/detection/datasets/animals  → animals_dataset.zip
[Colab] train_colab.ipynb         → animal_detection_result.zip  (best.pt, 그래프)
[PC]    best.pt 를 runs/train/animal_detection/weights/ 에 두기
[PC]    evaluate.py               → test 점수 (클래스별 recall)
[PC]    detect.py                 → 웹캠으로 탐지 확인
[PC]    yolo export ... ncnn      → Pi 용 NCNN 모델 → tankgirl/models/detection/
```

| 파일·폴더 | 내용 |
|-----------|------|
| `datasets/animals/` | 학습 데이터 (git 에 넣지 않음, `.gitignore`) |
| `train_colab.ipynb` | Colab 학습·test 평가·결과 백업 |
| `training/train.py` | PC 에서 학습 (GPU 없으면 매우 느림, 확인용) |
| `training/evaluate.py` | test 세트로 점수 측정 |
| `inference/detect.py` | 카메라 화면에서 탐지 신호(`PERSON`, 동물 이름, `NONE`) 확인 |
| `data_tools/` | 데이터셋을 만들 때 쓴 스크립트 (아래 6절) |
| `runs/` | 학습·평가 결과 (git 에 넣지 않음) |

## 1. 데이터셋

클래스 순서 (노트북 6번 셀이 쓰는 `data.yaml`, `label.py` 의 `CLASSES`). 라벨 txt 의 첫 숫자가 이 번호입니다. 2026-12-09 부터 5클래스입니다.

| 번호 | 이름 | 사진 수 | 컬러 / 흑백(야간) | 출처 | 파일 이름 |
|------|------|---------|-------------------|------|-----------|
| 0 | `person` | 420 | 373 / 47 | COCO 2017 val (어노테이션 CC BY 4.0, 사진은 Flickr 원저작자 라이선스) | `coco_*` |
| 1 | `water_deer` 고라니 | 489 | 222 / 267 | 기존 무인카메라 데이터 400장, Roboflow waterdeer bounding box (CC BY 4.0) | `A01_*`, `wdeer_*` |
| 2 | `wild_boar` 멧돼지 | 504 | 295 / 209 | LILA Island Conservation Camera Traps (CDLA) | `lila_*` |
| 3 | `pheasant` 꿩 | 307 | 303 / 4 | Roboflow Pheasant (CC BY 4.0) | `pheasant_*` |
| 4 | `teddy_bear` 곰인형 (시연용) | 186 | 186 / 0 | 팀이 Pi 카메라로 촬영 (`data_zips/white_teddy_bear_1209_v1.zip` 흰 곰인형 93장, `black_teddy_bear_1209_v1.zip` 어두운 곳에서 IR 카메라로 찍은 곰인형 93장) | `pi_*` |

- split 은 train 1,230 / val 327 / test 163 장 (2026-12-03 기준, 곰인형 제외). 곰인형 zip 두 개가 train 130 / val 38 / test 18 장(주간 9, 야간 9)을 더합니다.
- 다른 클래스를 추가 학습할 때도 `teddy_bear`(4번)를 빼지 않습니다. 빠진 모델을 Pi 에 넣으면 시연용 곰인형을 찾지 못합니다.
- 사진과 라벨은 `images/<split>/x.jpg` ↔ `labels/<split>/x.txt` 로 1:1 입니다.
- 같은 카메라·같은 장면(연속 촬영) 사진은 한 split 에만 들어가게 나눴습니다. train 과 test 에 거의 같은 사진이 섞이면 점수가 부풀기 때문입니다.
- 멧돼지 test 는 흑백(야간) 29장, 컬러 14장으로 야간 비중이 큽니다. 멧돼지 recall 이 낮으면 야간 사진부터 봅니다.
- 고라니 컬러 사진 중 `wdeer_*` 20장은 YOLO-World 로 상자를 자동으로 그린 뒤 사람이 확인한 것입니다. 나머지는 사람이 그린 상자입니다.
- 꿩 라벨은 꼬리와 펼친 날개를 빼고 몸통만 감쌉니다 (원본 데이터 기준).
- 꿩 사진은 무인카메라가 아닌 일반 사진(640x640)이라 실제 카메라 화면과 분위기가 다릅니다.

클래스별·split 별 컬러/흑백 수를 다시 세려면:

```powershell
python -I tankgirl\models\detection\data_tools\color_table.py tankgirl\models\detection\datasets\animals
```

## 2. Colab 학습

1. **데이터셋 zip 만들기.** `animals` 폴더 **안의** `data.yaml`, `images`, `labels` 를 묶습니다. 폴더째 묶으면 zip 안에 `animals\` 가 한 겹 더 생겨 노트북이 `data.yaml` 을 못 찾습니다.

   ```powershell
   Compress-Archive -Path "tankgirl\models\detection\datasets\animals\*" -DestinationPath "$env:USERPROFILE\Desktop\animals_dataset.zip" -Force
   ```

2. **드라이브에 올리기.** `animals_dataset.zip` 을 압축을 풀지 않고 그대로 구글 드라이브 `MyDrive/` 바로 아래에 올립니다. 압축은 노트북이 풉니다.
3. **노트북 열기.** https://colab.research.google.com → `파일 > 노트북 열기` (`Ctrl+O`) → `업로드` 탭 → `tankgirl/models/detection/train_colab.ipynb`. 드라이브에 zip 을 올린 계정과 같은 계정으로 로그인합니다. 업로드한 노트북은 드라이브 `Colab Notebooks/` 에 사본이 남으니 다음부터는 거기서 엽니다.
4. **GPU 켜기.** `런타임 > 런타임 유형 변경 > T4 GPU`.
5. **실행.** 위 셀부터 차례로 (또는 `런타임 > 모두 실행`). 드라이브 접근을 물으면 같은 계정으로 허용합니다.
6. **결과 받기.** 6번 셀이 저장소 `data_zips/` 의 Pi 사진 zip 을 GitHub 에서 받아 데이터셋에 합칩니다(예전 `pi_*` 는 먼저 지움). 9번 셀이 클래스별 test 점수를, 10번 셀이 `MyDrive/animal_detection_result.zip` 백업을, 11번 셀이 PC 로 내려받기를, 12번 셀이 Pi 용 NCNN 모델 `MyDrive/animal_yolo26n_ncnn_model.zip` 을 만듭니다 (5절).

### 추가 학습 (지난 모델에서 이어 배우기)

- 지난 결과 zip 의 `weights/best.pt` 를 드라이브 `MyDrive/best.pt` 로 올리면 7번 셀이 그 가중치에서 50 에폭 학습함 (`START_WEIGHTS`). 없으면 `yolo26n.pt` 로 100 에폭 처음부터 학습함
- 데이터셋은 새 사진만이 아니라 기존 사진과 합친 `animals` 전체를 씀. 새 사진만으로 학습하면 다른 클래스를 잊음
- Pi 에서 모은 사진 묶음은 `data_zips/` 에 커밋해 두면 노트북 6번 셀이 합침. PC 에서 직접 합치는 순서는 [tankgirl/README.md](../../README.md) 3절 4단계

### 중간에 멈췄다가 이어서 학습하기

YOLO 는 에폭마다 `weights/last.pt` 를 저장합니다. 노트북 기본값 `RUNS_DIR = "/content/runs/train"` 은 Colab 임시 공간이라 **연결이 끊기면 지워집니다**. 이어서 하려면 학습 셀에서 저장 위치를 드라이브로 바꿉니다.

```python
RUNS_DIR = "/content/drive/MyDrive/runs/train"
```

끊긴 뒤에는 런타임 다시 연결 → GPU 확인 → 2~6번 셀(드라이브 연결, 압축 풀기, Pi 사진 합치기, 설치) 다시 실행 → 학습 셀 **대신** 아래를 실행합니다. 학습 셀을 다시 돌리면 같은 `animal_detection` 폴더에 처음부터 다시 학습합니다.

```python
from ultralytics import YOLO
model = YOLO("/content/drive/MyDrive/runs/train/animal_detection/weights/last.pt")
model.train(resume=True)
```

`RUNS_DIR` 을 드라이브로 바꿨다면 결과가 이미 드라이브에 있으므로 10번 셀(백업)은 건너뛰어도 됩니다. 단 11번 셀(내려받기)은 10번 셀이 만든 zip 을 받으므로 10번 없이 실행하면 오류가 납니다.

## 3. 결과 zip 쓰기

`animal_detection_result.zip` 은 실행 파일이 아니라 학습 결과 묶음입니다.

| 파일 | 쓰임 |
|------|------|
| `weights/best.pt` | 학습된 모델 (평가·탐지·변환에 씀) |
| `weights/last.pt` | 마지막 에폭 모델 (이어서 학습할 때만) |
| `results.png`, `results.csv` | 에폭별 loss·mAP. val 점수가 더 오르지 않으면 충분히 학습된 것 |
| `confusion_matrix.png` | 어떤 클래스를 무엇과 헷갈리는지 |
| `val_batch*_pred.jpg` | 모델이 실제로 그린 상자 |

PC 에서 `evaluate.py`, `detect.py` 가 바로 읽도록 압축을 이 위치에 풉니다.

```powershell
Expand-Archive "$env:USERPROFILE\Downloads\animal_detection_result.zip" -DestinationPath "tankgirl\models\detection\runs\train\animal_detection" -Force
```

`tankgirl\models\detection\runs\train\animal_detection\weights\best.pt` 가 생기면 됩니다.

## 4. 성능 측정

```powershell
python tankgirl\models\detection\training\evaluate.py
```

test 세트(학습에 쓰지 않은 사진)로 채점합니다. GPU 가 없으면 몇 분 걸립니다.

| 지표 | 뜻 |
|------|----|
| precision | 모델이 "있다"고 한 상자 중 맞은 비율 (헛것을 덜 잡나) |
| recall | 실제 대상 중 찾아낸 비율 (덜 놓치나). **목표 0.85 이상** ([PROJECT_PLAN.md](../../../docs/planning/PROJECT_PLAN.md)) |
| mAP50 | 정답과 50% 이상 겹치면 맞은 것으로 친 종합 점수 |
| mAP50-95 | 겹침 기준 50~95% 평균. 상자 위치까지 정확한가 |

출력 표의 `all` 아래 줄이 클래스별 점수입니다. 클래스별 recall 을 따로 뽑으려면:

```python
from ultralytics import YOLO
m = YOLO(r"tankgirl\models\detection\runs\train\animal_detection\weights\best.pt")
r = m.val(data=r"tankgirl\models\detection\datasets\animals\data.yaml", split="test", imgsz=640, workers=0)
for i, name in m.names.items():
    p, rc, ap50, ap = r.box.class_result(i)
    print(f"{name:12s} precision {p:.3f}  recall {rc:.3f}  mAP50 {ap50:.3f}")
```

결과 그림은 `tankgirl\models\detection\runs\val\animal_detection\` 에 저장됩니다.

## 5. 탐지 확인과 Pi 에 올리기

**PC 웹캠으로 확인**

```powershell
python tankgirl\models\detection\inference\detect.py
```

화면 왼쪽 위에 `signal: PERSON / water_deer / wild_boar / pheasant / NONE` 이 나옵니다. `q` 로 끝냅니다.
지금 `detect.py` 는 사람을 COCO 사전학습 모델(`yolo26n.pt`)로 따로 찾습니다. 새 데이터셋에는 `person` 이 들어 있으므로, test 에서 사람 recall 이 충분하면 모델 하나로 합칠 수 있습니다.
카메라 백엔드는 OS 에 따라 자동으로 선택됩니다 (Pi/리눅스는 `cv2.CAP_V4L`, Windows/Mac 은 기본 백엔드). 카메라가 여러 대면 `--camera 1` 처럼 장치 번호를 지정합니다.

**Pi 용 NCNN 으로 변환**

Colab 노트북 12번 셀이 같은 변환을 하고 폴더 이름까지 `animal_yolo26n_ncnn_model` 로 맞춰 줍니다. PC 에서 직접 바꿀 때는:

```powershell
yolo export model="tankgirl\models\detection\runs\train\animal_detection\weights\best.pt" format=ncnn imgsz=416
```

- 생긴 `best_ncnn_model/` 폴더 이름을 `animal_yolo26n_ncnn_model` 로 바꿔 저장소의 `tankgirl/models/detection/` 에 있는 같은 이름 폴더와 바꿔 커밋·푸시하고, 라즈베리파이에서 `cd ~/TankGirl && git pull` 로 받습니다 (`lib/yolo_detect.py` 의 `ANIMAL_DIR`).
- 클래스는 `person / water_deer / wild_boar / pheasant / teddy_bear` 5개이고, `label.py` 의 `CLASSES` 와 같은 순서입니다.
- 저장소의 모델(2026-12-09 두 번째 교체, `runs/train_teddy6`)은 4클래스 `best.pt` 에서 곰인형 186장(주간 93, 야간 IR 93)을 합쳐 50 에폭 추가 학습한 결과임. 다른 클래스는 기존 데이터셋 그대로
- Pi 와 같은 조건(입력 416, conf 0.25, 겹친 상자 하나만)으로 잰 test 재현율, 흰 곰인형만 넣은 이전 모델 → 지금 모델: person 0.650 → 0.650, water_deer 1.000 → 1.000, wild_boar 0.761 → 0.696, pheasant 1.000 → 1.000, 곰인형 주간 1.000 → 1.000, **곰인형 야간 0.000 → 1.000** (이전 모델은 야간 곰인형 9장을 모두 person 으로 잡음). 멧돼지는 46개 중 3개 덜 잡아 다음 추가 학습에서 보강이 필요함. 야간 test 는 한 번에 찍은 9장뿐이라 다른 장소·거리에서는 더 낮을 수 있음 (추정)
- Pi 추론 시간은 `benchmark/dual_ncnn_pi_benchmark.py` 로 잽니다 (`--source images --images <사진 폴더>`, 결과는 `benchmark/results/`).

## 6. 데이터셋 다시 만들기 (`data_tools/`)

데이터셋을 만들 때 쓴 스크립트입니다. 내려받은 파일은 각자 빈 폴더에 두고, 스크립트는 그 밖에서 경로를 인자로 넘겨 실행합니다 (`python -I`).

| 스크립트 | 하는 일 | 필요한 것 |
|----------|---------|-----------|
| `coco_person.py` | COCO val2017 에서 사람 사진을 골라 class 0 으로 저장. 군중 상자 있는 사진, 사람이 너무 작은 사진 제외 | `annotations_trainval2017.zip` 의 `instances_val2017.json` |
| `lila_boar.py` | LILA pig 사진을 class 2 로 저장. 카메라 단위 split, 30초 안 연속 촬영은 1장, 상자가 화면 60% 초과·0.3% 미만이면 제외 | `island_conservation_camera_traps_1.02.json` |
| `lila_boar_color.py` | 위에서 안 쓴 멧돼지 컬러 사진만 추가 (기존 카메라 split 을 따름) | 위와 같음 |
| `pheasant_split.py` | Roboflow 꿩 내보내기를 class 3 으로 변환. 폴리곤 → 상자, 증강 사본은 원본당 1장 | Roboflow YOLO zip 을 푼 폴더 |
| `waterdeer_color_add.py` | Roboflow 고라니 내보내기에서 라벨 있는 컬러 사진만 class 1 로 추가 (같은 분 장면 단위 split) | Roboflow YOLO zip 을 푼 폴더 |
| `waterdeer_autolabel.py` | 라벨이 빈 고라니 컬러 사진에 YOLO-World(`deer`)로 상자 후보와 확인용 그림 생성 | `yolov8l-worldv2.pt` |
| `waterdeer_auto_add.py` | 확인을 마친 자동 라벨 사진을 추가 (빼고 싶은 번호 지정) | 위 결과 폴더 |
| `color_table.py` | 클래스·split 별 컬러/흑백 수 | 데이터셋 폴더 |

내려받는 곳:

- COCO 어노테이션: http://images.cocodataset.org/annotations/annotations_trainval2017.zip
- LILA 메타데이터: https://storage.googleapis.com/public-datasets-lila/islandconservationcameratraps/island_conservation_camera_traps_1.02.zip
- Roboflow (로그인 후 `Download Dataset` → YOLO 형식 → `Download zip to computer`): [waterdeer bounding box](https://universe.roboflow.com/thispath/waterdeer-bounding-box), [Pheasant](https://universe.roboflow.com/ramov/pheasant)

출처 라이선스(CC BY 4.0, CDLA)는 결과물을 공개할 때 출처 표기가 필요합니다.
