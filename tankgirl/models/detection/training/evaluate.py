
from pathlib import Path

from ultralytics import YOLO

VISION_DIR = Path(__file__).resolve().parent.parent
DATA_YAML = VISION_DIR / "datasets" / "animals" / "data.yaml"
WEIGHTS = VISION_DIR / "runs" / "train" / "animal_detection" / "weights" / "best.pt"

def main():
    # 1. 학습된 모델 불러오기
    model = YOLO(str(WEIGHTS))

    # 2. 분리된 평가(test) 데이터로 검증
    metrics = model.val(
        data=str(DATA_YAML),
        split="test",
        imgsz=640,
        workers=0,
        project=str(VISION_DIR / "runs" / "val"),
        name="animal_detection"
    )

    print(f"precision: {metrics.box.mp:.4f}")
    print(f"recall:    {metrics.box.mr:.4f}")
    print(f"mAP50:     {metrics.box.map50:.4f}")
    print(f"mAP50-95:  {metrics.box.map:.4f}")

if __name__ == "__main__":
    main()
