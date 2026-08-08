#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pillow 中文 + emoji 信息图 / 配图叠加渲染器

解决:
  - emoji 显示为 □ 方框 -> 用 seguiemj.ttf, 逐字选 font
  - 中文需加粗        -> msyhbd.ttc
  - 半透圆角条文字底  -> rounded_rectangle + white bold text + left align
  - 行高 / 垂直居中   -> 统一 line height, 字符垂直居中
  - emoji 比中文宽    -> 逐字取正确字体宽度, 计算整行宽度防截断

字体(Windows):
  CN bold: C:/Windows/Fonts/msyhbd.ttc
  emoji:   C:/Windows/Fonts/seguiemj.ttf

依赖: pip install pillow
"""
from PIL import Image, ImageDraw, ImageFont

CN_FONT = "C:/Windows/Fonts/msyhbd.ttc"
EMOJI_FONT = "C:/Windows/Fonts/seguiemj.ttf"


def load_fonts(size):
    cn = ImageFont.truetype(CN_FONT, size)
    em = ImageFont.truetype(EMOJI_FONT, size)
    return cn, em


def is_emoji(ch):
    """简易 emoji / 符号判断(覆盖常用平面 + 变体选择符 + Regional Indicator)。"""
    if ch in ('\ufe0f', '\ufe00'):  # 变体选择符
        return True
    cp = ord(ch)
    return (
        0x1F000 <= cp <= 0x1FAFF      # 表情符号补充平面
        or 0x2600 <= cp <= 0x27BF     # 杂项符号 / 装饰
        or 0x2B00 <= cp <= 0x2BFF     # 杂项符号和箭头
        or 0x2190 <= cp <= 0x21FF     # 箭头
        or 0x1F1E6 <= cp <= 0x1F1FF   # 国旗 Regional Indicator
        or 0xFE00 <= cp <= 0xFE0F     # 变体选择符区
    )


def char_width(ch, cn, em, size):
    """取字符渲染宽度(emoji 走 emoji 字体, 比中文约宽 1 倍)。"""
    f = em if is_emoji(ch) else cn
    return f.getlength(ch)


def line_width(line, cn, em, size):
    return sum(char_width(c, cn, em, size) for c in line)


def draw_text_block(draw, xy, lines, cn, em, size, line_gap=16, fill=(255, 255, 255)):
    """
    在 (x, y) 起点逐行绘制, 每行可为混合中文+emoji 字符串。
    逐字选 font 绘制, 统一行高 size+line_gap, 字符垂直居中。
    返回绘制结束后的 y(下一行起点)。
    """
    x, y = xy
    ascent_cn = cn.getbbox("测")[3]
    for line in lines:
        cy = y + (size - (cn.getbbox("测")[3] - cn.getbbox("测")[1])) / 2.0  # 粗略垂直居中
        cx = x
        for ch in line:
            f = em if is_emoji(ch) else cn
            draw.text((cx, cy), ch, font=f, fill=fill)
            cx += f.getlength(ch)
        y = cy + size + line_gap
    return y


def overlay_text_panel(img, lines, pos, size=36, line_gap=16, margin=20,
                       bar_fill=(0, 0, 0, 140), text_fill=(255, 255, 255),
                       radius=18):
    """
    一键「半透深底圆角条 + 白色加粗左对齐文案」叠加。
    img:      PIL Image (会被转 RGBA 处理)
    lines:    list[str] 每行文案(可含 emoji)
    pos:      (x, y) 面板左上角
    size:     字号
    line_gap: 行间距
    margin:   文字到面板边距
    bar_fill: 面板填充色, 含 alpha 即半透
    text_fill:文字颜色
    radius:   圆角半径
    返回叠加后的 PIL Image(RGBA)
    """
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    cn, em = load_fonts(size)
    draw = ImageDraw.Draw(img, 'RGBA')

    max_w = max((line_width(line, cn, em, size) for line in lines), default=0)
    panel_w = int(max_w) + margin * 2
    panel_h = len(lines) * (size + line_gap) + margin * 2
    x, y = pos
    # 半透深底圆角条
    draw.rounded_rectangle([x, y, x + panel_w, y + panel_h], radius=radius, fill=bar_fill)
    # 叠加文字
    draw_text_block(draw, (x + margin, y + margin), lines, cn, em, size, line_gap, fill=text_fill)
    return img


def render_infographic(out_path, lines, canvas_size=(1080, 1440),
                       bg=(255, 252, 245, 255), size=36, line_gap=16,
                       pos=(56, 76), **panel_kw):
    """从空白画布生成一张中文+emoji 信息图(可直接存 png)。"""
    img = Image.new('RGBA', canvas_size, bg)
    img = overlay_text_panel(img, lines, pos, size=size, line_gap=line_gap, **panel_kw)
    img.convert('RGB').save(out_path)
    return img


if __name__ == '__main__':
    # 自测: 生成一张示例信息图
    demo = [
        "两年前我做过家居号🚗",
        "拍仨月才213粉",
        "过程全摊开, 涨了写涨🔁",
    ]
    render_infographic("demo_cn_emoji.png", demo, size=36, line_gap=16)
    print("示例已生成: demo_cn_emoji.png")
