# 주행 모델 (models/driving)

차선 주행 CNN(`NvidiaModel`) 자리입니다. 지금 `tankgirl.py` 는 기존처럼 `~/Downloads/_<프로젝트>_*.pt` 에서 주행 모델을 읽습니다.
탐지 모델(YOLO)은 옆 [detection/](../detection/README.md) 폴더에 있습니다.

| 파일·폴더 | 내용 |
|-----------|------|
| `data_zips/` | `gtank.py` 모드 1로 찍은 주행 사진 묶음 (200×66 YUV, 파일 이름에 조향각) |
| `results/<zip 이름>/` | 학습 결과. 실행마다 `_wayA_model_check.pt`(모델), `hist.npy`(손실), `loss.png`(손실 곡선). `tankgirl.py` 는 이 폴더를 읽지 않음 |
| `training/train_local.py` | PC 학습. `aicar/aicarA.ipynb` 와 같은 모델·설정, `aicar/dl.py` 기본값과 같은 분할 |

```
uv run --no-project --python 3.12 --with torch --with opencv-python-headless --with scikit-learn \
  python tankgirl/models/driving/training/train_local.py tankgirl/models/driving/data_zips/wayA_1210_v1.zip <결과 폴더>
```

- 결과 폴더에 `_wayA_model_check.pt`(평가 손실이 가장 낮은 모델)와 `hist.npy`(에폭별 훈련·평가 손실)가 생김. 결과 폴더가 이미 있으면 멈춤
- `PATIENCE=100000` 을 앞에 붙이면 조기 종료 없이 `EPOCHS`(기본 300)까지 학습함

## 1차 학습 결과 (2026-12-10, `wayA_1210_v1.zip`)

- 사진 256장: `wayA_1` 주간 126장, `wayA_2` 야간 IR 130장
- 분할: 훈련 200 · 평가 49 · 시험 7 (`dl.py` 조향각 구간 7개, 평가 비율 0.2, 시험은 학습 제외)

| 실행 | 평가 R² | 평가 평균 오차 | 시험 평균 오차 |
|------|---------|----------------|----------------|
| 노트북 설정 그대로 (35 에폭에서 조기 종료) | 0.1% | 26.3° | 31.7° |
| 조기 종료 끔 (300 에폭, 가장 좋은 에폭 137) | 13.9% | 23.0° | 35.2° |

- 결과 파일: 위 표 순서대로 `results/wayA_1210_v1/notebook/`, `results/wayA_1210_v1/no_early_stop/`
- 노트북 설정은 모든 사진에 약 −5° 를 냄 (평균값만 배움)
- 조기 종료를 끄면 훈련 사진 R² 70.4% 까지 맞추지만 평가·시험 사진은 맞추지 못함
- 원인: 사진에 따라갈 차선이 없음. 조향각 순서로 고른 사진에서 −98° 와 +66° 가 모두 마루 바닥과 가구만 보이고 차선 테이프가 보이지 않음 (표본 확인, 256장 전부는 보지 않음)
- 이 결과 모델은 Pi 에 올리지 않음

다음 수집:

1. 바닥에 테이프로 차선 트랙을 만듦
2. `gtank.py` 모드 1로 차선을 따라 다시 촬영하고, 차선 영역도 그 차선에 맞춰 다시 지정함
3. 주간·야간을 따로 먼저 학습함
