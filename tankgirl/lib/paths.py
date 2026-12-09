# 실행 파일(tankgirl.py, autotank.py, gtank.py, label.py)이 함께 쓰는 폴더 위치.
# 모두 tankgirl/ 기준이라 어느 폴더에서 실행해도 같은 곳에 저장하고 읽습니다.
import os
import re
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # tankgirl/
DATA_DIR = os.path.join(BASE_DIR, 'data')                  # 수집한 데이터 (git 에 넣지 않음)
DRIVE_DIR = os.path.join(DATA_DIR, 'drive')                # 주행: data/drive/<프로젝트>/ 에 사진, 차선 영역(_track.pickle), 주행 모델(.pt)
DETECT_DIR = os.path.join(DATA_DIR, 'detect')
DETECT_RAW_DIR = os.path.join(DETECT_DIR, 'raw')           # 탐지: data/detect/raw/<이름>_<월일>_v<번호>/ 에 사진(.jpg)과 라벨(.txt)
DETECT_DELETED_DIR = os.path.join(DETECT_DIR, 'deleted')   # label.py [D] 로 치운 사진
DETECT_NAME = 'pi'                                         # gtank.py 탐지 사진 이름을 입력하지 않을 때 쓰는 이름
ZIP_NAME = 'yolo_dataset'                                  # label.py --zip 이름을 입력하지 않을 때 쓰는 이름 → data/detect/<이름>_<월일>_v<번호>.zip
MODEL_DETECT_DIR = os.path.join(BASE_DIR, 'models', 'detection')   # YOLO NCNN 모델 폴더 2개를 여기에 풂

def cleanName(name, default):
    '''폴더·파일 이름에 쓸 수 있는 글자(글자·숫자·_·-)만 남김. 비면 default.'''
    return re.sub(r'[^\w-]', '', name or '') or default

def versionName(folder, name, ext='', day=None):
    '''folder 안에서 겹치지 않는 <name>_<월일>_v<번호><ext>. 같은 이름·날짜가 이미 있으면 번호를 하나 올림.'''
    day = day or time.strftime('%m%d')
    pat = re.compile(r'^%s_%s_v(\d+)%s$' % (re.escape(name), day, re.escape(ext)))
    names = os.listdir(folder) if os.path.isdir(folder) else []
    nums = [int(m.group(1)) for m in map(pat.match, names) if m]
    return '%s_%s_v%d%s' % (name, day, max(nums, default=0) + 1, ext)

def projectDir(name):
    '''주행 프로젝트 폴더 data/drive/<name>/.'''
    return os.path.join(DRIVE_DIR, name)

if __name__ == '__main__':          # 자체 시험: python3 lib/paths.py
    import tempfile
    d = tempfile.mkdtemp()
    assert versionName(d, 'doll', day='1209') == 'doll_1209_v1'
    for n in ('doll_1209_v1', 'doll_1209_v2', 'doll_1208_v7', 'boar_1209_v5', 'x.zip'):
        os.mkdir(os.path.join(d, n))
    assert versionName(d, 'doll', day='1209') == 'doll_1209_v3'          # 같은 이름·날짜만 셈
    assert versionName(d, 'doll', '.zip', day='1209') == 'doll_1209_v1.zip'
    assert cleanName(' my doll!/.. ', 'pi') == 'mydoll' and cleanName('', 'pi') == 'pi' and cleanName('멧돼지', 'pi') == '멧돼지'
    print('paths 자체 시험 통과')
