"""Roboflow waterdeer 내보내기에서 라벨이 있는 컬러(낮) 사진만 골라 추가한다 (class 1 = water_deer).
usage: python -I waterdeer_color_add.py <export 폴더> <dataset_root> [grid.jpg]

- 라벨이 빈 사진(990장)은 고라니가 있어도 박스가 없을 수 있어 쓰지 않는다
- 같은 영상, 같은 분에 찍힌 연속 프레임은 한 장면으로 묶어 split을 나눈다 (train과 val/test에 같은 장면이 섞이지 않게)
"""
import os, random, re, shutil, sys
from collections import defaultdict
from PIL import Image, ImageDraw

src, root = sys.argv[1], sys.argv[2]
grid_out = sys.argv[3] if len(sys.argv) > 3 else None
CLASS_ID = 1
RATIO = {"test": 0.10, "val": 0.19}
img_dir, lab_dir = os.path.join(src, "train", "images"), os.path.join(src, "train", "labels")

def is_color(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((128, 128))
    px = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    return sum(max(p) - min(p) for p in px) / len(px) > 12

def scene(stem):
    m = re.search(r"(\d{6,8})[-_](\d{4})", stem)
    if m:
        return m.group(1) + "-" + m.group(2)
    return re.sub(r"--\d+$", "", stem)

items = []
for name in sorted(os.listdir(img_dir)):
    stem = name.split(".rf.")[0]
    lp = os.path.join(lab_dir, os.path.splitext(name)[0] + ".txt")
    lines = [l.split() for l in open(lp, encoding="utf-8").read().splitlines() if l.strip()]
    boxes = [v[1:] for v in lines if len(v) == 5]
    if boxes and is_color(os.path.join(img_dir, name)):
        items.append((scene(stem), stem, name, boxes))

scenes = sorted({s for s, *_ in items})
random.Random(42).shuffle(scenes)
n_img = len(items)
per_scene = defaultdict(int)
for s, *_ in items:
    per_scene[s] += 1
split_of, filled = {}, {"test": 0, "val": 0}
for sc in scenes:
    target = next((k for k in ("test", "val") if filled[k] < round(n_img * RATIO[k])), "train")
    split_of[sc] = target
    if target != "train":
        filled[target] += per_scene[sc]

counts, tiles = defaultdict(int), []
for sc, stem, name, boxes in items:
    s = split_of[sc]
    out = "wdeer_" + re.sub(r"[^0-9A-Za-z_]+", "-", stem).strip("-_")
    shutil.copyfile(os.path.join(img_dir, name), os.path.join(root, "images", s, out + ".jpg"))
    with open(os.path.join(root, "labels", s, out + ".txt"), "w") as f:
        for b in boxes:
            f.write(f"{CLASS_ID} " + " ".join(b) + "\n")
    counts[s] += 1
    if grid_out and len(tiles) < 12 and counts[s] % 3 == 1:
        im = Image.open(os.path.join(img_dir, name)).convert("RGB").resize((240, 240))
        d = ImageDraw.Draw(im)
        for cx, cy, w, h in (map(float, b) for b in boxes):
            d.rectangle([(cx - w / 2) * 240, (cy - h / 2) * 240, (cx + w / 2) * 240, (cy + h / 2) * 240], outline="red", width=3)
        tiles.append(im)
print("color labeled:", n_img, "scenes:", len(scenes))
for s in ("train", "val", "test"):
    print(s, counts[s])
if grid_out and tiles:
    g = Image.new("RGB", (240 * 4, 240 * ((len(tiles) + 3) // 4)))
    for i, t in enumerate(tiles):
        g.paste(t, ((i % 4) * 240, (i // 4) * 240))
    g.save(grid_out)
