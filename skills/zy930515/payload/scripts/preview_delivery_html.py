#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付页 HTML 一键验收（抖音出稿交付页）

作用：模板或成品稿 → ① 统计占位符与外链 ② 生成填满占位词的预览副本
      ③ headless 整页截图 ④ 按 2200px 切段（方便逐屏 vision_analyze）
      ⑤ --player-test 时注入 rAF shim + 自动点播放，打印每个播放器走到第几秒

用法（Windows 原生路径；bash 里传参用 D:\\... 或 D:/...，不要用 /d/...）：
  python scripts/preview_delivery_html.py "D:\\...\\x_抖音三版_2026-11-25.html" --out "D:\\tmp\\preview"
  python scripts/preview_delivery_html.py "D:\\...\\模板.html" --out D:\\tmp\\preview --player-test

只依赖标准库；切段需要 Pillow（没有就跳过切段，只出全页图）。
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

# Windows 控制台和管道默认是 GBK：中文输出被 agent 读到会乱码，表情符号直接报错，统一按 UTF-8 出
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

PLACEHOLDER = re.compile(r"【填[： ]([^】]*)】|【填】")
CHROME_DEFAULT = r"C:/Program Files/Google/Chrome/Application/chrome.exe"


def fill_preview(text):
    """把占位符换成提示语前 16 字，长度接近真实文案，能暴露折行/孤字问题。"""
    def rep(m):
        hint = (m.group(1) or "").split("：", 1)[-1]
        hint = re.split(r"[，,。；;｜|]", hint)[0].strip()
        return hint[:16] or "示例内容"
    return PLACEHOLDER.sub(rep, text)


def run_chrome(chrome, url, out_png, height, extra_args=(), dump=False):
    prof = tempfile.mkdtemp(prefix="dvprof_")
    cmd = [
        chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--hide-scrollbars", "--no-first-run",
        "--user-data-dir=" + prof,
        "--window-size=1440,%d" % height,
        "--virtual-time-budget=6000",
    ]
    cmd += list(extra_args)
    if dump:
        cmd.append("--dump-dom")
    else:
        cmd.append("--screenshot=" + out_png)
    cmd.append(url)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return p.stdout or ""
    finally:
        shutil.rmtree(prof, ignore_errors=True)


def crop_segments(png, outdir, step=2200):
    try:
        from PIL import Image
    except ImportError:
        print("！没装 Pillow，跳过切段（整页图已生成，可人工滚动看）")
        return 0
    im = Image.open(png)
    w, h = im.size
    n = 0
    for a in range(0, h, step):
        n += 1
        im.crop((0, a, w, min(a + step, h))).save(os.path.join(outdir, "seg%02d.png" % n))
    print("切段 %d 张（每张 %dpx）" % (n, step))
    return n


def player_test(chrome, path, height):
    """headless 下 rAF 不走，会把播放器看成卡在第 0 帧 —— 换成 setTimeout 再点播放。"""
    shim = """
<script>
window.requestAnimationFrame=function(cb){return setTimeout(function(){cb(performance.now())},16)};
window.cancelAnimationFrame=function(id){clearTimeout(id)};
setTimeout(function(){document.querySelectorAll("button.play").forEach(function(b){b.click()});},50);
</script>
</body></html>"""
    src = open(path, encoding="utf-8").read()
    tmp_path = path.replace(".html", "_playertest.html")
    open(tmp_path, "w", encoding="utf-8").write(src.replace("</body></html>", shim))
    dom = run_chrome(chrome, "file:///" + tmp_path.replace("\\", "/"), "", 1200, dump=True)
    tms = re.findall(r'<span class="tm">([^<]*)</span>', dom)
    bars = re.findall(r'<div class="bar"><i style="width: ([^;"]*)', dom)
    print("播放器读数（应全部离开 0-3s 且互相一致）：")
    for i, t in enumerate(tms, 1):
        print("  p%d 当前镜头 %s" % (i, t))
    print("进度条：%s" % ", ".join(bars) if bars else "进度条：未读到")
    if not tms:
        print("！没读到 .tm —— 检查舞台结构是不是还叫 <span class=\"tm\">")
    os.remove(tmp_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "delivery_preview"))
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    ap.add_argument("--height", type=int, default=16000)
    ap.add_argument("--player-test", action="store_true")
    a = ap.parse_args()

    try:
        src = open(a.html, encoding="utf-8").read()
    except OSError as exc:
        # 文件不存在、是目录、没权限：说清原因再退，不甩一屏异常栈
        print("读不了文件：%s（%s）" % (a.html, exc.strerror or exc), file=sys.stderr)
        sys.exit(2)
    except UnicodeDecodeError:
        print("文件不是 UTF-8 编码，另存为 UTF-8 再试：%s" % a.html, file=sys.stderr)
        sys.exit(2)
    n_fill = len(re.findall(r"【填", src))
    n_ext = len(re.findall(r"https?://", src))
    print("占位符 %d 处（成品必须 0；模板有值正常）｜外链 %d 处（必须 0）" % (n_fill, n_ext))
    if n_ext:
        print("！外链来自哪里：注释里写网址样例也会命中，改成文字描述")

    os.makedirs(a.out, exist_ok=True)
    preview = os.path.join(a.out, os.path.basename(a.html).replace(".html", "_预览.html"))
    open(preview, "w", encoding="utf-8").write(fill_preview(src))
    print("预览：%s（内容为占位词，只验版式）" % preview)

    if not os.path.exists(a.chrome):
        print("！找不到 Chrome：%s —— 换 --chrome 指向本机浏览器" % a.chrome)
        return 1
    png = os.path.join(a.out, "full.png")
    run_chrome(a.chrome, "file:///" + preview.replace("\\", "/"), png, a.height)
    print("整页图：%s" % png)
    crop_segments(png, a.out)
    if a.player_test:
        player_test(a.chrome, preview, a.height)
    print("下一步：逐屏 vision_analyze，问具体问题（两栏错位 / 字幕列单字孤行 / 三播放器画面框是否独立 / 页脚对齐）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
