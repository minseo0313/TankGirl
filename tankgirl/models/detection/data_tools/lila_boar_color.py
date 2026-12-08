"""LILA Island Conservation의 pig 사진 중 아직 안 쓴 컬러(낮) 사진만 골라 추가한다 (class 2 = wild_boar).
usage: python -I lila_boar_color.py <island_conservation_camera_traps_1.02.json> <dataset_root>

- 이미 들어간 lila_ 사진의 카메라가 속한 split을 그대로 따른다 (카메라가 split 사이에 섞이지 않게)
- 받은 뒤 채도로 흑백(야간 적외선)이면 지우고 다음 후보로 넘어간다
"""
import io, json, os, random, sys, urllib.request
from collections import defaultdict
from datetime import datetime
from PIL import Image

ann_path, root = sys.argv[1], sys.argv[2]
TARGET = {"train": 71, "val": 19, "test": 10}
CLASS_ID, GAP_SEC = 2, 10
MAX_AREA_RATIO, MIN_AREA_RATIO = 0.6, 0.003
BASE = "https://storage.googleapis.com/public-datasets-lila/islandconservationcameratraps/public/"

d = json.load(open(ann_path, encoding="utf-8"))
pig = next(c["id"] for c in d["categories"] if c["name"] == "pig")
imgs = {i["id"]: i for i in d["images"]}
boxes, other = defaultdict(list), set()
for a in d["annotations"]:
    if a["category_id"] == pig and "bbox" in a:
        boxes[a["image_id"]].append(a["bbox"])
    elif a["category_id"] != pig:
        other.add(a["image_id"])

stem_of = lambda im: "lila_" + os.path.splitext(os.path.basename(im["file_name"]))[0]
by_stem = {stem_of(imgs[i]): i for i in boxes}

# 이미 있는 사진과 그 카메라의 split
used, loc_split = set(), {}
for s in ("train", "val", "test"):
    for f in os.listdir(os.path.join(root, "images", s)):
        if f.startswith("lila_"):
            iid = by_stem[f[:-4]]
            used.add(iid)
            loc_split[imgs[iid]["location"]] = s

def ts(iid):
    try:
        return datetime.strptime(imgs[iid].get("datetime") or "", "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None

cands = defaultdict(list)
for iid in boxes:
    im = imgs[iid]
    if iid in used or iid in other:
        continue
    r = [b[2] * b[3] / (im["width"] * im["height"]) for b in boxes[iid]]
    if not (MIN_AREA_RATIO <= max(r) <= MAX_AREA_RATIO):
        continue
    cands[loc_split.get(im["location"], "train")].append(iid)

def is_color(data):
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((128, 128))
    px = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
    px = list(px)
    return sum(max(p) - min(p) for p in px) / len(px) > 12

rng = random.Random(7)
taken_times = defaultdict(list)
for iid in used:
    taken_times[imgs[iid]["location"]].append(ts(iid))

for s, n in TARGET.items():
    pool = sorted(cands[s])
    rng.shuffle(pool)
    got = checked = 0
    for iid in pool:
        if got >= n:
            break
        im = imgs[iid]
        t = ts(iid)
        if t and any(u and abs((t - u).total_seconds()) < GAP_SEC for u in taken_times[im["location"]]):
            continue
        checked += 1
        data = urllib.request.urlopen(BASE + im["file_name"], timeout=60).read()
        if not is_color(data):
            continue
        stem = stem_of(im)
        with open(os.path.join(root, "images", s, stem + ".jpg"), "wb") as f:
            f.write(data)
        W, H = im["width"], im["height"]
        with open(os.path.join(root, "labels", s, stem + ".txt"), "w") as f:
            for x, y, w, h in boxes[iid]:
                x, y = max(0.0, x), max(0.0, y)
                w, h = min(w, W - x), min(h, H - y)
                f.write(f"{CLASS_ID} {(x + w / 2) / W:.6f} {(y + h / 2) / H:.6f} {w / W:.6f} {h / H:.6f}\n")
        taken_times[im["location"]].append(t)
        got += 1
    print(f"{s}: added {got} color (checked {checked}, pool {len(pool)})")
