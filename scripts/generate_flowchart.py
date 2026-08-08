#!/usr/bin/env python3
"""
生成小红书 Plog 笔记写作流程图（PNG）
9步标准化流程，每步标注使用的 Skill
"""

from PIL import Image, ImageDraw, ImageFont
import os

# ========== 配置 ==========
W, H = 1200, 1420
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
OUT_PATH = os.path.join(OUT_DIR, "workflow-flowchart.png")

# 字体（Windows 自带）
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"   # 微软雅黑粗体
FONT_REG  = "C:/Windows/Fonts/msyh.ttc"      # 微软雅黑常规

F_TITLE    = ImageFont.truetype(FONT_BOLD, 38)
F_SUBTITLE = ImageFont.truetype(FONT_REG,  20)
F_PHASE    = ImageFont.truetype(FONT_BOLD, 22)
F_STEP     = ImageFont.truetype(FONT_BOLD, 26)
F_DESC     = ImageFont.truetype(FONT_REG,  17)
F_SKILL    = ImageFont.truetype(FONT_BOLD, 15)
F_NUM      = ImageFont.truetype(FONT_BOLD, 22)

# 布局常量
MARGIN_X    = 80
BOX_W       = W - 2 * MARGIN_X   # 1040
BOX_H       = 100
BOX_RADIUS  = 12
ARROW_H     = 30
PHASE_LABEL_H = 35
TITLE_H     = 120

# 颜色方案（三阶段分色）
phases = [
    {
        "name": "规划阶段",
        "color": "#6B8E9E",       # 主色
        "bg": "#F0F5F8",          # 盒子背景
        "tag_bg": "#E3EDF3",      # skill 标签背景
        "tag_text": "#3A5F70",    # skill 标签文字
    },
    {
        "name": "创作阶段",
        "color": "#7BA47E",
        "bg": "#F0F5F0",
        "tag_bg": "#E8F0E5",
        "tag_text": "#3D6B40",
    },
    {
        "name": "检查阶段",
        "color": "#C4956C",
        "bg": "#F8F0E8",
        "tag_bg": "#F0E5D8",
        "tag_text": "#8A6440",
    },
]

# 9步流程数据
steps = [
    {"num": "1", "name": "选题",         "skill": "li-topic",                  "desc": "认知劫持理论诊断 · 爆款公式 · 选题分级",           "phase": 0},
    {"num": "2", "name": "定钩子",       "skill": "xhs-hook-generator",        "desc": "决策树判定 · 文字版（SOP/提示词）或图片版（信息图）", "phase": 0},
    {"num": "3", "name": "写正文",       "skill": "xhs-dna-writer",            "desc": "四段式DNA结构 · 「.」分隔符 · 关于我4行 · emoji规范", "phase": 0},
    {"num": "4", "name": "写标题",       "skill": "xhs-dna-writer（子模块）",   "desc": "计宽算法校验 ≤20.5 · 前缀/@官方3/进度一致性校验",   "phase": 1},
    {"num": "5", "name": "配图",         "skill": "pillow-cn-emoji-infographic","desc": "Pillow逐字渲染中文+emoji · 3:4信息图（1080×1440）",  "phase": 1},
    {"num": "6", "name": "写配图文案",   "skill": "小红书plog配图文案生成",      "desc": "按图片数N拆N段 · 每段≤50字+1个单码点emoji",         "phase": 1},
    {"num": "7", "name": "合规检查",     "skill": "xhs-compliance-checker",    "desc": "检测站外导流/极限词/承诺收益/平台断言四类红线",      "phase": 2},
    {"num": "8", "name": "定标签",       "skill": "xhs-tag-composer",          "desc": "四层结构（品牌+活动×4+大词+中词+小词=11-14个）+ @官方3","phase": 2},
    {"num": "9", "name": "确定发布时间", "skill": "排期管理",                    "desc": "填入飞书「发布日期」字段 · 每2天一篇/晚19:00",       "phase": 2},
]

# ========== 绘制 ==========
img = Image.new('RGB', (W, H), '#FFFFFF')
draw = ImageDraw.Draw(img)

