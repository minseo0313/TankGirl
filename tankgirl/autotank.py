#############################################################################################
#
# <autotank.py>  학습한 모델로 자동 동작: 주행 CNN 으로 자율주행 + YOLO 로 동물 탐지
#
# $ sudo python3 autotank.py <프로젝트>      예) sudo python3 autotank.py wayA
#
# tankgirl.py(기능 시험용)와 코드를 같이 씁니다. 다른 점만 여기서 정합니다.
#   - YOLO 를 쓸지 묻지 않고 항상 불러옴
#   - 학습한 동물(고라니·멧돼지·꿩)과 시연용 곰인형을 모두 탐지
#   - 동물을 보면 부저 한 번 + 전조등만 켜고, 바퀴는 멈추지 않음
# 주행 모델은 data/drive/<프로젝트>/_<프로젝트>_*.pt (또는 ~/Downloads/), 차선 영역은 gtank.py 가 저장한 값.
# 자율주행 시작은 [G], 정지 [Space], 종료 [X]. 나머지 키는 tankgirl.py 머리 주석과 같습니다.
#
#############################################################################################
import os
import runpy
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, 'lib'))
import yolo_detect as yd                                      # tankgirl.py 와 같은 모듈 객체를 씀

yd.ANIMAL_NAMES = ('water_deer', 'wild_boar', 'pheasant', 'teddy_bear')    # 학습한 동물 모두 + 시연용 곰인형 (tankgirl.py 시험은 멧돼지, 곰인형만)

if len(sys.argv) < 2:
    print('[autotank] 주행 프로젝트 이름이 없어 자율주행 없이 탐지만 합니다. 예) sudo python3 autotank.py wayA')
runpy.run_path(os.path.join(BASE_DIR, 'tankgirl.py'), init_globals={'AUTOTANK': True}, run_name='__main__')
