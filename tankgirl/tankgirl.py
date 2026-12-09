#############################################################################################
#                                                               
# Auto Drive Car  V1.0                                                          <tankgirl.py>
#
# PyTorch 딥러닝 프레임 웍에서 학습된 모델파일에 의하여 자유주행 합니다.
#
# $ python tankgirl.py <이미지 디렉터리>
# 
#
# G, [Home]: 동물 정지 모드를 켜고 자율 주행을 시작합니다. 한 번 더 누르면 모드를 끕니다 (자율주행 중이면 자율주행도 멈춤).
#        모드가 켜져 있으면 방향키·마우스로 달려도 동물이 보이는 동안 정지 + 부저, 사라지면 하던 주행을 이어 갑니다.
# X, [Esc]: 주행을 종료하고 시스템(Command Window)으로 복귀합니다.
# C: 화면의 보여지는 정보를 최소화 하거나 최대로 보여 줍니다.
# D: ToF 거리감지 센서의 동작을 선택하거나 해지 합니다.
# s: 신호등 인식을 켜거나 끕니다 (시작할 때는 꺼짐, 켜면 자율주행 중 적색 신호에서 정지). 소문자만: 대문자 S 는 방향키 → 와 같은 값.
# H: 경적 소리 나게 합니다.
# L: 전조등(Neopixel)을 켜거나 끕니다. 시작할 때는 꺼져 있고, 동물이 보이면 부저와 함께 켜집니다.
# A: 전조등이 자동으로 점등 하거나 수동으로 점등 하도록 선택합니다 (시작할 때는 수동).
#        자동 모드에서 CdS 빛감지 센서에 의하여 어두우면 전조등 On 밝으면 전조등 Off 됩니다.
# [End]: 자율주행 종료합니다.
# [Up]: 전진
# [Left]: 제자리 좌회전
# [Right]: 제자리 우회전
# [Down]: 후진
# 마우스 왼쪽 클릭: 마우스 주행 시작. 커서가 화면 가운데면 직진, 왼쪽·오른쪽이면 그쪽으로 돎 (속도 RUN_SPEED).
#        오른쪽 클릭, [Space], 방향키, [G](모드를 켤 때) 로 끝남. 장애물에서는 멈추고, 동물은 [G] 모드가 켜져 있을 때만 멈춤 (방향키와 같음).
# K: 카메라 서보 계속 돌리기를 켜거나 끕니다 (시작할 때는 가만히 있음, 설정 SCAN_ON 이 켜져 있어야 함).
# O, 0: YOLO 동물·사람 탐지를 켜거나 끕니다 (models/detection/ 안에 탐지 모델이 있을 때).
#        사람이 보이면 정지(적색 신호와 같음), 사람 없이 동물만 보이면 보이는 동안 경적과 전조등.
#        [G] 모드가 켜져 있으면 어느 주행이든 동물이 보이는 동안 정지, 꺼져 있으면 멈추지 않습니다. 카메라 서보는 설정 SCAN_ON 이면 바퀴가 도는 동안만
#        위아래·좌우로 돌고(바퀴가 멈추면 그 자리에서 멈춤), SCAN_ON 을 끄면 정면(SERVO_CENTER)에 고정합니다.
#
#
#                                                               
# 학습 모델파일(*.pt)을 지정하지 않거나 없으면 차량은 수동 조작만 가능합니다.
#
# Control Key
# 80: Home
# 81: Left Arrow
# 82: Up Arrow
# 83: Right Arrow
# 84: Down Arrow
# 85: Page Up
# 86: Page Down                                                               
# 87: End
#                                                               
# 파이토치 최신 버젼에서 view 함수가 reshape 로 변경
#
# FEB 2 2022
#
# SAMPLE Electronics co.                                        
# http://www.ArduinoPLUS.cc                                     
#                                                               
#############################################################################################
HORN_DISTANCE = 350                   # 경적이 울리는 거리
STOP_DISTANCE = 110                   # 차량 정지 거리 (차량 정지, 자율 주행과 수동 전진에서 해당)
RUN_SPEED = 70                        # 60, 70, 80, 90  차량 주행 속도(speed)
ANGLE_GAIN = 0.8                      # 0.7, 0.8, 0.9, 1.0, 1.1  조향각 이득(gain)
downLoads = 'Downloads'               # 디폴트 Down Load 폴더
#--------------------------------------------------------------------------------------------
imageDir = ''                         # 기본 디렉토리 이름
model = None                          # 딥러닝 모델
modelFile = None                      # 딥러닝 생성 모델 파일 이름
MODEL_FILE = False                    # 딥러닝 모델 파일
lightMode = 'MANU'                    # Head Light 동작모드 Auto:자동, Manual:수동 
lightCar = ' '                        # 자동차 종류(램프 동작)
#--------------------------------------------------------------------------------------------
RED     =   0,  0,255                 # Red
GREEN   =   0,255,  0                 # Green
MAGENTA = 255,  0,255                 # Magenta(Pink)
CYAN    = 255,255,  0                 # CYAN(Sky Blue)
YELLOW  =   0,255,255                 # Yellow
WHITE   = 255,255,255                 # White
BLACK   =   0,  0,  0                 # Black
GRAY    = 128,128,128                 # Gray
#--------------------------------------------------------------------------------------------
import os, sys                        # 공용 모듈은 tankgirl/lib/ 에 있음 (실행 파일만 tankgirl/ 바로 아래)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
os.chdir(os.path.dirname(os.path.abspath(__file__)))   # _IMAGE/, sounds/ 같은 상대 경로를 tankgirl/ 기준으로
# autotank.py 가 이 파일을 실행할 때 True 로 넘김: 학습한 모델로 자동 동작 (아래 AUTOTANK 쓰는 곳 참고)
AUTOTANK = globals().get('AUTOTANK', False)
import paths                          # 데이터·모델 폴더 위치 (lib/paths.py)
import VL53L0X                        # ToF Ranger Library
import ts                             # Traffic Signal Library
import NEOPIXEL as nx                 # Adafruit Neopixel Library
import yolo_detect as yd              # YOLO 동물·사람 탐지 (lib/yolo_detect.py)
import settings as cfg                # 실험 설정값 (settings_gui.py 로 실행 중에 바꿈)
import aim                            # 서보 조준 (IF-08)
import stimulus as stim               # 기피 자극 (IF-09)
import event_log                      # 이벤트 기록 (IF-10)
import event_server                   # 원격 조회 API (IF-11)
import control                        # 설정 GUI 의 실험 명령과 상태 (IF-12)
import scenario as scn                # 시나리오 시험: 시퀀스를 이어 순서대로 실행 (설정 GUI 시나리오 탭)
#--------------------------------------------------------------------------------------------
import time                           # 시간(시계) 정보 라이브러리
import glob                           # 검사조건을 통과한 화일 이름 리스트 생성 라이브러리
import pickle                         # 파이썬 객채 저장과 읽기 라이브러리
import cv2 as cv                      # OpenCV 그래픽 라이브러리 version 4.5.1
import numpy as np                    # OpenCV의 이미지 데이터 저장 배열변수 라이브러리
import RPi.GPIO as GPIO               # Raspberry Pi GPIO 핀 라이브러리
from picamera2 import Picamera2       # CSI 카메라 라이브러리
import traceback                      # 오류 발생 위치 확인 라이브러리
import warnings                       # 라이브러리 경고 메시지 제어
import threading                      # 서보모터를 정해진 시간만 돌리고 멈추는 타이머
from gpiozero import AngularServo, Device
from power_check import checkPower   # Raspberry Pi 전압 부족 경고 (lib/power_check.py)
from plain_pickle import loadPlain   # 설정 pickle 을 기본 값만 읽음 (sudo 로 돌아서)
# gpiozero 의 소프트웨어 PWM 경고는 아래 서보모터 초기화에서 한국어 안내로 대신 출력합니다.
warnings.filterwarnings('ignore', message='To reduce servo jitter')
import torch                          # Pytorch
import torch.nn as nn                 # Torch CNN
torch.set_num_threads(2)              # 조향 CNN 은 2코어만: 나머지는 YOLO 탐지 스레드(NCNN)와 카메라·화면이 씀
# Traffic Signal Parameter ------------------------------------------------------------------
TSWIN_XL = 0                                # [0]
TSWIN_XR = 639                              # [1]
TSWIN_YU = 30                               # [2]
TSWIN_YD = 180                              # [3]
maxRadius = 9                               # [4] 원 검출 조건(최대 반지름)
minRadius = 8                               # [5] 원 검출 조건(최소 반지름)
lineLeadAngGREEN = 200                      # [6] 시작(Lead) 라인 각도(/360)
lineTailAngGREEN = 90                       # [7] 종료(Tail) 라인 각도(/360)
lineLeadAngRED = 40                         # [8] 시작(Lead) 라인 각도(/360)
lineTailAngRED = 300                        # [9] 종료(Tail) 라인 각도(/360)
saturationHalfGREEN = 50                    # [10] Saturation 반지름 값 (/128)
saturationHalfRED = 50                      # [11] Saturation 반지름 값 (/128)
HSV_valueGREEN = 50                         # [12] 0~255 이며 작은수에서 가로가 크게 된다. OL:7
HSV_valueRED = 50                           # [13] 0~255 이며 작은수에서 가로가 크게 된다. OL:6
THRESH_GREEN = 50                           # [14] 0~255 이며 큰 수에서 세로가 높아 진다. OL:7
THRESH_RED = 50                             # [15] 0~255 이며 큰 수에서 세로가 높아 진다. OL:6
# Green -------------------------------------------------------------------------------------
HSV_hueLeadGREEN = int(lineLeadAngGREEN/2)  # HSV 색상 좌표계에서 시작(Lead) 라인 각도(/180)
HSV_hueTailGREEN = int(lineTailAngGREEN/2)  # HSV 색상 좌표계에서 종료(Tail) 라인 각도(/180)
HSV_saturationGREEN = saturationHalfGREEN*2 # HSV 색상 좌표계에서 Saturation(/256)
# Red ----------------------------------------------------------------------------------------
HSV_hueLeadRED = int(lineLeadAngRED/2)      # HSV 색상 좌표계에서 시작(Lead) 라인 각도(/180)
HSV_hueTailRED = int(lineTailAngRED/2)      # HSV 색상 좌표계에서 종료(Tail) 라인 각도(/180)
HSV_saturationRED = saturationHalfRED*2     # HSV 색상 좌표계에서 Saturation(/256)
#--------------------------------------------------------------------------------------------
# 차선 감지 영역 
WIN_XL = 0                            # [0] 제어 윈도우 왼쪽 X 값
WIN_XR = 639                          # [1] 제어 윈도우 오른쪽 X 값
WIN_YU = 246                          # [2] 제어 윈도우 위쪽 Y 값
WIN_YD = 459                          # [3] 제어 윈도우 아래쪽 Y값
#--------------------------------------------------------------------------------------------
# Raspberry Pi GPIO Pin Number
MOTOR_L_PWM = 13                      # GPIO.13    왼쪽 모터 펄스폭 변조 (차 앞이 반대라 좌우 핀을 맞바꿈)
MOTOR_L_DIR = 6                       # GPIO.6     왼쪽 모터 방향
MOTOR_R_PWM = 12                      # GPIO.12    오른쪽 모터 펄스폭 변조
MOTOR_R_DIR = 5                       # GPIO.5     오른쪽 모터 방향
BUZZER = 23                           # GPIO.23    경적
MUSIC = 24                            # GPIO.24    후진 사운드
LAMP_R_YELLOW = 20                    # Right Yellow Lamp
LAMP_L_YELLOW = 26                    # Left Yellow Lamp
LAMP_BRAKE = 21                       # 브레이크 Lamp
LIGHT_SENSOR = 25                     # 빛 감지 센서(CdS)
SERVO1_PIN = 17                       # GPIO.17  서보모터 1 신호: 확장보드 P17 = 물리 11번 핀
SERVO2_PIN = 27                       # GPIO.27  서보모터 2 신호: 확장보드 P27 = 물리 13번 핀
# Raspberry Pi GPIO Pin 설정
GPIO.setwarnings(False)               # GPIO 관련 경고 메시지 출력 금지
GPIO.setmode(GPIO.BCM)                # BCM 핀 번호
GPIO.setup(MOTOR_L_DIR,GPIO.OUT)      # 왼쪽 모터 방향
GPIO.setup(MOTOR_R_DIR,GPIO.OUT)      # 오른쪽 모터 방향
GPIO.setup(BUZZER,GPIO.OUT)           # 경적 
GPIO.setup(MUSIC,GPIO.OUT)            # 후진 사운드 
GPIO.setup(LAMP_R_YELLOW,GPIO.OUT, initial=GPIO.LOW)    # 우회전 깜빡이 램프 (시작할 때 꺼짐)
GPIO.setup(LAMP_L_YELLOW,GPIO.OUT, initial=GPIO.LOW)    # 좌회전 깜빡이 램프
GPIO.setup(LAMP_BRAKE,GPIO.OUT, initial=GPIO.LOW)       # 브레이크 램프
nx.lamp(0,0,0)                        # 전조등(네오픽셀)도 끔: 모델 고르는 동안 켜져 있지 않게
GPIO.setup(LIGHT_SENSOR, GPIO.IN, pull_up_down=GPIO.PUD_UP) # 빛감지 센서(CdS) 입력, 풀-업 모드
# DC Motor 설정 ------------------------------------------------------------------------------
class NoMotor:
    '''서보모터에 핀을 넘겨준 모터 자리에 쓰는 빈 모터 (PWM 명령을 무시합니다).'''
    def start(self, duty): pass
    def stop(self): pass
    def ChangeDutyCycle(self, duty): pass

