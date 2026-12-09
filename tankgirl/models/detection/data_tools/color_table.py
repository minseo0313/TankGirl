"""클래스 x split 별로 컬러/흑백 사진 수를 센다 (사진에 들어 있는 클래스마다 1장으로 셈).
usage: python -I color_table.py <dataset_root>
"""
import os, sys
from collections import Counter
from PIL import Image

root = sys.argv[1]
NAMES = {"0": "person", "1": "water_deer", "2": "wild_boar", "3": "pheasant", "4": "teddy_bear"}

def is_color(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((128, 128))
    px = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    return sum(max(p) - min(p) for p in px) / len(px) > 12

c = Counter()
for s in ("train", "val", "test"):
    for f in os.listdir(os.path.join(root, "images", s)):
        lp = os.path.join(root, "labels", s, os.path.splitext(f)[0] + ".txt")
        classes = {l.split()[0] for l in open(lp) if l.strip()}
        col = "color" if is_color(os.path.join(root, "images", s, f)) else "gray"
        for k in classes:
            c[(NAMES[k], s, col)] += 1
for k in sorted(c):
    print(*k, c[k])
