# 네오픽셀 전조등. ar.py, gi.py, check_camera.py 가 nx.lamp(r, g, b) 로만 씁니다.
# rpi_ws281x 는 PWM·DMA 를 직접 쓰므로 sudo 로 실행해야 합니다 (pip install rpi_ws281x).
from rpi_ws281x import PixelStrip, Color

LED_PIN = 18          # GPIO.18 (BCM) = 물리 12번 핀, PWM0
LED_COUNT = 8        # 네오픽셀 LED 개수
LED_FREQ_HZ = 800000  # WS2812 신호 주파수
LED_DMA = 10          # DMA 채널
LED_BRIGHTNESS = 255  # 전체 밝기 (0~255)

strip = PixelStrip(LED_COUNT, LED_PIN, LED_FREQ_HZ, LED_DMA, False, LED_BRIGHTNESS)
strip.begin()

_lastColor = None     # 마지막으로 보낸 색. 메인 루프가 매 프레임 부르므로 바뀔 때만 strip.show()

def lamp(r, g, b):
    '''모든 네오픽셀을 (r, g, b) 색으로 켭니다. (0, 0, 0) 이면 끕니다.'''
    global _lastColor
    if _lastColor == (r, g, b):
        return
    _lastColor = (r, g, b)
    for i in range(LED_COUNT):
        strip.setPixelColor(i, Color(r, g, b))
    strip.show()