def motorInit(pin, name):
    '''
    모터 PWM 을 500Hz 로 시작합니다.
    서보모터가 같은 핀을 쓰면 모터 PWM 을 만들지 않고 NoMotor 를 반환합니다.
    (같은 핀에 PWM 을 두 번 만들면 RPi.GPIO 가 RuntimeError 를 냅니다.)
    '''
    if pin in (SERVO1_PIN, SERVO2_PIN):
        print('[모터] %s PWM(P%d) 은 서보모터가 사용하므로 끕니다 → 이 모터는 동작하지 않습니다.' % (name, pin))
        return NoMotor()
    GPIO.setup(pin, GPIO.OUT)          # 모터 PWM 신호 출력 핀
    motor = GPIO.PWM(pin, 500)         # 모터 PWM 주파수 500Hz
    motor.start(0)                     # 펄스폭 변조(PWM)값 0 으로 시작
    return motor

MOTOR_L = motorInit(MOTOR_L_PWM, '왼쪽 모터')
MOTOR_R = motorInit(MOTOR_R_PWM, '오른쪽 모터')
#--------------------------------------------------------------------------------------------
tof = VL53L0X.VL53L0X()               # 거리 감지 센서 객체 설정
tofOn = False                         # 거리 센서 측정 중 ([D] 키). 오류·Ctrl+C 종료에도 cleanup() 이 끔
# ==============================
# 서보모터 초기화
# ==============================
SERVO_MIN = 0           # 서보모터 최소 각도
SERVO_MAX = 180         # 서보모터 최대 각도
SERVO_CENTER = 100      # 처음 움직일 때 기준 각도 (설정 SERVO_CENTER 와 같게) (프로그램 시작 직후에는 서보 위치를 알 수 없음)
SERVO2_MIN = 90         # 서보모터 2(좌우)만 90~270도로 씁니다
SERVO2_MAX = 270
SERVO2_CENTER = 180     # 서보모터 2 기준 각도 (설정 PAN_CENTER 와 같게)
SERVO_STEP = 10         # "10도" 키 1회 회전량 (도)
ARROW_PWM = {82: (80, 80), 84: (-70, -70), 81: (-70, 70), 83: (70, -70)}   # 방향키 ↑ ↓ ← → 의 (왼쪽, 오른쪽) 모터 PWM
MOUSE_TURN_GAIN = 0.15                # 마우스 주행: 화면 가운데에서 1px 멀어질 때 좌우 PWM 차이 (gtank.py defMotorAngle 와 같음)
mouseIn = {'x': 400, 'click': None}   # 마우스 콜백이 쓰고 main 루프가 읽음 (x 는 800x480 기준)

