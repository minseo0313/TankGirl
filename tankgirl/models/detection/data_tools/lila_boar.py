"""LILA Island Conservation Camera Traps에서 pig(야생 돼지) 사진을 골라 YOLO 형식(class 2 = wild_boar)으로 저장한다.
usage: python -I lila_boar.py <island_conservation_camera_traps_1.02.json> <dataset_root>

- 연속 촬영(버스트)으로 거의 같은 사진이 많아서 카메라별로 30초 안의 사진은 1장만 쓴다
- 같은 카메라 사진이 train과 val/test에 섞이지 않도록 카메라(location) 단위로 split을 나눈다
"""
import json, os, random, sys, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

ann_path, root = sys.argv[1], sys.argv[2]
SPLITS = {"train": 300, "val": 80, "test": 40}
CLASS_ID = 2
GAP_SEC = 30
MAX_AREA_RATIO = 0.6
MIN_AREA_RATIO = 0.003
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

# 다른 동물이나 사람이 같이 찍힌 사진은 라벨이 빠지므로 제외, 카메라별 버스트 제거
by_loc = defaultdict(list)
for iid in boxes:
    if iid in other:
        continue
    im = imgs[iid]
    ratios = [b[2] * b[3] / (im["width"] * im["height"]) for b in boxes[iid]]
    # 렌즈에 붙어 화면을 가린 사진(박스 60% 초과)과 너무 멀어 점처럼 보이는 사진 제외
    if max(ratios) > MAX_AREA_RATIO or max(ratios) < MIN_AREA_RATIO:
        continue
    by_loc[im["location"]].append((im.get("datetime") or "", iid))
picked = defaultdict(list)
for loc, items in by_loc.items():
    last = None
    for dt, iid in sorted(items):
        try:
            t = datetime.strptime(dt, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            t = None
        if t is None or last is None or (t - last).total_seconds() >= GAP_SEC:
            picked[loc].append(iid)
            last = t
print("cameras:", len(picked), "images after burst filter:", sum(map(len, picked.values())))

# 카메라를 섞어 val/test 몫을 먼저 채우고 나머지 카메라는 train
rng = random.Random(42)
locs = sorted(picked)
rng.shuffle(locs)
pools = {s: [] for s in SPLITS}
order = ["test", "val"]
for loc in locs:
    target = next((s for s in order if len(pools[s]) < SPLITS[s]), "train")
    pools[target].extend(picked[loc])

jobs = []
for s, n in SPLITS.items():
    os.makedirs(os.path.join(root, "images", s), exist_ok=True)
    os.makedirs(os.path.join(root, "labels", s), exist_ok=True)
    pool = sorted(pools[s])
    rng.shuffle(pool)
    jobs += [(s, iid) for iid in pool[:n]]
    print(s, "pool", len(pool), "->", min(n, len(pool)))

def work(job):
    s, iid = job
    im = imgs[iid]
    stem = "lila_" + os.path.splitext(os.path.basename(im["file_name"]))[0]
    dst = os.path.join(root, "images", s, stem + ".jpg")
    if not os.path.exists(dst):
        urllib.request.urlretrieve(BASE + im["file_name"], dst + ".part")
        os.replace(dst + ".part", dst)
    W, H = im["width"], im["height"]
    with open(os.path.join(root, "labels", s, stem + ".txt"), "w") as f:
        for x, y, w, h in boxes[iid]:
            x, y = max(0.0, x), max(0.0, y)
            w, h = min(w, W - x), min(h, H - y)
            f.write(f"{CLASS_ID} {(x + w / 2) / W:.6f} {(y + h / 2) / H:.6f} {w / W:.6f} {h / H:.6f}\n")
    return s

with ThreadPoolExecutor(8) as ex:
    done = list(ex.map(work, jobs))
for s in SPLITS:
    print(s, done.count(s))
