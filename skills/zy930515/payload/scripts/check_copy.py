#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抖音爆款文案出稿前的机器自检（只依赖标准库）。

用法：
    python check_copy.py 稿子.txt --form video --strict
    python check_copy.py 稿子.txt --form image

检查项：
  E 级（必须改）：空话/禁词、书面连接词、提问式开场、跨平台导流、弱促单、字数严重超限
  W 级（建议改）：单句 >20 字、连续两句等长、段落 >3 句、价格没留占位

退出码：--strict 且有 E 级问题 → 1；否则 0。
"""
from __future__ import annotations

import argparse
import re
import sys

# Windows 控制台和管道默认是 GBK：中文输出被 agent 读到会乱码，表情符号直接报错，统一按 UTF-8 出
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

FORM_PRESETS = {
    "video": {"durations": {15: (55, 70), 30: (120, 150)}},
    "image": {"durations": {}},
}

EMPTY_PHRASES = [
    "品质生活", "美好生活", "从这里开始", "伴你左右", "伴你每一天", "匠心之作",
    "开启美好", "让每一餐更美好", "极致", "顶级", "完美焕新", "焕新升级",
    "首先", "其次", "总之", "综上所述", "此外", "同时", "无疑", "显然",
    "众所周知", "事实上", "值得注意的是", "不仅如此", "值得一提的是", "由此可见",
]
BANNED_WORDS = [
    "最好", "第一名", "唯一", "国家级", "世界级", "100%", "全网最低", "销量第一",
    "永久", "终身", "保证", "彻底解决", "根治", "治疗", "抗癌", "降三高", "排毒",
    "吊打", "秒杀同行", "碾压", "原价", "仅此一天", "史上最低", "亏本清仓",
]
OFFSITE = ["去京东买", "去天猫买", "跨平台购买", "加微信", "进群", "私聊我"]
WEAK_CTA = ["欢迎了解", "欢迎咨询", "感兴趣可以", "有需要的可以看看"]
FIELD_LINE = re.compile(
    r"^\s*(主题|方向|标题|口播稿|口播|逐句字幕|字幕|首帧方案|分镜|素材拍法|"
    r"备选钩子|变体指纹|钩子指纹|测试顺序|七列分镜表|【方向|【主题|【备选|【测试|【素材|【变体|【钩子)"
)
VERSION_MARK = re.compile(r"^\s*【?(方向[一二三1-3]|种草向|卖货向|第?\s*[0-9一二三]\s*版)")

SENT_SPLIT = re.compile(r"[。！？!?；;\n，、：]+")
PARA_SPLIT = re.compile(r"[。！？!?；;\n]+")
QUESTION_OPEN = re.compile(r"^\s*[「\"']?(你家的?|你们家|是不是|有没有|凭什么|为什么|怎么选|怎么办|你知道吗|听说过吗)")
QUESTION_TAIL = re.compile(r"(吗|呢)\s*[？?]?\s*$|[？?]")


def load_text(path: str) -> str:
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=enc) as fh:
                return fh.read()
        except UnicodeDecodeError:
            continue
        except OSError as exc:
            # 文件不存在、是目录、没权限：说清原因再退，不甩一屏异常栈
            raise SystemExit(f"读不了这个文件：{path}（{exc.strerror or exc}）")
    raise SystemExit(f"读不了这个文件（编码既不是 utf-8 也不是 gbk）：{path}")


def cjk_len(text: str) -> int:
    return len(re.sub(r"[\s，。！？、；：\"'（）()《》…—·,.!?:;\-]", "", text))


class Report:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, str, int]] = []

    def add(self, level: str, rule: str, line: str, lineno: int) -> None:
        self.items.append((level, rule, line.strip(), lineno))

    def count(self, level: str) -> int:
        return sum(1 for i in self.items if i[0] == level)

    def dump(self) -> None:
        if not self.items:
            print("✅ 0 个问题：禁词、开场、引导、字数都过了。")
            return
        for level, rule, line, lineno in self.items:
            mark = "❌" if level == "E" else "⚠️ "
            print(f"{mark} L{lineno} [{rule}] {line[:60]}")
        print(f"\n合计：E 级 {self.count('E')} 条，W 级 {self.count('W')} 条")


def check_lines(lines: list[str], rep: Report) -> None:
    prev_len = 0
    joined = "\n".join(lines)
    for idx, raw in enumerate(lines, start=1):
        line = raw.rstrip("\n")
        if not line.strip() or FIELD_LINE.match(line):
            prev_len = 0
            continue

        for w in EMPTY_PHRASES + BANNED_WORDS + WEAK_CTA:
            if w in line:
                rep.add("E", f"禁词:{w}", line, idx)

        first = SENT_SPLIT.split(line.strip())[0]
        if QUESTION_OPEN.match(first) or QUESTION_TAIL.search(first):
            rep.add("E", "提问式开场", line, idx)

        sents = [s for s in SENT_SPLIT.split(line) if s.strip()]
        same_len_hit = False
        for s in sents:
            n = cjk_len(s)
            if n > 20:
                rep.add("W", f"句长{n}字>20", s, idx)
            if not same_len_hit and n >= 8 and prev_len >= 8 and abs(n - prev_len) <= 1:
                rep.add("W", "连续两句等长", s, idx)
                same_len_hit = True
            prev_len = n

        para_sents = len([s for s in PARA_SPLIT.split(line) if s.strip()])
        if para_sents > 3:
            rep.add("W", f"一段{para_sents}句>3", line, idx)

    for w in OFFSITE:
        if w in joined:
            rep.add("E", f"跨平台导流:{w}", "(全文)", 0)
    if ("活动价" in joined or "券后" in joined) and not re.search(r"【(金额自填|权益自填)】", joined):
        rep.add("W", "价格权益没留占位", "(全文)", 0)


def version_lengths(lines: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    title, buf = "", []
    for line in lines:
        if VERSION_MARK.match(line):
            if title:
                out.append((title, cjk_len("".join(buf))))
            title = line.strip()
            buf = []
            continue
        if title and not FIELD_LINE.match(line):
            buf.append(line)
    if title:
        out.append((title, cjk_len("".join(buf))))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--form", default="video", choices=list(FORM_PRESETS))
    ap.add_argument("--duration", type=int, default=0, help="video 15/30")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    text = load_text(args.path)
    lines = text.splitlines()
    rep = Report()

    check_lines(lines, rep)

    dur_map = FORM_PRESETS[args.form]["durations"]
    if dur_map:
        dur = args.duration or max(dur_map)
        if dur in dur_map:
            low, high = dur_map[dur]
            for title, n in version_lengths(lines):
                if n == 0:
                    continue
                if n < low * 0.7 or n > high * 1.3:
                    rep.add("E", f"字数{n}偏离{dur}s区间{low}-{high}", title, 0)
                elif not (low <= n <= high):
                    rep.add("W", f"字数{n}不在{dur}s区间{low}-{high}", title, 0)

    rep.dump()
    if args.strict and rep.count("E"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
