#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""六维变体指纹挑选器（只依赖标准库）。

读 templates/已出稿台账.csv，避开近期用过的组合，出未重复的指纹。

用法：
    python pick_variant.py --主题 "防晒怎么选" --n 2
    python pick_variant.py --主题 "防晒怎么选" --n 3 --pin 防晒
    python pick_variant.py --scan
"""
from __future__ import annotations

import argparse
import csv
import os
import random
import sys

# Windows 控制台和管道默认是 GBK：中文输出被 agent 读到会乱码，表情符号直接报错，统一按 UTF-8 出
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

DIMS = {
    "A": ["喊人群", "戳痛点", "给结果", "反常识", "对比实测", "悬念好奇", "权威背书", "算账", "场景身份"],
    "B": ["第一人称", "第二人称", "第三人称", "家人", "内行专家", "主角自述"],
    "C": ["问题解决", "时间线", "对比", "清单", "反转"],
    "D": ["轻松", "温馨", "吐槽", "惊讶", "治愈"],
    "E": ["学生", "上班族", "宝妈", "独居", "新人", "通用大众"],
    "F": ["极简", "中等", "详细", "清单式"],
}
LEDGER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "已出稿台账.csv")


def read_used(subject_filter: str = "") -> set[str]:
    used: set[str] = set()
    if not os.path.exists(LEDGER):
        return used
    with open(LEDGER, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            if subject_filter and subject_filter not in (row.get("主题") or ""):
                continue
            fp = row.get("变体指纹") or ""
            if fp and "-" in fp and "【" not in fp:
                used.add(fp.strip())
    return used


def make_fp(rng: random.Random) -> str:
    return "-".join(f"{k}{rng.randint(1, len(v))}" for k, v in DIMS.items())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--主题", dest="subject", default="")
    ap.add_argument("--pin", dest="pin", default="", help="按主题关键词过滤台账")
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--scan", action="store_true")
    args = ap.parse_args()
    if args.n < 1:
        ap.error("--n 至少要 1，不然给不出任何变体")

    filt = args.pin or args.subject
    used = read_used(filt)

    if args.scan:
        print(f"台账记录组合数：{len(used)}（过滤={filt or '全部'}）")
        for fp in sorted(used):
            print("  ", fp)
        return 0

    rng = random.Random()
    picked: list[str] = []
    seen = set(used)
    guard = 0
    while len(picked) < args.n and guard < 10000:
        guard += 1
        fp = make_fp(rng)
        if fp in seen:
            continue
        seen.add(fp)
        picked.append(fp)

    tag = " 未比对历史" if not used else ""
    print(f"主题：{args.subject or '（未指定）'}{tag}")
    for i, fp in enumerate(picked, 1):
        detail = " / ".join(
            f"{part[0]}={DIMS[part[0]][int(part[1:]) - 1]}" for part in fp.split("-")
        )
        print(f"  第{i}版 {fp}  → {detail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