# --- 标题 ---
title = "小红书 Plog 笔记写作流程"
subtitle = "9步标准化流程 · 每步标注使用 Skill"
tw = draw.textlength(title, font=F_TITLE)
draw.text(((W - tw) / 2, 28), title, font=F_TITLE, fill='#1A1A2E')
sw = draw.textlength(subtitle, font=F_SUBTITLE)
draw.text(((W - sw) / 2, 78), subtitle, font=F_SUBTITLE, fill='#636E72')

# 分隔线
draw.line([(MARGIN_X, 110), (W - MARGIN_X, 110)], fill='#E0E0E0', width=1)

# --- 逐步绘制 ---
y = TITLE_H
current_phase = -1

for i, step in enumerate(steps):
    phase_idx = step["phase"]
    phase = phases[phase_idx]

    # 阶段标签
    if phase_idx != current_phase:
        current_phase = phase_idx
        draw.text((MARGIN_X + 4, y + 4), f"\u25ce {phase['name']}", font=F_PHASE, fill=phase['color'])
        y += PHASE_LABEL_H

    # --- 步骤盒子 ---
    box_x = MARGIN_X
    box_y = y
    draw.rounded_rectangle(
        [box_x, box_y, box_x + BOX_W, box_y + BOX_H],
        radius=BOX_RADIUS,
        fill=phase['bg'],
        outline=phase['color'],
        width=2
    )

    # 步骤编号圆圈
    circle_cx = box_x + 40
    circle_cy = box_y + BOX_H // 2
    circle_r  = 20
    draw.ellipse(
        [circle_cx - circle_r, circle_cy - circle_r,
         circle_cx + circle_r, circle_cy + circle_r],
        fill=phase['color']
    )
    num_text = step["num"]
    nw = draw.textlength(num_text, font=F_NUM)
    nbbox = F_NUM.getbbox(num_text)
    nh = nbbox[3] - nbbox[1]
    draw.text(
        (circle_cx - nw / 2, circle_cy - nh / 2 - nbbox[1] - 1),
        num_text, font=F_NUM, fill='white'
    )

    # 步骤名称
    name_x = circle_cx + circle_r + 20
    draw.text((name_x, box_y + 20), step["name"], font=F_STEP, fill='#2D3436')

    # 步骤描述
    draw.text((name_x, box_y + 56), step["desc"], font=F_DESC, fill='#636E72')

    # --- Skill 标签（药丸形） ---
    skill_text = step["skill"]
    skill_tw = draw.textlength(skill_text, font=F_SKILL)
    tag_w = int(skill_tw) + 28
    tag_h = 28
    tag_x = box_x + BOX_W - tag_w - 15
    tag_y = box_y + 18
    draw.rounded_rectangle(
        [tag_x, tag_y, tag_x + tag_w, tag_y + tag_h],
        radius=tag_h // 2,
        fill=phase['tag_bg'],
        outline=phase['color'],
        width=1
    )
    # 标签文字垂直居中
    sbbox = F_SKILL.getbbox(skill_text)
    sh = sbbox[3] - sbbox[1]
    draw.text(
        (tag_x + 14, tag_y + (tag_h - sh) / 2 - sbbox[1]),
        skill_text, font=F_SKILL, fill=phase['tag_text']
    )

    y += BOX_H

    # --- 箭头 ---
    if i < len(steps) - 1:
        arrow_x = W // 2
        arrow_top = y + 2
        arrow_bottom = y + ARROW_H - 6
        draw.line([(arrow_x, arrow_top), (arrow_x, arrow_bottom)], fill='#B2BEC3', width=2)
        # 箭头头部
        draw.polygon([
            (arrow_x, y + ARROW_H),
            (arrow_x - 7, arrow_bottom),
            (arrow_x + 7, arrow_bottom)
        ], fill='#B2BEC3')
        y += ARROW_H

# --- 底部注释 ---
note = "* 各步骤顺序可根据实际情况微调，建议将「合规检查」升级为发布前总检查"
draw.text((MARGIN_X, y + 15), note, font=F_DESC, fill='#999999')

# ========== 保存 ==========
os.makedirs(OUT_DIR, exist_ok=True)
img.save(OUT_PATH, 'PNG', optimize=True)
print(f"Flowchart saved: {OUT_PATH}")
print(f"Size: {img.size}")