def onMouse(event, x, y, flags, param):
    '''왼쪽 클릭 = 마우스 주행 시작, 오른쪽 클릭 = 정지 (gtank.py 와 같은 조작). 모터는 main 루프가 움직입니다.'''
    mouseIn['x'] = min(799, max(0, x * 800 // DISPLAY_X))
    if event == cv.EVENT_LBUTTONDOWN: mouseIn['click'] = 'L'
    elif event == cv.EVENT_RBUTTONDOWN: mouseIn['click'] = 'R'
SERVO1_KEYS = ((ord('1'), 0xB1), (ord('2'), 0xB2))   # 서보 1 왼쪽·오른쪽 계속 (숫자열, 숫자 키패드)
SERVO2_KEYS = ((ord('q'),), (ord('w'),))             # 서보 2 왼쪽·오른쪽 계속
SERVO_SWEEP_STEP = 2    # "계속" 키를 누른 뒤 화면 1장(루프 1회)마다 움직이는 각도 (약 1초에 60도)
SERVO_LEFT = 1          # 왼쪽 = 각도 증가. 실제로 왼쪽·오른쪽이 반대로 돌면 -1 로 바꾸세요.
# 이동 후 이 시간이 지나면 신호를 끊어 힘을 풉니다. 신호를 계속 주면 서보가 위치를 못 잡고 버티며 떨기 때문입니다.
# 너무 짧으면 목표에 닿기 전에 끊겨 "가다가 멈춥니다" (0.5초에서 시작 키 90도 이동이 중간에 멈췄음, 2026-10-29 영상).
SERVO_HOLD_SEC = 1.5
# 펄스 폭: 0도 ~ 180도에 해당하는 신호 길이(초). MG90S 데이터시트 값은 0.5ms ~ 2.5ms 이지만
# 이 서보는 2.5ms 에서 끝에 닿아 버티므로(끼익) 안쪽으로 줄였습니다. 아직 끝에서 버티면 더 줄이세요.
SERVO_MIN_PULSE = 0.0006
SERVO_MAX_PULSE = 0.0024

def servoInit(pin, name, lo=SERVO_MIN, hi=SERVO_MAX):
    '''
    서보모터를 생성합니다. 신호를 보내지 않으므로 이동 키를 누르기 전까지 움직이지 않습니다.
    실패하면 원인을 출력하고 None 을 반환하며, 서보모터 없이 주행·이미지 수집은 계속됩니다.
    '''
    try:
        servo = AngularServo(pin, initial_angle=None, min_angle=lo, max_angle=hi,
                             min_pulse_width=SERVO_MIN_PULSE, max_pulse_width=SERVO_MAX_PULSE)
        print('[서보] %s 준비 완료 (정지, 이동 키를 누르면 움직입니다)' % name)
        return servo
    except Exception as e:
        print('[서보 오류] %s 초기화 실패 → 이 서보모터는 사용하지 않습니다.' % name)
        print('            원인: %s: %s' % (type(e).__name__, e))
        print('            확인: gpiozero 설치, P%d 를 다른 장치가 쓰고 있지 않은지' % pin)
        return None

SERVO1_NAME = 'servo1(P%d)' % SERVO1_PIN      # 터미널 출력용 이름 (확장보드 글씨와 동일)
SERVO2_NAME = 'servo2(P%d)' % SERVO2_PIN
# pigpiod 가 켜져 있으면 하드웨어 타이밍 PWM 으로 서보 떨림을 줄입니다. 없으면 소프트웨어 PWM 그대로.
SERVO2_KEEP_HOLD = False  # True 면 서보 2는 힘을 풀지 않고 위치를 붙잡음 (풀면 카메라 무게·케이블에 밀려 정면이 틀어짐)
try:
    from gpiozero.pins.pigpio import PiGPIOFactory
    Device.pin_factory = PiGPIOFactory()
    SERVO2_KEEP_HOLD = True   # 하드웨어 타이밍이라 계속 붙잡아도 떨지 않음
    print('[서보] pigpio 사용: 하드웨어 타이밍이라 떨림이 줄어듭니다. 서보 2는 위치를 계속 붙잡습니다.')
except (ImportError, OSError) as e:
    print('[서보] pigpio 를 쓸 수 없어 소프트웨어 PWM 사용: 서보가 조금 떨릴 수 있습니다.')
    print('       원인: %s: %s' % (type(e).__name__, e))
    print('       확인: sudo apt install pigpio python3-pigpio, sudo systemctl enable --now pigpiod')
servo1 = servoInit(SERVO1_PIN, SERVO1_NAME)
servo2 = servoInit(SERVO2_PIN, SERVO2_NAME, SERVO2_MIN, SERVO2_MAX)
servoAngle = {SERVO1_NAME: SERVO_CENTER, SERVO2_NAME: SERVO2_CENTER}  # 마지막으로 보낸 각도. 신호를 끊어도 기억합니다.
servoTimer = {SERVO1_NAME: None, SERVO2_NAME: None}    # 이동 후 신호를 끊을 타이머
servoSweep = {SERVO1_NAME: 0, SERVO2_NAME: 0}          # "계속" 방향 (+1 왼쪽 / -1 오른쪽, 0 = 안 함)
checkPower('시작')
POWER_CHECK_PERIOD = 10.0  # 주행 중 전원 상태 확인 간격 (초). vcgencmd 를 기다리므로 짧으면 화면이 멈칫함
#--------------------------------------------------------------------------------------------
# 설정, 조준, 자극, 기록 (settings_gui.py 로 실행 중에 바꾸고 시험합니다) -------------------------
SETTINGS = cfg.load()                 # 값은 applySettings() 로 아래 상수와 탐지 모듈에 들어갑니다
settingsWatcher = cfg.Watcher()       # runtime/settings.json 이 바뀌면 메인 루프에서 다시 읽음
commands = control.CommandReader()    # 설정 GUI 의 실험 명령
STATUS = {}                           # 설정 GUI 와 조회 서버(/api/status)에 보여 줄 상태
STATUS_PERIOD = 1.0                   # 상태 파일 쓰는 간격 (초)
COMMAND_CHECK_SEC = 0.1               # 설정 GUI 명령 파일 확인 간격 (초)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
eventServer = None                    # 원격 조회 서버 (EVENT_SERVER_ON 일 때 __main__ 에서 켬)
scenarioRun = None                    # 실행 중(또는 마지막) 시나리오 (scenario.Player)
scenarioAuto = False                  # scenarioRun 이 동물 확인으로 자동 시작됐는지 (사람이 보이면 자동만 멈춤)
scenarioHorn = False                  # 시나리오가 켠 부저([H] 경적과 같은 GPIO 23)
scenarioLamp = False                  # 시나리오가 켠 전조등([L] 과 같은 네오픽셀)
AUTO_SCENARIO = 'S-A'                 # 설정 AUTO_SCENARIO 가 없는 번호일 때 쓰는 자동 실행 시나리오
TOF_READ_SEC = 0.05                   # 거리 센서 읽기 간격 (초). 매 프레임 읽으면 측정을 기다리느라 루프가 느려질 수 있음
DIST_LOG_SEC = 1.0                   # 거리 센서가 켜져 있으면 이 간격으로 [거리] 값을 기록
AUTO_CONFIRM_SEC = 0.5                # 동물이 이만큼 계속 보여야 자동 대응 (한두 프레임 오탐으로 울리지 않게, DET-03)
ANIMAL_HORN_SEC = 0.5                 # 동물이 잠깐만 보여도 부저를 적어도 이만큼 울림 (보이는 동안은 계속)
SCAN_MAX_DT = 0.2                     # 서보 계속 돌리기: 한 프레임이 오래 걸려도 이 시간만큼만 움직임 (한 번에 튀지 않게)
scanPos = {}                          # 서보 계속 돌리기: 이름 → 지금 각도 (소수, 프레임 사이 조금씩 쌓임)
scanDir = {}                          # 서보 계속 돌리기: 이름 → +1 / -1
# 서보 키 (숫자열, 숫자 키패드, 소문자). 누르면 자동 조준을 MANUAL_OVERRIDE_SEC 동안 쉼 (AIM-06)
SERVO_MANUAL_KEYS = {ord(c) for c in '123qwe'} | {0x80 + ord(c) for c in '123'}   # 0 은 탐지 끄기 키

def aimMove(tilt, pan):
    '''서보 1 = 위아래(tilt), 서보 2 = 좌우(pan). SERVO_HOLD_SEC 뒤 힘을 풉니다.
    servoAngle 이 같아도 보냅니다: 시작 직후에는 실제 위치를 모르는데 servoAngle 은 SERVO_CENTER 로 되어 있으므로.'''
    print('[서보] 조준 이동 → 위아래 %d도, 좌우 %d도 (자동 조준·시나리오·설정 GUI)' % (tilt, pan))
    for servo, name, angle in ((servo1, SERVO1_NAME, tilt), (servo2, SERVO2_NAME, pan)):
        servoSweep[name] = 0
        servoMoveTo(servo, name, angle, '')

def aimHold():
    '''두 서보를 그 자리에서 힘 풀기 (실험 [힘 풀기], 시나리오 중지).'''
    print('[서보] 힘 풀기 (설정 GUI·시나리오)')
    for servo, name in ((servo1, SERVO1_NAME), (servo2, SERVO2_NAME)):
        servoSweep[name] = 0
        servoCancelTimer(name)
        if servo is not None:            # 없는 서보는 조용히 건너뜀 (프레임마다 오류 출력 방지)
            servoSet(servo, name, None, '')

def scanStep(dt):
    '''서보 1(위아래), 2(좌우)를 설정 범위 끝에서 끝까지 SCAN_DEG_PER_SEC 일정한 속도로 왕복합니다.'''
    s = SETTINGS
    for servo, name, lo, hi in ((servo1, SERVO1_NAME, s['AIM_TILT_MIN'], s['AIM_TILT_MAX']),
                                (servo2, SERVO2_NAME, s['AIM_PAN_MIN'], s['AIM_PAN_MAX'])):
        if servo is None:
            continue
        pos = aim.clamp(scanPos.get(name, servoAngle[name]), lo, hi) + scanDir.get(name, 1) * s['SCAN_DEG_PER_SEC'] * dt
        if pos >= hi: pos, scanDir[name] = hi, -1
        elif pos <= lo: pos, scanDir[name] = lo, 1
        scanPos[name] = pos
        if int(round(pos)) != servoAngle[name]:
            servoMoveTo(servo, name, int(round(pos)), '', release=False)

def scanPause():
    '''멈춘 자리에서 SERVO_HOLD_SEC 뒤 힘을 풉니다 (신호를 계속 주면 떨림). 다시 돌 때는 그 자리에서 이어 감.'''
    for servo, name in ((servo1, SERVO1_NAME), (servo2, SERVO2_NAME)):
        if servo is not None and scanPos.pop(name, None) is not None:
            servoMoveTo(servo, name, servoAngle[name], '')

aimer = aim.Aimer(lambda: (servoAngle[SERVO1_NAME], servoAngle[SERVO2_NAME]), aimMove, aimHold)
stimulus = stim.Stimulus(BASE_DIR)
eventLog = event_log.EventLog(BASE_DIR)

def applySettings(s):
    '''설정값을 이 파일의 상수와 탐지 모듈에 넣습니다. 시작할 때와 settings.json 이 바뀔 때 부릅니다.'''
    global SETTINGS, RUN_SPEED, ANGLE_GAIN, HORN_DISTANCE, STOP_DISTANCE, SERVO_CENTER, SERVO_LEFT, SERVO_HOLD_SEC
    global SERVO_STEP, SERVO_SWEEP_STEP
    # 정면 고정 모드(SCAN_ON 끔): 시작할 때(s is SETTINGS)나 켬→끔으로 바뀔 때 한 번 정면으로
    if not s['SCAN_ON'] and (s is SETTINGS or SETTINGS['SCAN_ON']):
        aimer.aimCenter(s)
    SETTINGS = s
    RUN_SPEED, ANGLE_GAIN = s['RUN_SPEED'], s['ANGLE_GAIN']
    HORN_DISTANCE, STOP_DISTANCE = s['HORN_DISTANCE'], s['STOP_DISTANCE']
    SERVO_CENTER, SERVO_LEFT, SERVO_HOLD_SEC = s['SERVO_CENTER'], s['SERVO_LEFT'], s['SERVO_HOLD_SEC']
    SERVO_STEP, SERVO_SWEEP_STEP = s['SERVO_STEP'], s['SERVO_SWEEP_STEP']   # 키보드 서보 속도
    if detector is not None:
        detector.conf, detector.hold = s['DETECT_CONF'], s['DETECT_HOLD_SEC']

def runScenarioActions(actions, frame):
    '''scenario.py 할 일 실행.'''
    global scenarioHorn, scenarioLamp
    for act in actions:
        if act[0] == 'horn':                  # 부저: 메인 루프의 경적 칸에서 켜고 끔
            scenarioHorn = act[1] == 'on'
            continue
        if act[0] == 'lamp':                  # 전조등: 메인 루프의 전조등 칸에서 켜고 끔
            scenarioLamp = act[1] == 'on'
            continue
        if act[0] == 'aim':                   # 그 위치 쪽으로 한 번에 (자동 조준처럼 10도씩 나누지 않음)
            box = (act[1] - 20, act[2] - 20, act[1] + 20, act[2] + 20)
            aimer.moveTo(*aim.computeAim(box, aimer.getAngles(), dict(SETTINGS, AIM_MAX_STEP_DEG=180)), SETTINGS)
        elif act[0] == 'servo_to':                # 그 각도로 (서보 범위로 자름, AIM-03)
            aimer.moveTo(act[1], act[2], SETTINGS)
        elif act[0] == 'servo_pan':               # 좌우 서보(2번)만 (서보 좌우로 쓸기가 프레임마다 조금씩 보냄)
            servoSweep[SERVO2_NAME] = 0
            servoMoveTo(servo2, SERVO2_NAME, int(aim.clamp(act[1], SETTINGS['AIM_PAN_MIN'], SETTINGS['AIM_PAN_MAX'])), '')
        elif act[0] == 'servo_by':                # 지금 각도에서 그만큼 더
            tilt, pan = aimer.getAngles()
            aimer.moveTo(tilt + act[1], pan + act[2], SETTINGS)
        elif act[0] == 'center':
            aimer.aimCenter(SETTINGS)
        elif act[0] == 'hold':
            aimer.aimHold()
        elif act[0] == 'stim':
            stimulus.start(act[1], SETTINGS['STIMULUS_SEC'], SETTINGS)
            for err in stimulus.errors:           # 못 켠 이유를 GUI 진행 로그에 (터미널만 보면 놓치기 쉬움)
                scenarioRun.history.append('          ⚠ %s' % err)
        elif act[0] == 'stim_stop':
            stimulus.stop()
        elif act[0] == 'photo':
            scenarioRun.photo = frame.copy()      # 탐지한 순간의 화면을 기록에 씀
        elif act[0] == 'log':
            eventLog.write(act[1], photo=scenarioRun.photo if scenarioRun.photo is not None else frame)

def handleCommand(c, frame, personSeen, detectOk):
    '''설정 GUI 실험 명령을 실행하고 결과 문장을 돌려줍니다.'''
    global scenarioRun, scenarioAuto
    name, a, s = c['cmd'], c.get('args') or {}, SETTINGS
    moves = ('aim_center', 'aim_angle', 'aim_point', 'stim_start')
    try:
        if name in moves and not detectOk and not s['ALLOW_WITHOUT_DETECT']:
            return '탐지가 꺼져 있어 사람을 확인할 수 없음 → 거부 (SAFE-08, 설정 안전 탭에서 허용 가능)'
        if name.startswith('aim_'):
            aimer.pause(s['MANUAL_OVERRIDE_SEC'])       # 시험하는 동안 자동 조준이 덮어쓰지 않게
        if name == 'aim_center':
            return '가운데로 → 위아래 %d, 좌우 %d' % aimer.aimCenter(s)
        if name == 'aim_angle':
            return '각도 → 위아래 %d, 좌우 %d' % aimer.moveTo(int(a['tilt']), int(a['pan']), s)
        if name == 'aim_point':
            x, y = int(a['x']), int(a['y'])
            t = aimer.aimAt((x - 20, y - 20, x + 20, y + 20), s, force=True)
            return '(%d, %d) 조준 → 위아래 %d, 좌우 %d' % (x, y, t[0], t[1])
        if name == 'aim_hold':
            aimer.aimHold()
            return '힘 풀기'
        if name == 'stim_start':
            ok = stimulus.start(a['kind'], s['STIMULUS_SEC'], s)
            return '%s %s' % (a['kind'], '시작' if ok else '실패 (터미널 확인)')
        if name == 'stim_stop':
            stimulus.stop()
            return '자극 정지'
        if name == 'scenario_start':
            scenarioRun = scn.Player(str(a['id']), time.time())
            scenarioAuto = False                # 직접 시작한 시나리오는 사람이 보여도 계속
            if not detectOk:                    # 시나리오는 "동물이 있다고 보고" 순서대로 실행 (규칙 기반 시험)
                scenarioRun.history.append('  탐지 꺼짐: 동물이 있다고 보고 순서대로 진행 (사람 확인 안 됨)')
                return '%s 시작 (탐지 꺼짐, 사람 확인 안 됨: 주변을 직접 살피세요)' % a['id']
            return '%s 시작' % a['id']
        if name == 'scenario_stop':
            if scenarioRun is None or scenarioRun.done:
                return '실행 중인 시나리오 없음'
            runScenarioActions(scenarioRun.stop(time.time(), 'GUI [중지]'), frame)
            return '%s 중지' % scenarioRun.sid
        if name == 'log_test':
            rec = eventLog.write({'species': 'test', 'result': a['result'], 'zone': None}, photo=frame)
            return '기록 %s' % rec['id'] if rec else '기록 실패 (터미널 확인)'
    except (KeyError, TypeError, ValueError, OverflowError) as e:
        return '명령 오류: %s' % e
    return '모르는 명령'

def publicStatus():
    '''조회 서버(/api/status)용 상태. 내부 오류 문장은 빼고, 메인 루프가 고치는 중인 dict 대신 복사본.'''
    s = dict(STATUS)
    s['detect_error'] = bool(s.get('detect_error'))
    s.pop('last_command', None)
    return s
#--------------------------------------------------------------------------------------------
viewWin = np.zeros((480,800,3),np.uint8)  # 표시되는 윈도우 가로, 세로, 컬러층, 8비트
msgBoxL = cv.imread('./_IMAGE/armL.png',cv.IMREAD_COLOR)
msgBoxR = cv.imread('./_IMAGE/armR.png',cv.IMREAD_COLOR)
#--------------------------------------------------------------------------------------------
# YOLO 를 쓸지 창·카메라를 열기 전에 물음: 답을 기다리는 동안 빈 창이 깨져 보이거나 카메라 로그가 질문을 밀어내지 않게.
# n 이면 ultralytics·모델을 아예 불러오지 않아 시작이 빠르고 CPU 를 덜 씀. 터미널 없이 실행하면(자동 시작 등) 묻지 않고 불러옴.
useYolo = True
if sys.stdin.isatty() and not AUTOTANK:   # autotank.py 는 묻지 않고 항상 탐지
    useYolo = input('YOLO 동물·사람 탐지를 쓸까요? [Y/n] ').strip().lower() != 'n'
cv.namedWindow('Out', cv.WINDOW_NORMAL | cv.WINDOW_FREERATIO)
cv.setWindowProperty('Out', cv.WND_PROP_ASPECT_RATIO, cv.WINDOW_FREERATIO)
# 화면 해상도로 늘려 표시하고(흰 여백 제거) 저장·제어 좌표는 800x480을 유지한다.
import re
import subprocess
display_info = subprocess.check_output(['xrandr', '--current'], text=True)
display_match = re.search(r'current\s+(\d+)\s+x\s+(\d+)', display_info)
if display_match is None:
    raise RuntimeError('xrandr에서 현재 화면 해상도를 확인하지 못했습니다.')
SCREEN_X, SCREEN_Y = map(int, display_match.groups())   # 모니터 전체 해상도
if SCREEN_X <= 0 or SCREEN_Y <= 0:
    raise RuntimeError('화면 해상도는 양수여야 합니다.')
# 화면 나누기 크기: 카메라 창은 왼쪽 위에 800x480 비율로, 오른쪽은 settings_gui.py 가 차지 (설정 화면 탭)
SPLIT_X = int(SCREEN_X * SETTINGS['SPLIT_RATIO'])
SPLIT_Y = min(SCREEN_Y, SPLIT_X * 480 // 800)

def setFullScreen(on):
    '''[F] 키: True 면 모니터 전체, False 면 왼쪽 위 작은 창(화면 나누기 크기). 표시 크기도 함께 바꿉니다.'''
    global DISPLAY_X, DISPLAY_Y, FULL_SCREEN
    FULL_SCREEN = on
    if on:
        DISPLAY_X, DISPLAY_Y = SCREEN_X, SCREEN_Y
        cv.setWindowProperty('Out', cv.WND_PROP_FULLSCREEN, cv.WINDOW_FULLSCREEN)
    else:
        DISPLAY_X, DISPLAY_Y = SPLIT_X, SPLIT_Y
        cv.setWindowProperty('Out', cv.WND_PROP_FULLSCREEN, cv.WINDOW_NORMAL)
        cv.resizeWindow('Out', DISPLAY_X, DISPLAY_Y)
        cv.moveWindow('Out', 0, 0)

setFullScreen(not SETTINGS['SPLIT_SCREEN'])   # 시작은 설정대로 (화면 나누기면 작은 창)

displayBuf = None                     # 표시 크기로 늘린 화면. 크기가 바뀔 때만 새로 만듦 (매 프레임 수 MB 할당 방지)

def showView():
    '''viewWin(800x480)을 표시 크기(DISPLAY_X, DISPLAY_Y)로 늘려 'Out' 창에 띄웁니다.'''
    global displayBuf
    if (DISPLAY_X, DISPLAY_Y) == (viewWin.shape[1], viewWin.shape[0]):
        cv.imshow('Out', viewWin)
        return
    if displayBuf is None or displayBuf.shape[:2] != (DISPLAY_Y, DISPLAY_X):
        displayBuf = np.empty((DISPLAY_Y, DISPLAY_X, 3), np.uint8)
    cv.resize(viewWin, (DISPLAY_X, DISPLAY_Y), dst=displayBuf)
    cv.imshow('Out', displayBuf)

# 첫 카메라 화면 전까지 빈 창(초기화 안 된 화면)이 깨져 보이지 않게 검은 시작 화면을 먼저 그림
cv.putText(viewWin, 'STARTING...', (310, 240), cv.FONT_HERSHEY_COMPLEX_SMALL, 2, WHITE, 2)
showView()
cv.waitKey(1)                         # 창을 실제로 그리게 이벤트 한 번 처리
viewWin[:] = 0

#--------------------------------------------------------------------------------------------
# CSI 카메라는 libcamera 기반이라 cv.VideoCapture(V4L)로는 영상이 None 으로 온다
CAMERA_STALE_SEC = 1.0    # 이 시간 동안 새 영상이 없으면 "카메라 없음"으로 보고 자율주행을 멈춤
CAMERA_RETRY_SEC = 3.0    # 카메라를 못 열거나 읽다 실패하면 이 간격으로 다시 연결

class CameraReader:
    '''카메라를 별도 스레드에서 읽습니다. 카메라가 없거나 끊겨도 주행 루프(창, 키, 센서)는 멈추지 않고,
    다시 연결되면 영상이 이어서 나옵니다.'''
    def __init__(self):
        self.camera = None
        self.frame = None
        self.time = 0.0
        self.error = ''
        self.lock = threading.Lock()
        self.newFrame = threading.Event()  # 새 화면이 오면 주행 루프를 깨움 (짧은 간격으로 확인하며 돌지 않게)
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _open(self):
        cam = Picamera2()
        try:
            # RGB888은 Picamera2에서 OpenCV에 맞는 BGR 바이트 순서로 반환된다.
            cam.configure(cam.create_video_configuration(main={"size": (640, 480), "format": "RGB888"}))
            cam.start()
        except Exception:
            cam.close()
            raise
        return cam

    def _run(self):
        # shortcut: capture_array 가 응답 없이 멈추면(케이블 접촉 불량) 이 스레드도 멈춰 화면만 "NO CAMERA". 그때는 tankgirl.py 재시작
        while self.running:
            try:
                if self.camera is None:
                    self.camera = self._open()
                    print('[카메라] 연결됨')
                f = self.camera.capture_array("main")
                if f is None or f.shape != (480, 640, 3):
                    raise RuntimeError('640x480 컬러 영상이 아님: %s' % (None if f is None else f.shape,))
                with self.lock:
                    self.frame, self.time = f, time.time()
                self.newFrame.set()
                self.error = ''
            except Exception as e:             # 카메라 없음(IndexError), libcamera 오류 등: 주행 루프는 계속
                msg = '%s: %s' % (type(e).__name__, e)
                if msg != self.error:          # 같은 오류를 3초마다 반복 출력하지 않음
                    print('[카메라 오류] %s → %d초마다 다시 연결합니다 (케이블 확인)' % (msg, CAMERA_RETRY_SEC))
                self.error = msg
                self.close()
                time.sleep(CAMERA_RETRY_SEC)
        self.close()                       # stop() 뒤 스레드가 연 카메라도 반납

    def latest(self):
        '''(영상 시각, 최근 CAMERA_STALE_SEC 안의 영상 또는 None). 시각과 영상을 함께 읽어 같은 화면을 두 번 처리하지 않음.'''
        with self.lock:
            return self.time, (self.frame if time.time() - self.time < CAMERA_STALE_SEC else None)

    def stop(self):
        '''종료할 때: 읽기 스레드를 멈춘 뒤 카메라를 닫습니다 (읽는 중에 닫지 않게).'''
        self.running = False
        self.thread.join(timeout=1.0)
        if not self.thread.is_alive():     # 읽기가 1초 넘게 멈춰 있으면 닫지 않음: 스레드가 끝나면서 직접 닫음
            self.close()

    def close(self):
        cam, self.camera = self.camera, None
        if cam is not None:
            try:
                cam.close()
            except Exception as e:
                print('[카메라 오류] 닫기 실패: %s: %s' % (type(e).__name__, e))

camera = CameraReader()               # 종료 처리 cleanup() 에서 닫음
NO_CAMERA_FRAME = np.zeros((480, 640, 3), np.uint8)   # 카메라가 없을 때 대신 보여 줄 화면 (한 번만 만듦)
cv.putText(NO_CAMERA_FRAME, 'NO CAMERA', (200, 240), cv.FONT_HERSHEY_COMPLEX_SMALL, 2, RED, 2)
cv.putText(NO_CAMERA_FRAME, 'check cable / reconnecting', (150, 280), cv.FONT_HERSHEY_COMPLEX_SMALL, 1, WHITE)
#--------------------------------------------------------------------------------------------
class NvidiaModel(nn.Module):
    def __init__(self):
        super(NvidiaModel, self).__init__()
        # elu=Expenential Linear Unit, similar to leaky Relu
        # skipping 1st hiddel layer (nomralization layer), as we have normalized the data
        # Convolution Layers
        self.layer1 = nn.Sequential(
            nn.Conv2d(in_channels=3, out_channels=24, kernel_size=(5, 5), stride=(2, 2)),
            nn.ELU(inplace=True),
            nn.Conv2d(in_channels=24, out_channels=36, kernel_size=(5, 5), stride=(2, 2)),
            nn.ELU(inplace=True),
            nn.Conv2d(in_channels=36, out_channels=48, kernel_size=(5, 5), stride=(2, 2)),
            nn.ELU(inplace=True),
            nn.Conv2d(in_channels=48, out_channels=64, kernel_size=(3, 3)),
            nn.ELU(inplace=True),
            nn.Dropout(0.2),
            nn.Conv2d(in_channels=64, out_channels=64, kernel_size=(3, 3)),
            nn.ELU(inplace=True)
        )
        # Fully Connected Layers
        self.layer2 = nn.Sequential(
            # nn.Flatten(),
            nn.Dropout(0.2),
            nn.Linear(in_features=18 * 64, out_features=100),
            nn.ELU(inplace=True),
            nn.Linear(in_features=100, out_features=50),
            nn.ELU(inplace=True),
            nn.Linear(in_features=50, out_features=10),
            nn.ELU(inplace=True)
        )
        # Output Layer
        self.layer3 = nn.Sequential(
            nn.Linear(in_features=10, out_features=1)
        )
    def forward(self, x):
        x = self.layer1(x)
        #x = x.view(x.shape[0], -1)
        x = x.reshape(x.shape[0], -1)
        x = self.layer2(x)
        x = self.layer3(x)
        return x
# Motor Run Function ------------------------------------------------------------------------
def motorRun(leftMotor, rightMotor):
    '''
    왼쪽 모터와 오른쪽 모터에 PWM 값을 설정합니다.
    부호가 음수(-)이면 후진, 양수(+)이면 전진합니다.
    PWM 값의 범위는 0~100 까지 입니다.
    '''
    amotorL = abs(leftMotor)                   # 왼쪽 모터 PWM 절대값
    if amotorL>100:                            # PWM 값이 100 보다 크면 100 으로 조정
        amotorL = 100
    amotorR = abs(rightMotor)                  # 오른쪽 모터 PWM 절대값
    if amotorR>100:                            # PWM 값이 100 보다 크면 100 으로 조정
        amotorR = 100
    #----------------------------------------------------------------------------------------
    if leftMotor >= 0:                         # 왼쪽 모터의 방향 설정
        GPIO.output(MOTOR_L_DIR,GPIO.LOW)      # 왼쪽 모터 전진 (배선 기준 방향 반대로 바꿈)
    else:
        GPIO.output(MOTOR_L_DIR,GPIO.HIGH)     # 왼쪽 모터 후진
    MOTOR_L.ChangeDutyCycle(amotorL)           # 왼쪽 모터 PWM 값 설정

    if rightMotor >= 0:                        # 오른쪽 모터의 방향 설정
        GPIO.output(MOTOR_R_DIR,GPIO.LOW)      # 오른쪽 모터 전진 (배선 기준 방향 반대로 바꿈)
    else:
        GPIO.output(MOTOR_R_DIR,GPIO.HIGH)     # 오른쪽 모터 후진
    MOTOR_R.ChangeDutyCycle(amotorR)           # 오른쪽 모터 PWM 값 설정
# Servo Move Function -----------------------------------------------------------------------
def servoSet(servo, name, angle, label):
    '''
    서보모터에 값을 보내고 label 을 출력합니다. angle 이 None 이면 신호를 끕니다(정지).
    서보모터가 없거나 오류가 나도 프로그램을 멈추지 않고 원인만 출력하며, 성공하면 True 를 반환합니다.
    '''
    if servo is None:
        print('[서보] %s 는 초기화에 실패해서 사용할 수 없습니다.' % name)
        return False
    try:
        servo.angle = angle
    except Exception as e:
        print('[서보 오류] %s %s 실패: %s: %s' % (name, label, type(e).__name__, e))
        return False
    if label: print('[서보] %s %s' % (name, label))
    return True

servoTimerLock = threading.Lock()     # 타이머가 신호를 끊는 순간과 새 명령이 겹치지 않게

def servoCancelTimer(name):
    '''진행 중인 "신호 끊기" 타이머를 취소합니다. 이미 실행 중인 타이머는 끝날 때까지 기다리므로,
    이 함수 뒤에 보내는 각도를 타이머가 덮어쓰지 않습니다.'''
    with servoTimerLock:
        if servoTimer[name] is not None:
            servoTimer[name].cancel()
            servoTimer[name] = None

def servoReleaseIfCurrent(servo, name, timer):
    '''SERVO_HOLD_SEC 뒤 신호를 끊습니다. 그사이 새 명령으로 바뀐 타이머면 아무것도 하지 않습니다.'''
    with servoTimerLock:
        if servoTimer[name] is timer:
            servoTimer[name] = None
            servoSet(servo, name, None, '')

def servoMoveTo(servo, name, angle, label, release=True):
    '''angle 로 이동합니다. release 이면 SERVO_HOLD_SEC 뒤 신호를 끊어 그 자리에서 힘을 풉니다.'''
    servoCancelTimer(name)
    if not servoSet(servo, name, angle, label):
        servoSweep[name] = 0
        return
    servoAngle[name] = angle
    if release and not (SERVO2_KEEP_HOLD and name == SERVO2_NAME):
        timer = threading.Timer(SERVO_HOLD_SEC, lambda: servoReleaseIfCurrent(servo, name, timer))
        timer.daemon = True
        with servoTimerLock:
            servoTimer[name] = timer
        timer.start()

def servoStop(servo, name):
    '''"계속"을 멈추고 신호를 바로 끊습니다. 이동 키는 바로 다시 쓸 수 있습니다.'''
    servoSweep[name] = 0
    servoCancelTimer(name)
    hold = servoAngle[name] if SERVO2_KEEP_HOLD and name == SERVO2_NAME else None   # None = 힘 풀기
    servoSet(servo, name, hold, '정지 (%d도)' % servoAngle[name])

def servoNext(name, direction, step):
    '''마지막 각도에서 direction(+1 왼쪽 / -1 오른쪽) 으로 step 도 간 각도.
    자동 조준·계속 돌리기와 같은 설정 범위(AIM_TILT_*, AIM_PAN_*) 끝에서 자릅니다 (AIM-03).'''
    tilt = name == SERVO1_NAME
    lo = SETTINGS['AIM_TILT_MIN'] if tilt else SETTINGS['AIM_PAN_MIN']
    hi = SETTINGS['AIM_TILT_MAX'] if tilt else SETTINGS['AIM_PAN_MAX']
    return max(lo, min(hi, servoAngle[name] + direction * SERVO_LEFT * step))

def servoKeepTurning(servo, name, direction):
    '''"계속" 키: 정지 키를 누르거나 끝에 닿을 때까지 direction 쪽으로 움직입니다 (servoSweepStep 이 움직임).
    같은 방향으로 움직이는 중에 같은 키를 한 번 더 누르면 멈춥니다.'''
    if servoSweep[name] == direction:
        servoStop(servo, name)
        return
    servoSweep[name] = direction
    print('[서보] %s %s으로 계속 (같은 키를 한 번 더 누르거나 정지 키로 멈춤)' % (name, '왼쪽' if direction > 0 else '오른쪽'))

def servoSweepStep(servo, name):
    '''메인 루프에서 화면 1장마다 부릅니다. "계속" 중이면 SERVO_SWEEP_STEP 만큼 움직이고, 끝에 닿으면 멈춥니다.'''
    if not servoSweep[name]:
        return
    target = servoNext(name, servoSweep[name], SERVO_SWEEP_STEP)
    if target == servoAngle[name]:
        servoSweep[name] = 0
        servoMoveTo(servo, name, target, '%d도 (범위 끝이라 멈춤)' % target)
        return
    servoMoveTo(servo, name, target, '', release=False)
# Cleanup Function --------------------------------------------------------------------------
def closePinFactory():
    '''
    gpiozero 가 잡고 있는 서보모터 핀(SERVO1_PIN, SERVO2_PIN)을 GPIO.cleanup() 보다 먼저 해제합니다.
    servo.close() 만으로는 핀이 gpiozero 내부 목록에 남아 있어서, 프로그램이 끝날 때
    gpiozero 가 GPIO.cleanup(핀번호) 를 다시 호출합니다. 이때 GPIO.cleanup() 으로 핀 번호
    방식(BCM)이 이미 지워져 있으면 RuntimeError(setmode) 가 납니다.
    핀을 먼저 해제하고 pin_factory 를 비워 두면 종료 시 gpiozero 가 다시 정리하지 않습니다.
    '''
    if Device.pin_factory is not None:
        Device.pin_factory.close()
        Device.pin_factory = None

def servoQuietBeforeClose():
    '''종료할 때 서보를 닫기 전에 "힘 풀기" 타이머를 모두 취소하고 펄스를 끊습니다.
    (이동 직후 끄면 SERVO_HOLD_SEC 타이머가 닫는 도중에 신호를 다시 보내 서보가 움찔함)'''
    for servo, name in ((servo1, SERVO1_NAME), (servo2, SERVO2_NAME)):
        servoSweep[name] = 0
        servoCancelTimer(name)           # 이미 도는 타이머는 끝날 때까지 기다림
        if servo is not None:
            servo.angle = None           # 펄스 끊기: 이 뒤로는 서보에 위치 명령이 가지 않음

def cleanup():
    '''
    프로그램 종료 시 장치를 정리합니다. 정상 종료와 오류 종료 모두 호출됩니다.
    한 단계가 실패해도 나머지 단계는 계속 진행합니다.
    서보모터는 GPIO.cleanup() 보다 먼저 해제해야 종료 시 RuntimeError 가 나지 않습니다.
    '''
    steps = [('모터 정지',         lambda: motorRun(0, 0)),
             ('거리 센서 정지',    lambda: tofOn and tof.stop_ranging()),
             ('전조등 끄기',       lambda: nx.lamp(0,0,0)),
             ('왼쪽 모터 정지',    MOTOR_L.stop),
             ('오른쪽 모터 정지',  MOTOR_R.stop),
             ('서보 신호 끊기',    servoQuietBeforeClose),   # 닫기 전에: 남은 타이머가 닫는 중에 신호를 보내거나 핀이 튀지 않게
             ('서보모터 1 해제',   lambda: servo1 and servo1.close()),
             ('서보모터 2 해제',   lambda: servo2 and servo2.close()),
             ('자극 끄기',         stimulus.close),
             ('조회 서버 끄기',    lambda: eventServer and eventServer.shutdown()),
             ('gpiozero 핀 해제',  closePinFactory),
             ('GPIO 초기화',       GPIO.cleanup),
             ('카메라 반납',       camera.stop),
             ('윈도우 닫기',       cv.destroyAllWindows)]
    for name, step in steps:
        try:
            step()
        except Exception as e:
            print('[종료 처리 오류] %s 실패: %s: %s' % (name, type(e).__name__, e))

# Error Report Function ---------------------------------------------------------------------
def reportError(e):
    '''
    예기치 않은 오류를 읽기 쉽게 출력합니다.
    요약(종류·내용·이 파일의 발생 위치)을 먼저 보여주고, 상세 Traceback 은 아래에 붙입니다.
    '''
    frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename.endswith('tankgirl.py')]
    print('\n' + '=' * 70)
    print('[오류] 프로그램이 오류로 종료되었습니다.')
    print('  종류: %s' % type(e).__name__)
    print('  내용: %s' % e)
    if frames:
        f = frames[-1]
        print('  위치: tankgirl.py %d번 줄 (%s 함수)' % (f.lineno, f.name))
        print('  코드: %s' % f.line)
    print('  → 아래 상세 로그와 함께 위 내용을 공유해 주세요.')
    print('=' * 70)
    print('[상세 로그]')
    traceback.print_exception(type(e), e, e.__traceback__)

#============================================================================================
def main():

    global lightMode, lightCar, scenarioHorn, scenarioLamp, scenarioRun, scenarioAuto, tofOn

    # 상수 값 설정
    RESTART_NUM = 33             # Red 신호 유지 시간(frame단위)
    YM = 240                     # 모터 바 그래프 중앙 위치 (왼쪽, 오른쪽 공통 적용)
    nx.lamp(0,0,0)               # 전조등 끄기
    # 변수 초기 설정
    VIEW_FLAG = True             # 화면 표시 모드
    autoRun = False              # 자동차 동작 상태 (True:자율주행 False:정지)
    guardOn = False              # [G] 동물 정지 모드: 켜져 있으면 자율주행·방향키·마우스 어느 주행이든 동물이 보이면 정지 ([G] 다시 누르면 끔)
    BLINK_LEFT = False           # 왼쪽 깜빡이
    BLINK_RIGHT = False          # 오른쪽 깜빡이
    TOF_FLAG = False             # 거리 감지 센서 동작 상태
    SIGNAL_ON = False            # 신호등 인식 ([s] 키). 꺼져 있으면 ts.trafficSign 을 부르지 않아 프레임이 빨라짐
    tofTest = False              # shortcut: [t] 거리 경적 시험 모드(세워 둔 채로도 빵). 시험이 끝나면 [t] 키와 함께 지우기
    YUV = False                  # NVIDIA Cell 디스프레이 모드
    CDS = 'NIGHT'                # CdS 의 상태기록 Day:밝음, Night:어두움 
    preKey = ord(' ')            # 차량 초기 상태를 정지 상태로 설정
    mouseDrive = False           # 마우스 주행 중 (왼쪽 클릭으로 켜고, 오른쪽 클릭·[Space]·방향키·[G] 로 끔)
    cv.setMouseCallback('Out', onMouse)
    motorLog = None              # 지난번 [DC] 로그 (상태, 원인). 바뀔 때만 한 줄
    guardLog = False             # 지난번 [G] 동물 정지 모드 로그 (켬/끔). 바뀔 때만 한 줄
    distance = None              # 마지막 거리 (mm). 거리 센서가 꺼져 있으면 None
    distLogTime = 0.0            # 마지막 [거리] 주기 로그 시각
    buzzerOn = False             # 지난 프레임 부저 상태 (켜고 끌 때만 로그)
    hornWhy = ''                 # horn 을 켠 원인 ([H] 키, 거리)
    wasCameraOk = True           # 지난 프레임 카메라 상태 (끊기는 순간을 알아내려고)
    distZone = 'far'             # 거리 센서 구간 ('far', 'horn', 'stop'), 바뀔 때만 로그
    PWM_COLOR = GREEN            # 모터 PWM 그래프 색상, GREEN: 수동 조작, RED: 자율 주행
    mL = 0                       # 왼쪽 모터 속도, PWM 값 -100 ~ 0 ~ +100
    mR = 0                       # 오른쪽 모터 속도, PWM 값 -100 ~ 0 ~ +100
    signRedDelay = 0             # 적색 신호가 감지 됬을 때 0 보다 큰 수로 설정, 0 이면 주행 
    angle = 0                    # 조향 각도
    timeCycle = 0                # 실행 주기 시간 (카메라 frame) 
    horn = 0                     # 경적 유지 시간
    blinkCount = 0               # 깜빡이 카운트
    powerTime = time.time()      # 마지막 전원 상태 확인 시각
    DETECT_ON = detector is not None  # YOLO 탐지 동작 상태 ([O] 키로 전환)
    statusTime = 0.0             # 마지막으로 상태 파일을 쓴 시각
    commandTime = 0.0            # 마지막으로 설정 GUI 명령 파일을 확인한 시각
    lastCommand = ''             # 마지막 실험 명령 결과 (설정 GUI 에 표시)
    animalSince = None           # 동물이 계속 보이기 시작한 시각 (자동 대응 확정용)
    lastAutoScare = -1e9         # 마지막 자동 대응 시각 (AUTO_SCARE_COOLDOWN)
    animalStop = False           # 동물이 보여 멈춘 상태 (사라지면 원래대로 주행, 전조등 켬)
    animalHornUntil = 0.0        # 동물이 새로 보였을 때 부저 "빵" 끝 시각
    scanTime = None              # 서보 계속 돌리기: 마지막으로 움직인 시각 (None = 멈춰 있음)
    scanRun = False              # 서보 계속 돌리기를 [K] 키로 켰는지 (시작할 때는 가만히)

    #----------------------------------------------------------------------------------------
    lastFrameTime = 0.0          # 마지막으로 처리한 카메라 화면 시각 (같은 화면을 다시 처리하지 않게)
    distReadTime = 0.0           # 마지막으로 거리 센서를 읽은 시각
    while True:
        if camera.time == lastFrameTime and time.time() - camera.time < CAMERA_STALE_SEC:
            camera.newFrame.wait(0.05)   # 새 화면이 아직 없음: 올 때까지 잠 (같은 화면을 다시 처리하지 않음)
            camera.newFrame.clear()
            continue
        startCycle = time.time()                       # 프레임 시작 시각
        if startCycle - powerTime >= POWER_CHECK_PERIOD:
            powerTime = startCycle
            checkPower('주행 중')                       # 상태가 바뀔 때만 출력
        newSettings = settingsWatcher.poll()           # 설정 GUI 에서 저장하면 바로 반영
        if newSettings:
            applySettings(newSettings)
            print('[설정] 바뀐 값을 반영했습니다')
        if GPIO.input(LIGHT_SENSOR): CDS = 'NIGHT'     # 빛 감지 센서 
        else: CDS = 'DAY'
        if scenarioLamp or animalStop: nx.lamp(255,255,255)   # 시나리오, 동물 정지가 켠 전조등이 먼저
        elif lightMode == 'AUTO' and CDS == 'NIGHT': nx.lamp(255,255,255)  # 전조등 자동 On
        elif lightCar == 'ON':  nx.lamp(255,255,255)   # 전조등 수동 On
        elif lightCar == 'OFF' or lightCar == ' ': nx.lamp(0,0,0)        # 전조등 Off
        # 경적 -------------------------------------------------------------------------------
        buzzer = bool(horn or scenarioHorn or startCycle < animalHornUntil or animalStop)   # animalStop: 동물이 보이는 동안 계속 (지난 프레임 값)
        if buzzer != buzzerOn:                         # 켜고 끌 때만 한 줄
            why = ('시나리오' if scenarioHorn else '동물이 보임' if animalStop or startCycle < animalHornUntil
                   else hornWhy) if buzzer else ''
            print('[경적] %s' % ('켬 ← %s' % why if buzzer else '끔'))
            buzzerOn = buzzer
        if buzzer:                                     # 시나리오, 동물 "빵" 부저도 여기서 울림
            GPIO.output(BUZZER,GPIO.HIGH)
            if horn: horn -= 1                         # 경적 유지 시간 감소
        else: 
            GPIO.output(BUZZER,GPIO.LOW)               # 경적 끄기
        # 카메라로 부터 1 프레임 영상 가져오기 ---------------------------------------------------
        lastFrameTime, frame = camera.latest()         # 카메라 스레드의 최신 영상과 그 시각 (없으면 None, 기다리지 않음)
        cameraOk = frame is not None
        if not cameraOk:                               # 카메라 없음: 검은 화면에 표시하고 나머지 기능은 그대로
            if not wasCameraOk:                        # 끊긴 첫 화면은 기다리지 않고 바로 아래에서 정지
                time.sleep(0.03)                       # 새 화면을 기다릴 일이 없으므로 쉬지 않고 돌지 않게 (약 30번/초)
            frame = NO_CAMERA_FRAME
        if wasCameraOk and not cameraOk:               # 끊기는 순간 하던 동작을 모두 멈춤 ([Space] 와 같음 + 서보 정지)
            print('[카메라] 끊김 → 주행, 자극, 경적, 시나리오, 서보를 모두 멈춥니다 (직접 조작은 다시 가능)')
            autoRun = False; preKey = ord(' '); mL = 0; mR = 0; GPIO.output(MUSIC,GPIO.LOW); mouseDrive = False
            stimulus.stop(); horn = 0
            if scenarioRun is not None:
                runScenarioActions(scenarioRun.stop(time.time(), '카메라 끊김'), frame)
            for servo, name in ((servo1, SERVO1_NAME), (servo2, SERVO2_NAME)):
                if servo is not None: servoStop(servo, name)
        wasCameraOk = cameraOk
        viewWin[0:480,80:720] = frame[0:480,0:640]     # 480 x 640 VGA
        viewWin[0:480,0:0+80] = msgBoxL                # 왼쪽 메시지 박스
        viewWin[0:480,720:720+80] = msgBoxR            # 오른쪽 메시지 박스
        if DETECT_ON and cameraOk: detector.submit(frame)   # 탐지 스레드에 최신 화면 전달 (기다리지 않음)
        needModel = MODEL_FILE and autoRun             # autoRun 은 이 프레임의 화면 표시 뒤([G] 키)에만 켜짐
        if needModel or VIEW_FLAG:                     # 전처리는 자율주행 모델과 미리보기에서만 씀
            image = viewWin[WIN_YU:WIN_YD,WIN_XL+80:WIN_XR+80]   # 트랙 이미지
            image = cv.resize(image,(200,66))              # NVIDEA Image 포맷 (X:200, Y:66)
            if needModel or YUV:                       # YUV 변환·블러는 모델 입력과 YUV 미리보기에서만 씀
                imageYUV = cv.cvtColor(image, cv.COLOR_BGR2YUV)# RGB 색상을 YUV 색상으로 변환
                imageYUVG = cv.GaussianBlur(imageYUV, (3,3), 0) # Gauss 노이즈 제거
        # 신호등 인식 -------------------------------------------------------------------------
        # 적색 신호등이 인식되면 signRedDelay 에 non zero(RESTART_NUM) 를 저장한다.
        # signRedDelay 이 0 이 아니면 차량은 정지하고 0 이 되면 주행 시작한다.
        # signRedDelay 은 1 프레임 에서 1 씩 감소하여 0 이 된다. 
        v = ''
        if SIGNAL_ON and cameraOk:                     # 카메라 없으면(검은 화면) 신호등을 찾지 않음
            try:
                v = ts.trafficSign(viewWin,  # 카메라 없으면(검은 화면) 신호등을 찾지 않음
                        VIEW_FLAG,            # 신호등 데이터 디스프레이
                        TSWIN_XL,             # 카메라 영역 X 축 Left  0~640 
                        TSWIN_YU,             # 카메라 영역 Y 축 Up    0~480 
                        TSWIN_XR,             # 카메라 영역 X 축 Right 0~640 
                        TSWIN_YD,             # 카메라 영역 Y 축 Down  0~480
                        minRadius,            # 신호등 최소 반지름      >8
                        maxRadius,            # 신호등 최대 반지름      <40
                        HSV_hueLeadGREEN,     # Green 시작각
                        HSV_hueTailGREEN,     # Green 종료각
                        HSV_hueLeadRED,       # Red 시작각
                        HSV_hueTailRED,       # Red 종료각
                        HSV_saturationGREEN,  # Green Saturation
                        HSV_saturationRED,    # Red Saturation
                        HSV_valueGREEN,       # Green Value
                        HSV_valueRED,         # Red Value
                        THRESH_GREEN*10,      # Green Threshold
                        THRESH_RED*10         # Red Threshold
                        )
            except Exception as e:                     # 신호등 인식 오류: 기능을 끄고, 걸린 정지는 풀지 않으며 자율주행을 멈춤
                SIGNAL_ON = False
                if autoRun: autoRun = False; preKey = ord(' '); mL = 0; mR = 0
                print('[신호등 오류] 신호등 인식을 끄고 자율주행을 멈춥니다 ([s] 로 다시 켬, [G] 로 다시 출발): %s: %s' % (type(e).__name__, e))

        if v == 'G': signRedDelay = 0                  # 녹색 신호등
        if v == 'R' and preKey == 80: 
            signRedDelay = RESTART_NUM                 # 자율 주행 모드에서 적색 신호등이면 정지
        if signRedDelay > 0:                           # 적색 신호등 이후에 일정시간 지나면 
            signRedDelay -= 1                          # 녹색 신호등이 없어도 주행 시작
        if signRedDelay > 0:                           # 적색 신호등 소등 이후 카운트 표시
            cv.putText(viewWin,f'{signRedDelay:2d}',(750,110),cv.FONT_HERSHEY_PLAIN,1,YELLOW)
        # 방향 지시등 -------------------------------------------------------------------------
        blinkCount += 1
        blinkCount %= 10                               # 10 frame 주기
        if blinkCount > 5:
            if BLINK_LEFT: GPIO.output(LAMP_L_YELLOW,GPIO.HIGH); viewWin[350:380,10:70] = YELLOW
            if BLINK_RIGHT: GPIO.output(LAMP_R_YELLOW,GPIO.HIGH); viewWin[350:380,730:790] = YELLOW
        else:
            GPIO.output(LAMP_R_YELLOW,GPIO.LOW); GPIO.output(LAMP_L_YELLOW,GPIO.LOW) # 노란색 끄기
        # 전방 거리 측정, 경적 발생, 차량 정지 ---------------------------------------------------
        if TOF_FLAG and (distance is None or startCycle - distReadTime >= TOF_READ_SEC):
            try:
                distance = tof.get_distance()            # VL53L0X TOF 거리 센서 측정 값 가져오기
                distReadTime = startCycle                # 그 사이 프레임은 마지막 값을 씀
            except Exception as e:                       # I2C 통신 오류 등: 장애물을 모르는 채 달리지 않도록 자율주행을 멈춤
                print('[거리 오류] 거리 센서를 끄고 자율주행을 멈춥니다 ([D] 로 다시 켬, [G] 로 다시 출발): %s: %s' % (type(e).__name__, e))
                TOF_FLAG = False; distance = None; distZone = 'far'
                GPIO.output(LAMP_BRAKE,GPIO.LOW)
                if autoRun: autoRun = False; preKey = ord(' '); mL = 0; mR = 0
        if TOF_FLAG: 
            if startCycle - distLogTime >= DIST_LOG_SEC:  # 구간이 안 바뀌어도 주기적으로 값 기록
                print('[거리] %dmm' % distance)
                distLogTime = startCycle
            # 구간이 바뀔 때만 한 줄 (매 프레임 찍으면 터미널이 넘침)
            zone = 'stop' if distance < STOP_DISTANCE else 'horn' if distance < HORN_DISTANCE else 'far'
            if zone != distZone:
                driving = preKey == 80 or preKey == 82 or tofTest   # 자율주행 또는 ↑ 전진일 때만 경적·정지
                why = {'far':  '%dmm ≥ 경적 거리 %dmm → 정상' % (distance, HORN_DISTANCE),
                       'horn': '%dmm < 경적 거리 %dmm → %s' % (distance, HORN_DISTANCE, '경적' if driving else '표시만 (전진 중 아님)'),
                       'stop': '%dmm < 정지 거리 %dmm → %s' % (distance, STOP_DISTANCE, '정지, 경적 끔' if driving else '표시만 (전진 중 아님)')}[zone]
                print('[거리] %s' % why)
                distZone = zone
            if VIEW_FLAG:
                if distance < 2000:
                    cv.putText(viewWin, f'{distance:3d} MM', (320,165),cv.FONT_HERSHEY_COMPLEX_SMALL,2,WHITE)
                else:
                    cv.putText(viewWin, f'--- MM', (320,165),cv.FONT_HERSHEY_COMPLEX_SMALL,2,WHITE)
            # 경적 구간에 들어오면 스크린에 정지 표시하고 경적 소리 출력 -----------------------------
            if distance < HORN_DISTANCE:
                cv.circle(viewWin, (400,160), 100, RED, 25)  # 정지 표시
                cv.line(viewWin, (400+70,160-70), (400-70,160+70), RED, 25)
                GPIO.output(LAMP_BRAKE,GPIO.HIGH)        # 브레이크 적색 램프 점등
                if preKey == 80 or preKey == 82 or tofTest:         # 자율 주행(G, Home) 또는 전진(Arrow Up)
                    horn = True; hornWhy = '거리 %dmm < 경적 거리 %dmm' % (distance, HORN_DISTANCE)
                if distance < STOP_DISTANCE:             # 정지 거리
                    horn = False                         # 경적 Off
                    if (preKey == 80 or preKey == 82):   # 자율 주행(80) 또는 수동 주행(82) 확인
                        signRedDelay = RESTART_NUM       # 주행 정지
                        BLINK_LEFT = True; BLINK_RIGHT = True
            else: 
                GPIO.output(LAMP_BRAKE,GPIO.LOW)         # 브레이크 적색 램프 끄기
                if tofTest: horn = False                 # 시험 모드: 멀어지면 경적 끔
        # 동물·사람 탐지 (YOLO) ---------------------------------------------------------------
        # 사람이 보이면 정지하고 자극(경적)을 내지 않습니다. 사람 없이 동물(ANIMAL_NAMES)만 보이면 경적.
        personSeen = False
        animalSeen = False
        boxes = []
        if DETECT_ON:
            personSeen, animalSeen, boxes, inferMs = detector.state()
            if VIEW_FLAG:
                for x1, y1, x2, y2, name, conf in boxes:
                    color = YELLOW if name == 'person' else RED
                    cv.rectangle(viewWin, (x1+80, y1), (x2+80, y2), color, 2)
                    cv.putText(viewWin, f'{name} {conf:.2f}', (x1+80, max(y1-5, 12)), cv.FONT_HERSHEY_PLAIN, 1, color)
                if detector.error:
                    cv.putText(viewWin, 'YOLO ERROR', (560,20), cv.FONT_HERSHEY_COMPLEX_SMALL, 1, RED)
                elif detector.loading:
                    cv.putText(viewWin, 'YOLO LOADING', (560,20), cv.FONT_HERSHEY_COMPLEX_SMALL, 1, YELLOW)
                else:
                    cv.putText(viewWin, f'YOLO {inferMs:4d} mS', (560,20), cv.FONT_HERSHEY_COMPLEX_SMALL, 1, WHITE)
                if personSeen:
                    cv.putText(viewWin, 'PERSON STOP', (300,250), cv.FONT_HERSHEY_COMPLEX_SMALL, 2, YELLOW)
        # 동물이 보이는 동안 부저 + 전조등 (아래 모터 부분에서 정지)
        #   [G] 동물 정지 모드 켬: 자율주행·방향키·마우스 어느 주행이든 사람이 같이 보여도 부저, 바퀴 정지. 동물이 사라지면 하던 주행을 이어 감
        #   [G] 꺼짐: 사람 없이 동물만 보일 때 부저 + 전조등, 바퀴는 그대로
        # 자동 대응(AUTO_SCARE)을 켜면 시나리오가 대신 함
        wasAnimalStop = animalStop
        animalStop = animalSeen and (guardOn or not personSeen) and not SETTINGS['AUTO_SCARE']
        if animalStop and not wasAnimalStop:
            animalHornUntil = startCycle + ANIMAL_HORN_SEC
            if guardOn: print('[탐지] 동물 → [G] 모드: 바퀴 정지 + 부저(보이는 동안) + 전조등%s' % (' (사람도 보임)' if personSeen else ''))
            else:       print('[탐지] 동물 → [G] 꺼짐: 부저(보이는 동안) + 전조등, 바퀴는 그대로')
        elif wasAnimalStop and not animalStop:
            if not animalSeen: print('[탐지] 동물 사라짐 → 부저 끔%s' % (', [G] 모드: 하던 주행 이어 감' if guardOn else ''))
            else:              print('[탐지] 동물 대응 끝 ← %s' % ('[G] 꺼짐 + 사람도 보임' if personSeen else '자동 대응(AUTO_SCARE) 켜짐'))
        # 사람이 보이면 자극 끄고 서보 멈춤 (SAFE-06 일부). 멈춰 있을 때만 동물 쪽 자동 조준 (AIM-02) ----
        # 탐지가 꺼졌거나 오류로 멈추면 사람을 확인할 수 없으므로 자극을 끔 (SAFE-08 일부)
        detectOk = DETECT_ON and detector is not None and detector.error is None and not detector.loading
        # 시나리오 시험 중에는 끄지 않음: 탐지 없이 순서대로 실행하는 시험이므로 (사람이 보이면 아래에서 멈춤)
        if not detectOk and not SETTINGS['ALLOW_WITHOUT_DETECT'] and (scenarioRun is None or scenarioRun.done):
            stimulus.stop()
        # 사람이 보이면 자동 조준만 막음. 직접 시작한 자극·서보 조작은 그대로 (자동 시나리오의 자극은 아래에서 시나리오와 함께 멈춤)
        if not personSeen and SETTINGS['AIM_AUTO'] and animalSeen and not autoRun and mL == 0 and mR == 0 and \
                (scenarioRun is None or scenarioRun.done):
            target = aim.largestBox([b for b in boxes if b[4] in yd.ANIMAL_NAMES])
            if target is not None:
                aimer.aimAt(target, SETTINGS)
        # 카메라 서보 계속 돌리기 (SCAN_ON). 바퀴가 멈췄거나, 사람·동물이 보이거나, 시나리오, 키보드 서보 조작 중에는 그 자리에서 멈춤 ----
        # mL, mR 은 아직 이번 프레임 값이 아니라 지난 프레임에 모터로 보낸 값 (적색 신호·사람 정지까지 반영됨)
        if scanRun and SETTINGS['SCAN_ON'] and (mL or mR) and not personSeen and not animalSeen and (scenarioRun is None or scenarioRun.done) \
                and startCycle >= aimer.pausedUntil and not any(servoSweep.values()):
            if scanTime is None: print('[서보] 계속 돌리기 시작 ← 바퀴가 돎 (SCAN_ON)')
            scanStep(min(startCycle - scanTime, SCAN_MAX_DT) if scanTime is not None else 0.0)
            scanTime = startCycle
        elif scanTime is not None:
            scanTime = None
            scanPause()
            print('[서보] 계속 돌리기 멈춤 ← %s' % ('사람' if personSeen else '동물' if animalSeen else '시나리오' if scenarioRun is not None and not scenarioRun.done
                  else '키보드 서보 조작' if any(servoSweep.values()) or startCycle < aimer.pausedUntil else '바퀴 멈춤' if not (mL or mR) else 'SCAN_ON 끔 또는 [K]'))
        # 시나리오 시험: 바퀴는 세우고 순서대로 실행 (탐지가 꺼져 있어도 진행). 탐지가 켜져 있고 사람이 보이면 중지 ----
        # 동물이 AUTO_CONFIRM_SEC 동안 계속 보이면 자동 대응 시나리오 (사람이 보이면 안 함, 쉬는 시간 지켜서)
        animalSince = (animalSince or startCycle) if animalSeen and not personSeen else None
        if SETTINGS['AUTO_SCARE'] and animalSince is not None and startCycle - animalSince >= AUTO_CONFIRM_SEC \
                and (scenarioRun is None or scenarioRun.done) \
                and startCycle - lastAutoScare >= SETTINGS['AUTO_SCARE_COOLDOWN']:
            sid = SETTINGS['AUTO_SCENARIO'] if SETTINGS['AUTO_SCENARIO'] in scn.SCENARIOS else AUTO_SCENARIO
            scenarioRun = scn.Player(sid, startCycle)
            scenarioAuto = True
            lastAutoScare = startCycle
            print('[탐지] 동물 확인 → %s 자동 실행' % sid)
        if scenarioRun is None or scenarioRun.done:
            scenarioHorn = scenarioLamp = False          # 끝나거나 멈추면 부저, 전조등을 반드시 끔
        else:
            autoRun = False; preKey = ord(' '); mL = 0; mR = 0; mouseDrive = False
            if personSeen and scenarioAuto:              # 직접 시작한 시나리오는 사람이 보여도 계속
                runScenarioActions(scenarioRun.stop(startCycle, '사람이 보임 (SAFE-06)'), frame)
            else:
                runScenarioActions(scenarioRun.step(startCycle), frame)
            if VIEW_FLAG:                         # 카메라 창에 지금 단계 (한글은 OpenCV 가 못 그려 번호만)
                st = scenarioRun.status()
                cv.putText(viewWin, f"{st['id']} STEP {st['seq'] + 1}/{st['seqCount']}", (90, 45),
                           cv.FONT_HERSHEY_COMPLEX_SMALL, 1, MAGENTA)
        # 설정 GUI 실험 명령 -------------------------------------------------------------------
        c = None
        if startCycle - commandTime >= COMMAND_CHECK_SEC:   # 설정 GUI 명령 파일은 0.1초마다만 확인
            commandTime = startCycle
            c = commands.poll()
        if c:
            lastCommand = '%s → %s' % (c['cmd'], handleCommand(c, frame, personSeen, detectOk))
            print('[실험]', lastCommand)
        #------------------------------------------------------------------------------------
        if VIEW_FLAG:
            if MODEL_FILE: 
                cv.putText(viewWin, f'{imageDir}',(90,20),cv.FONT_HERSHEY_COMPLEX_SMALL,1,MAGENTA)
            cv.putText(viewWin, f'{timeCycle:4d} mS',(340,20),cv.FONT_HERSHEY_COMPLEX_SMALL,1,WHITE)
            cv.putText(viewWin, f'{lightMode} {CDS} {lightCar}',(510,475),cv.FONT_HERSHEY_PLAIN,1,GREEN)
            cv.putText(viewWin, 'Lane Detect Area', (WIN_XL+90,WIN_YU+18),cv.FONT_HERSHEY_PLAIN,1,YELLOW)
            cv.rectangle(viewWin,(WIN_XL+80,WIN_YU),(WIN_XR+80,WIN_YD),YELLOW,1)  # 차선 검색 영역 표시
            if SIGNAL_ON:                                   # 신호등 인식이 켜져 있을 때만 검색 영역 표시
                cv.putText(viewWin, 'Traffic Siginal Area', (TSWIN_XL+90,TSWIN_YU+18),cv.FONT_HERSHEY_PLAIN,1,CYAN)
                cv.rectangle(viewWin,(TSWIN_XL+80,TSWIN_YU),(TSWIN_XR+80,TSWIN_YD),CYAN,1)  # 신호등 검색 영역 표시

            if YUV:
                viewWin[407:407+66,300:300+200] = imageYUVG
            else:
                viewWin[407:407+66,300:300+200] = image
            if (lightMode == 'AUTO' and CDS == 'NIGHT') or lightCar == 'ON':  
                cv.rectangle(viewWin,(300-2,407-2),(300+200+2,407+66+2),WHITE,3)  # Lamp On
        # 자율 주행 모드 조향 각도 검출 ---------------------------------------------------------
        if MODEL_FILE and autoRun:    # 학습 파일이 존재하고 자율주행 모드일 때 실행
            procImg = imageYUVG.astype(np.float32) / 255   # 0-255 정수를 0.0-1.0 실수로 (모델 입력 float32)
            X = torch.from_numpy(procImg[None]).permute(0, 3, 1, 2)   # 복사 없이 (1, 3, 66, 200)
            with torch.inference_mode():
                angle = int(model(X)[0] * ANGLE_GAIN)
            if VIEW_FLAG: 
                cv.putText(viewWin, f'{angle:3d}', (260,380),cv.FONT_HERSHEY_COMPLEX_SMALL,6,WHITE)
            mL = RUN_SPEED + angle     # 왼쪽 모터 속도 값(PWM)
            mR = RUN_SPEED - angle     # 오른쪽 모터 속도 값(PWM) 
        # 마우스 주행: 커서가 가운데면 직진, 왼쪽·오른쪽으로 갈수록 그쪽으로 돎 (속도는 RUN_SPEED) -----------------
        if mouseDrive:
            s = int((mouseIn['x'] - 400) * MOUSE_TURN_GAIN)
            mL = max(-100, min(100, RUN_SPEED + s)); mR = max(-100, min(100, RUN_SPEED - s))
            cv.line(viewWin, (mouseIn['x'], 250), (mouseIn['x'], 470), GREEN, 2)
        # 왼쪽 모터와 오른쪽 모터의 속도 크가 값(PWM)을 바 그래프로 표시 -----------------------------
        PWM_COLOR = RED if autoRun else GREEN          # 자율 주행 빨강, 수동 조정 초록
        for x, m in ((30, mL), (750, mR)):             # 왼쪽, 오른쪽 모터 PWM 막대 (YM 기준 위가 +)
            ys, ye = sorted((YM - m, YM))
            cv.rectangle(viewWin,(x,ys),(x+20,ye),PWM_COLOR,-1)
        # 모터 PWM 값 표시 --------------------------------------------------------------------
        cv.putText(viewWin, f'{mL:3d}', (15,340),cv.FONT_HERSHEY_COMPLEX_SMALL,1,WHITE)
        cv.putText(viewWin, f'{mR:3d}', (735,340),cv.FONT_HERSHEY_COMPLEX_SMALL,1,WHITE)
        # 자율 주행 모드에서 Red 신호(0 보다 큰 수)이거나 사람·동물이 보이면 정지. 사라지면 autoRun 그대로라 다시 주행 --
        if signRedDelay > 0:
            if autoRun or preKey == 82 or mouseDrive:   # 자율주행 모드, 커서 Up 키, 마우스 주행
                mL = 0; mR = 0
        # [G] 모드 중 동물: 모터에만 0 을 보냄. mL, mR 은 그대로 두어 동물이 사라지면 방향키 주행도 이어 감 (자율주행·마우스는 매 프레임 다시 계산)
        animalHold = animalStop and guardOn and (mL or mR)
        if (personSeen or not cameraOk) and autoRun:   # 사람, 카메라 없음: 자율주행만 멈춤. 방향키 직접 주행은 그대로
            mL = 0; mR = 0
        # DC 모터 로그: 상태나 원인이 바뀔 때만 한 줄 (자율주행 중 조향으로 PWM 이 조금씩 바뀌는 건 안 찍음)
        if animalHold:
            state, why = '정지', '동물 ([G] 모드, 사라지면 이어 감)'
        elif mL == 0 and mR == 0:
            state = '정지'
            if not (autoRun or preKey == 82 or mouseDrive): why = '정지 상태 ([Space]·방향키·시작)'
            elif not cameraOk: why = '카메라 없음'
            elif personSeen and autoRun: why = '사람'
            elif signRedDelay > 0: why = '거리 정지 거리 안' if distZone == 'stop' else '적색 신호 / 재출발 대기'
            else: why = '시나리오 실행 중' if scenarioRun is not None and not scenarioRun.done else '알 수 없음'
        else:
            state = '자율주행' if autoRun else '마우스 주행' if mouseDrive else {82: '전진', 84: '후진', 81: '좌회전', 83: '우회전'}.get(preKey, '수동')
            why = '[G] 키' if autoRun else '마우스' if mouseDrive else '방향키'
        if (state, why) != motorLog:
            print('[DC] %s ← %s (왼쪽 %d, 오른쪽 %d%s)' % (state, why, mL, mR, '' if distance is None else ', 거리 %dmm' % distance))
            motorLog = (state, why)
        # 왼쪽 모터, 오른쪽 모터 동작 -----------------------------------------------------------
        if animalHold: motorRun(0, 0)             # [G] 모드 동물 정지
        else: motorRun(mL, mR)                    # PWM 값 지정 
        # 깜빡이 설정 -------------------------------------------------------------------------
        if preKey == 84: pass                     # Backward Key
        else:
            if abs(mL - mR) > 9:
                if (mL - mR) > 0: 
                    BLINK_LEFT = False; BLINK_RIGHT = True
                else: 
                    BLINK_LEFT = True; BLINK_RIGHT = False 
            else: 
                BLINK_LEFT = False; BLINK_RIGHT = False
        # 윈도우 디스프레이 --------------------------------------------------------------------
        showView()
        # 수동 조작 모드, 파라메터 설정 ---------------------------------------------------------
        keyBoard = cv.waitKey(1)                              # 1 mSec 시간 지연하고 키값 읽기 
        # print(hex(keyBoard), keyBoard)
        if keyBoard == 0x1B or keyBoard == 0x09 or keyBoard == ord('x') or keyBoard == ord('X'):
            break                                             # ESC, TAB, X 프로그램 종료
        elif keyBoard == 80 or keyBoard == ord('g') or keyBoard == ord('G'): # Home, G: 동물 정지 모드 켬 + 자율 주행 시작 / 한 번 더 누르면 끔
            if guardOn:
                guardOn = False
                if autoRun: autoRun = False; preKey = ord(' '); mL = 0; mR = 0   # 자율주행 중이면 자율주행도 멈춤. 방향키·마우스 주행은 그대로
            else:
                guardOn = True; autoRun = True; signRedDelay = 0; preKey = 80; mouseDrive = False
        elif keyBoard == ord('c') or keyBoard == ord('C'):    # 카메라, 신호등 영역 표시
            VIEW_FLAG = not VIEW_FLAG
        elif keyBoard == ord('h') or keyBoard == ord('H'):    # 경적
            horn = 5; hornWhy = '[H] 키'                                       # 5 프레임 동안 경적 울림
        elif keyBoard == ord('l') or keyBoard == ord('L'):    # 전조등 수동 켜기/끄기
            lightCar = 'OFF' if lightCar == 'ON' else 'ON'
            print('[전조등] %s' % ('켬' if lightCar == 'ON' else '끔'))
        elif keyBoard == ord('a') or keyBoard == ord('A'):    # 전조등 점등 모드
            if lightMode == 'MANU': 
                lightMode = 'AUTO'                            # 전조등 자동 점등 
            elif lightMode == 'AUTO': 
                lightMode = 'MANU'                            # 전조등 수동 점등
        elif keyBoard == ord('t'):                            # 거리 경적 시험 모드 (소문자만: 대문자 T 는 방향키 ↓ 와 같은 값)
            tofTest = not tofTest
            if not tofTest: horn = False
            print('[거리] 시험 모드 %s%s' % ('켬: 세워 둔 채로도 경적 거리 안이면 빵' if tofTest else '끔',
                                           '' if TOF_FLAG or not tofTest else ' (거리 센서가 꺼져 있음 → [D] 로 켜세요)'))
        elif keyBoard == ord('s'):                            # 신호등 인식 On/Off (소문자만)
            SIGNAL_ON = not SIGNAL_ON
            if not SIGNAL_ON: signRedDelay = 0                # 끄면 적색 신호 정지도 바로 풂
            print('[신호등] %s ([s] 키)' % ('켬 → 자율주행 중 적색 신호에서 정지' if SIGNAL_ON else '끔'))
        elif keyBoard == ord('d') or keyBoard == ord('D'):    # ToF Range Sensor
            TOF_FLAG = not TOF_FLAG
            if TOF_FLAG: 
                tofOn = True                                  # 켜기 전에 표시: 켜는 도중 종료돼도 cleanup() 이 끔
                tof.start_ranging(VL53L0X.VL53L0X_HIGH_SPEED_MODE) # 거리센서 동작 시작
                print('[거리] 센서 켬 ([D] 키)')
            else: 
                tof.stop_ranging()                            # 거리 센서 정지
                tofOn = False                                 # 끈 뒤에 지움: 끄다 실패하면 cleanup() 이 다시 끔
                print('[거리] 센서 끔 ([D] 키)'); distZone = 'far'; distance = None
                if tofTest: horn = False                      # 시험 모드에서 울리던 경적도 끔
        elif keyBoard == ord('y') or keyBoard == ord('Y'):    # NVIDIA YUV 디스프레이
            YUV = not YUV                                     # RGB <-> YUV 전환
        elif keyBoard == ord('f') or keyBoard == ord('F'):    # 전체 화면 <-> 작은 창
            setFullScreen(not FULL_SCREEN)
            print('[화면] %s' % ('전체 화면 ([F] 키)' if FULL_SCREEN else '작은 창 ([F] 키)'))
        elif keyBoard == ord('k') or keyBoard == ord('K'):    # 서보 계속 돌리기 On/Off
            scanRun = not scanRun
            print('[서보] 계속 돌리기 %s' % ('켬 (바퀴가 도는 동안 왕복)' if scanRun else '끔'))
        elif keyBoard in (ord('o'), ord('O')) or (keyBoard & 0xFF) in (ord('0'), 0xB0):   # [O], [0] 탐지 On/Off (숫자 키패드 포함)
            if detector is None:
                print('[탐지] 탐지 모델이 없어 켤 수 없습니다.')
            else:
                DETECT_ON = not DETECT_ON
                print('[탐지] %s' % ('켬' if DETECT_ON else '끔 → 동물 정지·사람 정지 안 함'))
        # 수동 차량 조정 ----------------------------------------------------------------------
        elif keyBoard in ARROW_PWM:                           # 방향키: 정지 상태면 움직이고, 움직이는 중이면 정지
            autoRun = False; mouseDrive = False
            if preKey == ord(' '): 
                (mL, mR), signRedDelay, preKey = ARROW_PWM[keyBoard], 0, keyBoard
                if keyBoard == 84:                            # 후진
                    GPIO.output(MUSIC,GPIO.HIGH)              # 후진 멜로디
                    BLINK_LEFT = True; BLINK_RIGHT = True     # 비상등
            else: 
                preKey = ord(' '); mL = 0; mR = 0; GPIO.output(MUSIC,GPIO.LOW)
        elif keyBoard == ord(' ') or keyBoard == 87:          # [Spacd] [End]
            autoRun = False; preKey = ord(' '); mL = 0; mR = 0; GPIO.output(MUSIC,GPIO.LOW); mouseDrive = False
            stimulus.stop(); horn = 0                         # 수동 정지는 자극, 경적도 끔 (SAFE-09 일부)
            if scenarioRun is not None:
                runScenarioActions(scenarioRun.stop(time.time(), '[Space]'), frame)
            
        click, mouseIn['click'] = mouseIn['click'], None     # 마우스 클릭 (콜백은 waitKey 안에서 불림)
        if click == 'L' and cameraOk:
            autoRun = False; preKey = ord(' '); signRedDelay = 0; GPIO.output(MUSIC,GPIO.LOW); mouseDrive = True
        elif click == 'R':
            mouseDrive = False; mL = 0; mR = 0
        # [G] 동물 정지 모드 켬/끔 로그 (방향키·마우스·Space 로 주행을 바꿔도 모드는 그대로)
        if guardOn != guardLog:
            print('[주행] [G] 동물 정지 모드 %s' % ('켬 + 자율주행 시작 → 자율주행·방향키·마우스 모두 동물이 보이면 정지 + 부저' if guardOn
                                             else '끔 → 동물을 봐도 멈추지 않음 (부저만)'))
            if guardOn and not MODEL_FILE: print('  주의: 주행 모델(.pt)이 없어 자율주행 조향을 하지 않습니다 (방향키·마우스로 주행)')
            guardLog = guardOn
        # 서보모터 조작 (servo1 = 1 왼쪽 / 2 오른쪽 / 3 정면, servo2 = Q 왼쪽 / W 오른쪽 / E 정면, 한 번 더 누르면 멈춤) -------------------------------------
        # 숫자 키패드(NumLock)는 0xB0~0xB9 로 입력되므로 숫자열 키와 함께 확인합니다.
        servoKey = keyBoard & 0xFF                # tankgirl.py 는 키 값을 거르지 않으므로 하위 8비트만 비교
        # 문자 키는 소문자만: OpenCV 는 방향키를 대문자와 같은 값(←81=Q ↑82=R ↓84=T End87=W)으로 돌려줍니다.
        for servo, name, (keyL, keyR) in ((servo1, SERVO1_NAME, SERVO1_KEYS), (servo2, SERVO2_NAME, SERVO2_KEYS)):
            servoSweepStep(servo, name)
            if servoKey in keyL: servoKeepTurning(servo, name, 1)    # 왼쪽으로 계속
            if servoKey in keyR: servoKeepTurning(servo, name, -1)   # 오른쪽으로 계속
        if servoKey in (ord('3'), 0x80 + ord('3')):          # 서보 1 정면(설정 SERVO_CENTER, 기본 100도)으로
            servoSweep[SERVO1_NAME] = 0
            servoMoveTo(servo1, SERVO1_NAME, SETTINGS['SERVO_CENTER'], '정면 %d도' % SETTINGS['SERVO_CENTER'])
        if servoKey == ord('e'):                              # 서보 2 정면(설정 PAN_CENTER, 기본 180도)으로
            servoSweep[SERVO2_NAME] = 0
            servoMoveTo(servo2, SERVO2_NAME, SETTINGS['PAN_CENTER'], '정면 %d도' % SETTINGS['PAN_CENTER'])
        if servoKey in SERVO_MANUAL_KEYS:                     # 수동 조작이 자동 조준보다 먼저 (AIM-06)
            aimer.pause(SETTINGS['MANUAL_OVERRIDE_SEC'])
        # 설정 GUI, 조회 서버에 보여 줄 상태 ------------------------------------------------------
        # 시나리오가 도는 동안은 GUI 에 지금 단계가 바로 보이도록 자주 씀
        if startCycle - statusTime >= (0.2 if scenarioRun is not None and not scenarioRun.done else STATUS_PERIOD):
            statusTime = startCycle
            STATUS.update(state='자율주행' if autoRun else ('수동 주행' if (mL or mR) else '정지'),
                          detect_on=DETECT_ON, person=personSeen, animal=animalSeen,
                          detect_error=str(detector.error) if detector is not None and detector.error else None,
                          tilt=servoAngle[SERVO1_NAME], pan=servoAngle[SERVO2_NAME], aim_auto=SETTINGS['AIM_AUTO'],
                          stimulus=stimulus.kind, last_command=lastCommand, detect_ok=detectOk,
                          allow_without_detect=SETTINGS['ALLOW_WITHOUT_DETECT'],
                          server_port=SETTINGS['EVENT_SERVER_PORT'] if eventServer else None,
                          scenario=scenarioRun.status(startCycle) if scenarioRun is not None else None)
            try:
                control.writeStatus(STATUS)
            except OSError as e:
                print('[상태 오류] runtime/status.json 을 쓰지 못했습니다: %s' % e)
        endCycle = time.time()                                # 프레임 종료 시각
        timeCycle = int((endCycle - startCycle)*1000)         # 프레임 소요 시간
    #----------------------------------------------------------------------------------------
    # 모터·서보·GPIO·카메라 정리는 __main__ 의 cleanup() 에서 합니다.
#============================================================================================
if __name__ == '__main__':

    print('\n')
    print('Python Version:     ', sys.version)
    print('OpenCV Version:     ', cv.__version__)
    print('Pytorch Version:    ', torch.__version__)
    print('\n')

    if len(sys.argv) >= 2:
        imageDir = sys.argv[1]        # Track Image 저장 디렉토리
    
    print('imageDir', imageDir)

    ################################################################
    # 사용자 이름
    username = os.getlogin()
    # Downloads 안에 있는 모델 *.pt 파일 리스트 생성
    file_listD = glob.glob(f'/home/{username}/{downLoads}/_{imageDir}_*.pt')
    # 프로젝트 디렉토리(data/drive/<프로젝트>/)에 있는 모델 *.pt 파일 리스트 생성
    file_listC = glob.glob(os.path.join(paths.projectDir(imageDir), f'_{imageDir}_*.pt'))
    # Downloads 디렉토리의 파일과 프로젝트 디렉토리 내의 화일을 병합
    file_list = file_listD + file_listC
    # 파일의 수정 시간을 가져와서 (파일 경로, 수정 시간) 형태로 저장
    file_times = [(file, os.path.getmtime(file)) for file in file_list]
    # 수정 시간을 기준으로 파일을 정렬 - 최근 만들어진 파일이 마지막에 오도록 정열한다.
    sorted_files = sorted(file_times, key=lambda x: x[1], reverse=False)
    # 파일을 LCD 에 디스프레이 한다. ------------------------------------------------------------
    def listingFile(sorted_files, startN, count, cline):
        viewWin[:,:] = BLACK
        i = 0
        while count:
            color = GRAY
            if i == cline:
                color = YELLOW
            cv.putText(viewWin, f'{startN+1:2d}: {sorted_files[startN][0]}',(10,20+20*i),cv.FONT_HERSHEY_COMPLEX_SMALL,1,color)
            startN += 1
            count -= 1
            i += 1
        showView()
    #----------------------------------------------------------------------------------------
    c = len(sorted_files)               # 전체 파일(프로젝트 디렉토리 + Downloads 디렉토리) 개수
    if c:
        maxRows = 15                    # 화면에 리스팅되는 최대 파일 개수 설정
        startN = 0
        cline = 0
        if c >= maxRows:
            startN = c - maxRows 
            count = maxRows
            cline = maxRows - 1
        else:
            startN = 0 
            count = c
            cline = c - 1

        while True:
            if c==1:                # 프로젝트 디렉토리 또는 Downloads 디렉토리에 1 개의 모델파일이 
                break               # 존재하면 즉시 실행한다.

            listingFile(sorted_files, startN, count, cline)
            keyBoard = cv.waitKey(0) & 0xFF                       # 1 mSec 시간 지연하고 키값 읽기 
            if keyBoard == 13:                                    # Enter Key
                break
            elif keyBoard == 82:                                  # Arrow Up(82)
                if c > startN+cline:
                    if cline > 0:
                        cline -= 1
                    else:
                        if startN > 0:
                            startN -= 1
            elif keyBoard == 84:                                  # Arrow Down(84)
                if c <= maxRows:                                  #
                    if (cline+1) < c:
                        cline += 1
                else:
                    if (cline+1) < maxRows:
                        cline += 1
                    elif startN+maxRows < c:
                        startN += 1

        modelFile = sorted_files[startN+cline][0]    # 선택한 모델파일
        model = NvidiaModel()
        model.load_state_dict(torch.load(modelFile, map_location=torch.device('cpu')))
        model.eval()                                 # 추론 모드는 한 번만 켜면 됩니다

        MODEL_FILE = True
        print('\n학습 모델 파일 ', modelFile, ' 을 읽었습니다.\n')
    else:
        print('\n학습 모델 파일 _%s_*.pt 이 없습니다 → 수동 조작만 합니다.\n' % imageDir)
        modelFile = 'Manual Mode'
    # YOLO 탐지 모델: tankgirl.py 옆 models/detection/ 폴더 (저장소에 포함) ----------------
    detector = None
    yoloDir = paths.MODEL_DETECT_DIR
    if not useYolo:
        print('[탐지] 시작할 때 n 을 골라 YOLO 를 불러오지 않습니다 → 탐지 없이 주행만 합니다.')
    elif yd.hasModels(yoloDir):
        try:
            detector = yd.Detector(yoloDir)     # 모델은 탐지 스레드가 불러옴 → 주행 화면을 먼저 띄움
            print('[탐지] YOLO 모델을 탐지 스레드에서 불러오는 중 (화면이 먼저 뜨고, 준비되면 탐지 시작)')
        except (ImportError, OSError, ValueError, RuntimeError) as e:
            print('[탐지 오류] YOLO 모델을 읽지 못했습니다 → 탐지 없이 주행만 합니다.')
            print('  원인: %s: %s' % (type(e).__name__, e))
            print('  확인: pip install ultralytics ncnn, 모델 폴더에 model.ncnn.param·bin 이 있는지')
    else:
        print('[탐지] %s 안에 %s, %s 폴더가 없어 탐지 없이 주행만 합니다.' % (yoloDir, yd.PERSON_DIR, yd.ANIMAL_DIR))
    # 실험 설정값 적용, 원격 조회 서버 ------------------------------------------------------------
    applySettings(SETTINGS)
    print('[설정] %s 를 읽었습니다 (settings_gui.py 로 바꾸면 바로 반영)' % cfg.SETTINGS_FILE)
    if SETTINGS['EVENT_SERVER_ON']:
        try:
            eventServer = event_server.start(eventLog, SETTINGS['EVENT_SERVER_PORT'], publicStatus)
        except OSError as e:
            print('[조회 서버 오류] 포트 %d 를 열지 못했습니다 → 서버 없이 주행: %s' % (SETTINGS['EVENT_SERVER_PORT'], e))
    # 트랙 윈도우 파일
    t = os.path.join(paths.projectDir(imageDir), '_'+imageDir+'_track.pickle')   # gtank.py 가 저장한 차선 영역
    if os.path.exists(t):
        try:
            d = loadPlain(t, 4)                                          # sudo 로 돌아서 기본 값만 읽음
            WIN_XL = d[0]; WIN_XR = d[1]; WIN_YU = d[2]; WIN_YD = d[3]  # 800 x 480 스크린 모드
            # d[4](자동 점등), d[5](수동 점등)는 쓰지 않음: 전조등은 꺼진 채 시작하고 동물이 보이거나 [L] 키로만 켬
            print('WIN_XL:',WIN_XL,'WIN_XR:',WIN_XR, 'WIN_YU:',WIN_YU,'WIN_YD:', WIN_YD)
            print('트랙 윈도우 파일', t, ' 을 읽었습니다.')
        except (OSError, ValueError, pickle.UnpicklingError, EOFError) as e:
            print('[설정 오류] 트랙 윈도우 파일 %s 을 읽지 못해 기본 영역을 씁니다: %s' % (t, e))
    else:
        print('트랙 윈도우 파일', t, ' 이 없습니다.')

    # 신호등 파라메터 읽기
    fn = os.path.join(paths.projectDir(imageDir), '_'+imageDir+'_TS.pickle')
    d = None
    if os.path.exists(fn):
        try:
            d = loadPlain(fn, 16)                                        # sudo 로 돌아서 기본 값만 읽음
        except (OSError, ValueError, pickle.UnpicklingError, EOFError) as e:
            print('[설정 오류] 신호등 데이터 파일 %s 을 읽지 못해 기본값을 씁니다: %s' % (fn, e))
    if d is not None:
        TSWIN_XL = d[0];             # 카메라 영역 X 축 Left  0~640 
        TSWIN_YU = d[1];             # 카메라 영역 Y 축 Up    0~480 
        TSWIN_XR = d[2];             # 카메라 영역 X 축 Right 0~640 
        TSWIN_YD = d[3];             # 카메라 영역 Y 축 Down  0~480
        minRadius = d[4];            # 신호등 최소 반지름      >8
        maxRadius = d[5];            # 신호등 최대 반지름      <40
        lineLeadAngGREEN = d[6];     # HSV 색상 좌표계에서 시작(Lead) 라인 각도(/180)
        lineTailAngGREEN = d[7];     # HSV 색상 좌표계에서 종료(Tail) 라인 각도(/180)
        lineLeadAngRED = d[8];       # HSV 색상 좌표계에서 시작(Lead) 라인 각도(/180)
        lineTailAngRED = d[9];       # HSV 색상 좌표계에서 종료(Tail) 라인 각도(/180)
        saturationHalfGREEN = d[10]; # Green Saturation
        saturationHalfRED = d[11];   # Red Saturation
        HSV_valueGREEN = d[12];      # Green Value
        HSV_valueRED = d[13];        # Red Value
        THRESH_GREEN = d[14];        # Green Threshold
        THRESH_RED = d[15];          # Red Threshold

        HSV_hueLeadGREEN = int(lineLeadAngGREEN/2)  # HSV 색상 좌표계에서 시작(Lead) 라인 각도(/180)
        HSV_hueTailGREEN = int(lineTailAngGREEN/2)  # HSV 색상 좌표계에서 종료(Tail) 라인 각도(/180)
        HSV_hueLeadRED = int(lineLeadAngRED/2)      # HSV 색상 좌표계에서 시작(Lead) 라인 각도(/180)
        HSV_hueTailRED = int(lineTailAngRED/2)      # HSV 색상 좌표계에서 종료(Tail) 라인 각도(/180)
        HSV_saturationGREEN = saturationHalfGREEN*2 # HSV 색상 좌표계에서 Saturation(/256)
        HSV_saturationRED = saturationHalfRED*2     # HSV 색상 좌표계에서 Saturation(/256)

        print('\n신호등 데이터 파일을 읽었습니다.:', fn, '\n')
    else:
        print('\n신호등 데이터 파일이 없습니다.')
    try:
        main()                                         # 자율 주행 프로그램 실행
    except KeyboardInterrupt:
        print('\n[종료] Ctrl+C 로 프로그램을 중단했습니다.')
    except Exception as e:
        reportError(e)                                 # 오류 요약 + 상세 로그 출력
        cleanup()
        sys.exit(1)
    cleanup()                                          # 모터·서보·GPIO·카메라 정리
