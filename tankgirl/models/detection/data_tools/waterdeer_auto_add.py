"""자동 라벨(YOLO-World)로 확인을 마친 고라니 컬러 사진을 데이터셋에 넣는다 (class 1).
usage: python -I waterdeer_auto_add.py <export 폴더> <auto 폴더> <dataset_root> [제외할 번호,...]

번호는 auto/labels 를 이름순으로 정렬했을 때 1부터 센 순서 (review 그림의 번호와 같다).
이미 데이터셋에 있는 장면(같은 분)은 그 split을 따르고, 새 장면은 train/val/test 비율대로 나눈다.
"""
import os, random, re, shutil, sys
from collections import defaultdict

src, auto, root = sys.argv[1:4]
skip = {int(x) for x in sys.argv[4].split(",")} if len(sys.argv) > 4 else set()
RATIO = {"test": 0.10, "val": 0.19}

def scene(stem):
    m = re.search(r"(\d{6,8})[-_](\d{4})", stem)
    return m.group(1) + "-" + m.group(2) if m else re.sub(r"--\d+$", "", stem)

def out_name(stem):
    return "wdeer_" + re.sub(r"[^0-9A-Za-z_]+", "-", stem).strip("-_")

# 기존 wdeer_ 사진의 장면별 split
orig = {out_name(n.split(".rf.")[0]): n.split(".rf.")[0] for n in os.listdir(os.path.join(src, "train", "images"))}
scene_split = {}
for s in ("train", "val", "test"):
    for f in os.listdir(os.path.join(root, "images", s)):
        if f.startswith("wdeer_"):
            scene_split[scene(orig[f[:-4]])] = s

labs = sorted(os.listdir(os.path.join(auto, "labels")))
picked = [(i, n) for i, n in enumerate(labs, 1) if i not in skip]
new_scenes = sorted({scene(n.split(".rf.")[0]) for _, n in picked} - set(scene_split))
random.Random(42).shuffle(new_scenes)
per = defaultdict(int)
for _, n in picked:
    per[scene(n.split(".rf.")[0])] += 1
filled = {"test": 0, "val": 0}
total_new = sum(per[s] for s in new_scenes)
for sc in new_scenes:
    t = next((k for k in ("test", "val") if filled[k] < round(total_new * RATIO[k])), "train")
    scene_split[sc] = t
    if t != "train":
        filled[t] += per[sc]

counts = defaultdict(int)
for _, n in picked:
    stem = n.split(".rf.")[0]
    s = scene_split[scene(stem)]
    o = out_name(stem)
    shutil.copyfile(os.path.join(src, "train", "images", n[:-4] + ".jpg"), os.path.join(root, "images", s, o + ".jpg"))
    shutil.copyfile(os.path.join(auto, "labels", n), os.path.join(root, "labels", s, o + ".txt"))
    counts[s] += 1
for s in ("train", "val", "test"):
    print(s, counts[s])
