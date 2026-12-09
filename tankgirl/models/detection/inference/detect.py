
import argparse
import sys
from pathlib import Path

import cv2
from ultralytics import YOLO

VISION_DIR = Path(__file__).resolve().parent.parent
ANIMAL_WEIGHTS = VISION_DIR / "runs" / "train" / "animal_detection" / "weights" / "best.pt"
PERSON_WEIGHTS = "yolo26n.pt"  # 커스텀 데이터셋에 사람 클래스가 없어 COCO 사전학습 가중치로 사람만 탐지
PERSON_CLASS_ID = 0
CONF_THRESHOLD = 0.5

SIGNAL_PERSON = "PERSON"
SIGNAL_NONE = "NONE"


def load_models():
    if not ANIMAL_WEIGHTS.exists():
        raise FileNotFoundError(
            f"학습된 동물 탐지 모델이 없습니다: {ANIMAL_WEIGHTS}\n"
            "먼저 tankgirl/models/detection/training/train.py 로 학습을 완료하세요."
        )
    animal_model = YOLO(str(ANIMAL_WEIGHTS))
    person_model = YOLO(PERSON_WEIGHTS)
    return animal_model, person_model


def get_signal(frame, animal_model, person_model, conf=CONF_THRESHOLD):
    """
    한 프레임에서 탐지 신호만 계산해서 돌려준다. (제어 로직은 담당 범위 밖)

    반환: {"signal": str, "conf": float}
      - 사람이 탐지되면 동물과 동시에 탐지돼도 항상 "PERSON" (안전 우선)
      - 사람 없이 목표 동물이 탐지되면 해당 클래스명 (예: "water_deer", "wild_boar")
      - 아무것도 탐지되지 않으면 "NONE"

    이 신호를 받아 실제로 모터·자극 장치를 제어하는 로직은 이 모듈이 담당하지 않는다.
    다른 모듈(예: 자율주행 제어 쪽)에서 get_signal() 의 반환값만 가져다 쓰면 된다.
    """
    person_result = person_model.predict(
        frame, classes=[PERSON_CLASS_ID], conf=conf, verbose=False
    )[0]
    if len(person_result.boxes) > 0:
        boxes = [
            (tuple(b.xyxy[0].tolist()), "person", float(b.conf[0]))
            for b in person_result.boxes
        ]
        return {
            "signal": SIGNAL_PERSON,
            "conf": float(person_result.boxes.conf.max()),
            "boxes": boxes,
        }

    animal_result = animal_model.predict(frame, conf=conf, verbose=False)[0]
    if len(animal_result.boxes) > 0:
        best_idx = int(animal_result.boxes.conf.argmax())
        cls_id = int(animal_result.boxes.cls[best_idx])
        label = animal_model.names[cls_id]
        boxes = [
            (tuple(b.xyxy[0].tolist()), animal_model.names[int(b.cls[0])], float(b.conf[0]))
            for b in animal_result.boxes
        ]
        return {
            "signal": label,
            "conf": float(animal_result.boxes.conf[best_idx]),
            "boxes": boxes,
        }

    return {"signal": SIGNAL_NONE, "conf": 0.0, "boxes": []}


def open_camera(index=0):
    # 라즈베리파이(Linux)는 V4L2 백엔드로 열어야 하지만, PC(Windows/Mac) 에서는
    # CAP_V4L 자체가 없어 열리지 않으므로 OS 에 맞는 백엔드를 고른다.
    if sys.platform.startswith("linux"):
        cap = cv2.VideoCapture(index, cv2.CAP_V4L)
    else:
        cap = cv2.VideoCapture(index)
    cap.set(3, 640)  # 가로
    cap.set(4, 480)  # 세로
    return cap


def main():
    parser = argparse.ArgumentParser(description="웹캠으로 탐지 신호 확인")
    parser.add_argument(
        "--camera", type=int, default=0, help="카메라 장치 인덱스 (기본값 0)"
    )
    args = parser.parse_args()

    animal_model, person_model = load_models()

    cap = open_camera(args.camera)
    if not cap.isOpened():
        raise RuntimeError("카메라를 열 수 없습니다.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        result = get_signal(frame, animal_model, person_model)

        for (x1, y1, x2, y2), label, box_conf in result["boxes"]:
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            cv2.putText(
                frame,
                f"{label} {box_conf:.2f}",
                (int(x1), max(0, int(y1) - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
            )

        cv2.putText(
            frame,
            f"signal: {result['signal']} ({result['conf']:.2f})",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2,
        )
        cv2.imshow("Detection Signal", frame)

        # q를 누르면 종료
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
