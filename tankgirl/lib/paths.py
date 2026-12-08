# 실행 파일(tankgirl.py, autotank.py, gtank.py, label.py)이 함께 쓰는 폴더 위치.
# 모두 tankgirl/ 기준이라 어느 폴더에서 실행해도 같은 곳에 저장하고 읽습니다.
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # tankgirl/
DATA_DIR = os.path.join(BASE_DIR, 'data')                  # 수집한 데이터 (git 에 넣지 않음)
DRIVE_DIR = os.path.join(DATA_DIR, 'drive')                # 주행: data/drive/<프로젝트>/ 에 사진, 차선 영역(_track.pickle), 주행 모델(.pt)
DETECT_DIR = os.path.join(DATA_DIR, 'detect')
DETECT_RAW_DIR = os.path.join(DETECT_DIR, 'raw')           # 탐지: data/detect/raw/<날짜>/ 에 사진(.jpg)과 라벨(.txt)
DETECT_DELETED_DIR = os.path.join(DETECT_DIR, 'deleted')   # label.py [D] 로 치운 사진
DETECT_ZIP = os.path.join(DETECT_DIR, 'yolo_dataset.zip')  # label.py --zip 결과 (학습용)
MODEL_DETECT_DIR = os.path.join(BASE_DIR, 'models', 'detection')   # YOLO NCNN 모델 폴더 2개를 여기에 풂

def projectDir(name):
    '''주행 프로젝트 폴더 data/drive/<name>/.'''
    return os.path.join(DRIVE_DIR, name)
