
from pathlib import Path

from ultralytics import YOLO

VISION_DIR = Path(__file__).resolve().parent.parent
DATA_YAML = VISION_DIR / "datasets" / "animals" / "data.yaml"
RUNS_DIR = VISION_DIR / "runs" / "train"

def main():
    # 1. 사전 학습된 YOLO26n 모델 불러오기
    model = YOLO("yolo26n.pt")

    # 2. 커스텀 데이터셋으로 학습
    results = model.train(
        data=str(DATA_YAML),
        epochs=100,
        imgsz=640,
        batch=8,
        patience=20,
        workers=0,
        project=str(RUNS_DIR),
        name="animal_detection"
    )

    print("학습 완료!")

if __name__ == "__main__":
    main()
