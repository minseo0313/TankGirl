"""라벨이 빈 waterdeer 컬러 사진에 YOLO-World("deer")로 박스를 달아 후보를 만든다. 데이터셋에는 아직 넣지 않는다.
usage: python -I waterdeer_autolabel.py <export 폴더> <weights.pt> <out 폴더>

out/labels/<원래이름>.txt 에 YOLO 박스(class 1), out/review_N.jpg 에 확인용 격자 그림
"""
import os, sys
from PIL import Image, ImageDraw
from ultralytics import YOLOWorld

src, weights, out = sys.argv[1:4]
CONF = 0.25
img_dir, lab_dir = os.path.join(src, "train", "images"), os.path.join(src, "train", "labels")
os.makedirs(os.path.join(out, "labels"), exist_ok=True)

def is_color(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((128, 128))
    px = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    return sum(max(p) - min(p) for p in px) / len(px) > 12

targets = []
for name in sorted(os.listdir(img_dir)):
    lp = os.path.join(lab_dir, os.path.splitext(name)[0] + ".txt")
    if open(lp, encoding="utf-8").read().strip():
        continue
    p = os.path.join(img_dir, name)
    if is_color(p):
        targets.append(p)
print("unlabeled color images:", len(targets))

model = YOLOWorld(weights)
model.set_classes(["deer"])
found, tiles = 0, []
for p in targets:
    r = model.predict(p, conf=CONF, imgsz=640, verbose=False)[0]
    bx = [b for b in r.boxes.xywhn.tolist()]
    if not bx:
        continue
    found += 1
    stem = os.path.splitext(os.path.basename(p))[0]
    with open(os.path.join(out, "labels", stem + ".txt"), "w") as f:
        for cx, cy, w, h in bx:
            f.write(f"1 {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}\n")
    im = Image.open(p).convert("RGB").resize((200, 200))
    d = ImageDraw.Draw(im)
    for (cx, cy, w, h), c in zip(bx, r.boxes.conf.tolist()):
        d.rectangle([(cx - w / 2) * 200, (cy - h / 2) * 200, (cx + w / 2) * 200, (cy + h / 2) * 200], outline="red", width=3)
        d.text(((cx - w / 2) * 200 + 3, (cy - h / 2) * 200 + 2), f"{c:.2f}", fill="yellow")
    d.text((3, 188), str(found), fill="cyan")
    tiles.append(im)
print("with detections:", found)
for gi in range(0, len(tiles), 30):
    chunk = tiles[gi:gi + 30]
    g = Image.new("RGB", (200 * 6, 200 * ((len(chunk) + 5) // 6)))
    for i, t in enumerate(chunk):
        g.paste(t, ((i % 6) * 200, (i // 6) * 200))
    g.save(os.path.join(out, f"review_{gi // 30 + 1}.jpg"))
