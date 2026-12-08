"""Roboflow Pheasant(YOLO 내보내기)를 TankGirl 데이터셋 형식(class 3 = pheasant)으로 다시 나눈다.
usage: python -I pheasant_split.py <Pheasant.v2i.yolo26 폴더> <dataset_root>

- 라벨 대부분이 폴리곤(세그멘테이션)이라 감싸는 박스(xywh)로 바꾼다
- Roboflow가 원본 1장을 회전, 노이즈로 3장씩 늘려 두었고 원본 이름이 train과 valid/test에 겹친다.
  원본 이름 단위로 묶어 1장만 쓰고(valid/test의 무증강본 우선), 묶음 단위로 split을 새로 나눠 겹침을 막는다
"""
import os, random, shutil, sys
from collections import defaultdict

src, root = sys.argv[1], sys.argv[2]
CLASS_ID = 3
RATIO = {"train": 0.71, "val": 0.19, "test": 0.10}  # 기존 300/80/40과 같은 비율
PREFER = {"valid": 0, "test": 0, "train": 1}

groups = defaultdict(list)
for folder in ("train", "valid", "test"):
    for name in sorted(os.listdir(os.path.join(src, folder, "images"))):
        key = name.split(".rf.")[0]
        groups[key].append((PREFER[folder], folder, name))

def to_boxes(label_path):
    out = []
    for line in open(label_path, encoding="utf-8"):
        v = line.split()
        if len(v) < 5:
            continue
        nums = list(map(float, v[1:]))
        if len(nums) == 4:
            out.append(nums)
            continue
        xs, ys = nums[0::2], nums[1::2]
        x1, x2 = max(0.0, min(xs)), min(1.0, max(xs))
        y1, y2 = max(0.0, min(ys)), min(1.0, max(ys))
        if x2 > x1 and y2 > y1:
            out.append([(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1])
    return out

picked = []
for key, items in groups.items():
    rng_items = sorted(items)
    best = [it for it in rng_items if it[0] == rng_items[0][0]]
    _, folder, name = random.Random(key).choice(best)
    lp = os.path.join(src, folder, "labels", os.path.splitext(name)[0] + ".txt")
    b = to_boxes(lp) if os.path.exists(lp) else []
    if b:
        picked.append((key, folder, name, b))
picked.sort()
random.Random(42).shuffle(picked)

n = len(picked)
n_test, n_val = round(n * RATIO["test"]), round(n * RATIO["val"])
split_of = {}
for i, p in enumerate(picked):
    split_of[p[0]] = "test" if i < n_test else "val" if i < n_test + n_val else "train"

counts = defaultdict(int)
for key, folder, name, b in picked:
    s = split_of[key]
    os.makedirs(os.path.join(root, "images", s), exist_ok=True)
    os.makedirs(os.path.join(root, "labels", s), exist_ok=True)
    stem = "pheasant_" + key
    shutil.copyfile(os.path.join(src, folder, "images", name), os.path.join(root, "images", s, stem + ".jpg"))
    with open(os.path.join(root, "labels", s, stem + ".txt"), "w") as f:
        for cx, cy, w, h in b:
            f.write(f"{CLASS_ID} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}\n")
    counts[s] += 1
print("groups:", len(groups), "usable:", n)
for s in ("train", "val", "test"):
    print(s, counts[s])
