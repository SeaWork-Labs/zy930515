# 出稿 → 单文件 HTML 交付页（抖音双方向版）

出完 md 稿之后默认再出一份 HTML：**每次出稿两份产物 = `.md` + 同名 `.html`**。
md 给人改字，HTML 给人看/存档（双击就能开，不用装任何东西）。

## 一、定形态

| 项 | 结论 |
|---|---|
| 文件数 | **一个** `.html`，离线双击可开，0 外链（外链计数必须 0） |
| 与 md 的关系 | md 留作改字底稿，HTML 是发出去的那份；**两份都发** |
| 命名 | 与 md 同目录：`<主题>_抖音双方向_<YYYY-MM-DD>.md / .html` |
| 模板 | `templates/出稿交付页_模板.html`，整份复制改名，只改内容，CSS/JS 一律不动 |

## 二、板块顺序（固定）

1. 概览与方向说明（三段基线 + 双方向对照）
2. 第 1 方向卡片（标题 / 口播 / 逐句字幕 / 素材拍法 / 七列分镜表 / 首帧示意）
3. 分镜预演 · 第 1 方向
4. 第 2 方向卡片 + 预演
5. 备选钩子 ×3 + 测试顺序
6. 指纹与记录（含「待你确认 / 待补」）

每张卡片内**必备**：发布用标题（2-3 话题）、口播稿、逐句字幕（编号 chip，与分镜"说哪句"逐字一致）、
素材拍法一行、七列分镜表（10 行 = 5 模块 × 2 行）、9:16 首帧示意。

## 三、结构与 CSS 硬规则

```css
.tw{overflow-x:auto}                         /* 表格外层必包，窄屏横向滚 */
table.sb td:nth-child(5){white-space:nowrap} /* 字幕列！防单字孤行 */
th{position:sticky;top:0}
@media print{aside{display:none} button.cp{display:none} .ctrl,.bar{display:none} .card{break-inside:avoid}}
@media (max-width:900px){aside{position:static;height:auto} aside nav{flex-direction:row;flex-wrap:wrap}}
```

- 首帧示意是 **9:16 竖屏**（`aspect-ratio:9/16`），大字压中下 1/3，右侧留点赞/评论区。
- 两个方向的分镜预演播放器**互相独立**：`DATA.p1/p2`、`WF.p1/p2`，时间轴各自从 0 起。
- 镜数 = 该方向分镜表行数（默认 10 行）；`DATA` 最后一镜止秒 = 该方向总时长（默认 30）。
- 线框类型含 `ui2`（平台 UI 区：点赞/评论/购物车占位）；入口没有就写占位，不假设具体电商功能。

## 四、验收（必须渲染 + 逐屏看）

```bash
CHROME="C:/Program Files/Google/Chrome/Application/chrome.exe"
"$CHROME" --headless=new --disable-gpu --no-sandbox --hide-scrollbars --no-first-run \
  --user-data-dir="<临时目录>/prof" --window-size=1440,11000 --virtual-time-budget=6000 \
  --screenshot="<临时目录>/full.png" "file:///<稿>.html"
```

- 渲染本地 HTML，独立临时 profile，收尾删掉。
- 长页（双方向 ≈ 7000-11000px）一次全截，再按 2000-2500px 切段看。
- headless 下 rAF 不走，播放器会像卡在第 0 帧；自测时把 rAF 换成 setTimeout 再点播放。

用验收脚本一条命令出结果：

```bash
PY="<你的 python 解释器>"
"$PY" scripts/preview_delivery_html.py "<稿>.html" --out <预览目录> --player-test
```

## 五、坑

1. 识图模型会读错稿里的字 —— 验收只看版式，不用来校对文案。
2. 两个方向的分镜表容易复制粘贴后忘了改时间 → 交稿前对一遍"时间列加起来 = 总时长"。
3. 页脚免责别省：出现价格/权益就必须配"以当期官方信息为准"。
4. 聊天里只给"标题 + 口播原文 + 指纹"，分镜表/首帧/备选钩子指到附件。
5. 模板注释里不许写占位符字面量，也不许写网址样例 —— 注释会随成品复制，导致自检误判。
6. 占位符只允许一种写法：`【填：提示语】` 或裸 `【填】`，不许混用逗号变体。
7. 长页高度按 16000 留，避免把末尾版块截掉。
