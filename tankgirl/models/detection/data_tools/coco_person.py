"""COCO val2017에서 person 이미지만 골라 YOLO 형식(class 0)으로 저장한다.
usage: python -I coco_person.py <instances_val2017.json> <dataset_root>
"""
import json, os, random, sys, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ann_path, root = sys.argv[1], sys.argv[2]
SPLITS = {"train": 300, "val": 80, "test": 40}
MIN_AREA_RATIO = 0.01  # 이미지 면적의 1% 미만 박스만 있는 사진은 제외

data = json.load(open(ann_path, encoding="utf-8"))
imgs = {i["id"]: i for i in data["images"]}
boxes = defaultdict(list)
has_crowd = set()
for a in data["annotations"]:
    if a["category_id"] != 1:
        continue
    if a["iscrowd"]:
        has_crowd.add(a["image_id"])
    else:
        boxes[a["image_id"]].append(a["bbox"])

cands = []
for iid, bs in boxes.items():
    im = imgs[iid]
    area = im["width"] * im["height"]
    if iid in has_crowd:  # 라벨 안 된 사람이 섞이므로 제외
        continue
    if max(b[2] * b[3] for b in bs) / area < MIN_AREA_RATIO:
        continue
    cands.append(iid)
cands.sort()
random.Random(42).shuffle(cands)
print(f"candidates: {len(cands)}")

jobs, idx = [], 0
for split, n in SPLITS.items():
    os.makedirs(os.path.join(root, "images", split), exist_ok=True)
    os.makedirs(os.path.join(root, "labels", split), exist_ok=True)
    for iid in cands[idx:idx + n]:
        jobs.append((split, iid))
    idx += n

def work(job):
    split, iid = job
    im = imgs[iid]
    stem = "coco_" + os.path.splitext(im["file_name"])[0]
    dst = os.path.join(root, "images", split, stem + ".jpg")
    if not os.path.exists(dst):
        urllib.request.urlretrieve(im["coco_url"], dst + ".part")
        os.replace(dst + ".part", dst)
    W, H = im["width"], im["height"]
    with open(os.path.join(root, "labels", split, stem + ".txt"), "w") as f:
        for x, y, w, h in boxes[iid]:
            f.write(f"0 {(x + w / 2) / W:.6f} {(y + h / 2) / H:.6f} {w / W:.6f} {h / H:.6f}\n")
    return split

with ThreadPoolExecutor(8) as ex:
    done = list(ex.map(work, jobs))
for s in SPLITS:
    print(s, done.count(s))
