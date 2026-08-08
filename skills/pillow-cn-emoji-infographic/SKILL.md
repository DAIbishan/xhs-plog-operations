---
name: pillow-cn-emoji-infographic
description: 用 Pillow 在图片上渲染中文+emoji 信息图 / 配图文案叠加。解决 emoji 显示为 □ 方框、中文需要加粗、半透圆角条文字底、emoji 宽度比中文宽导致换行截断等经典坑。当需要给小红书配图 / 钩子信息图 / 封面 / Day1 配图叠加中文文案+emoji 时使用。
color: "#FF1B6D"
emoji: 🎨
---

# Pillow 中文 + Emoji 信息图 / 配图叠加

## 什么时候用
- 在图片上叠加中文文案（如小红书笔记配图的「文段 pill」、钩子信息图、封面标题）。
- 文案里混有 emoji，直接用默认字体渲染会出 □ 方框。
- 需要中文加粗、白字+半透深底圆角条、左对齐、emoji 完整保留。

## 经典坑点（务必照做）
1. **emoji □ 方框**：Pillow 默认字体不渲染彩色/单色 emoji。必须用专门的 emoji 字体 **逐字切换 font**。
   - Windows：`C:/Windows/Fonts/seguiemj.ttf`（Segoe UI Emoji，CBDT 单色，Pillow 12 能正确出图：🌱→幼苗 / ⚡→闪电 / 🔍→放大镜）。
2. **中文加粗**：用 `C:/Windows/Fonts/msyhbd.ttc`（Microsoft YaHei Bold）。
3. **逐字 font 选择 + 统一行高 + 垂直居中**：这是解决 □ 框和错位的关键。每个字符单独判断是不是 emoji，命中就用 emoji 字体画、否则用中文粗体画；整行用统一 line height，字符垂直居中。
4. **emoji 比中文宽**：emoji 字符宽 ≈ 66px@38pt，中文 ≈ 33px，**宽约 1 倍**。一行内若含 emoji，整行总宽要按这个算，否则 1080 画布会截字。最大行宽 = `min(画布宽 - margin_x*2, ~18 中文字 ≈ 700px)`。超长行要拆。
5. **半透圆角条文字底**：用 `ImageDraw.rounded_rectangle(box, radius, fill=(0,0,0,140))` 画半透深底，再在上面对齐画白字加粗，得到「白字+半透深底圆角条」效果（参考小红书 plog 封面文案样式）。

## 字体路径（Windows）
```
CN_FONT    = "C:/Windows/Fonts/msyhbd.ttc"     # 中文粗体
EMOJI_FONT = "C:/Windows/Fonts/seguiemj.ttf"   # emoji
```
非 Windows 环境请相应替换（如 macOS 的中文用 `PingFang.ttc`、emoji 用 `Apple Color Emoji.ttf`）。

## 依赖
```
pip install pillow
```
（Pillow 12+ 对 seguiemj 单色渲染支持良好）

## 标准渲染流程（见 scripts/render_cn_emoji.py）
1. `ImageFont.truetype` 加载中文粗体 + emoji 两个字体（同一字号）。
2. 判断单个字符是否为 emoji（surrogate pair / 符号平面 / 变体选择符等）。
3. 逐行绘制文本块：遍历每行字符串，逐字选 font 用 `draw.text((cx,cy), ch, font, fill)` 画，cx 累加 `font.getlength(ch)`。
4. 需要底条时：先按各行最大宽度+边距算面板尺寸，`rounded_rectangle` 画半透深底，再叠加文字块。
5. 每行高度统一为 `size + line_gap`，保证多行对齐。

## 复用脚本
`scripts/render_cn_emoji.py` 提供：
- `is_emoji(ch)` 判断
- `char_width(ch, cn, em, size)` 取字符宽度（emoji 走 emoji 字体）
- `draw_text_block(draw, xy, lines, ...)` 逐行逐字绘制（支持左对齐、白字、统一行高）
- `overlay_text_panel(img, lines, pos, ...)` 一键「半透深底圆角条 + 白色加粗左对齐文案」叠加，返回新图

典型调用：
```python
from render_cn_emoji import overlay_text_panel
img = Image.open("source.jpg").convert("RGBA")
lines = ["两年前我做过家居号", "拍仨月才213粉🚗", "过程全摊开"]
img2 = overlay_text_panel(img, lines, pos=(56, 76), size=36, line_gap=16)
img2.convert("RGB").save("out.png")
```

## 实战要点（来自小红书配图项目）
- 封面 3:4（1080×1440），信息图统一奶油底+鼠尾草绿配色。
- 每张图都要加文段（不要只前几张加），文段按序号拆短句、每条断句一行、左对齐、加粗、保留 emoji。
- emoji 用单码点（🚗🔁🌱⚡🔍），避免 ZWJ 组合在部分环境渲染异常。
- 渲染后务必目检：emoji 是否出图、行尾是否被截、行高是否对齐。
