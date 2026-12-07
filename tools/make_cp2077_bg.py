# -*- coding: utf-8 -*-
"""Генератор фона CP2077 для экрана колонки 240x240 (xiaozhi theme).
Жёлто-чёрный HUD: рамка, угловые скобы, глитч-сканлайны, circuits.
Без текста — центр тёмный, чтобы чат читался.
"""
from PIL import Image, ImageDraw
import random

W = H = 240
YELLOW = (245, 215, 66)      # CP2077 жёлтый
YELLOW_DIM = (140, 122, 38)
BLACK = (10, 10, 12)
RED = (255, 40, 40)

random.seed(77)
img = Image.new("RGB", (W, H), BLACK)
d = ImageDraw.Draw(img)

# --- глитч-сканлайны (редкие горизонтальные полосы) ---
for _ in range(14):
    y = random.randint(0, H - 1)
    h = random.choice([1, 1, 2])
    shade = random.randint(18, 40)
    d.rectangle([0, y, W, y + h], fill=(shade, shade, shade // 2))

# --- рамка HUD ---
d.rectangle([4, 4, W - 5, H - 5], outline=YELLOW_DIM, width=1)

# --- угловые скобы (жёлтые, толще) ---
L = 22
for (x0, y0, dx, dy) in [(4, 4, 1, 1), (W - 5, 4, -1, 1), (4, H - 5, 1, -1), (W - 5, H - 5, -1, -1)]:
    d.line([x0, y0, x0 + dx * L, y0], fill=YELLOW, width=2)
    d.line([x0, y0, x0, y0 + dy * L], fill=YELLOW, width=2)

# --- circuits: короткие линии с точками по углам ---
for _ in range(10):
    x = random.randint(12, W - 12)
    y = random.randint(12, H - 12)
    # не рисуем в центре (зона чата)
    if 60 < x < 180 and 60 < y < 180:
        continue
    ln = random.randint(8, 20)
    horiz = random.random() < 0.5
    if horiz:
        d.line([x, y, x + ln, y], fill=YELLOW_DIM, width=1)
        d.ellipse([x + ln - 2, y - 2, x + ln + 2, y + 2], fill=YELLOW)
    else:
        d.line([x, y, x, y + ln], fill=YELLOW_DIM, width=1)
        d.ellipse([x - 2, y + ln - 2, x + 2, y + ln + 2], fill=YELLOW)

# --- красный глитч-акцент (маленький, в углу) ---
d.line([W - 30, H - 12, W - 12, H - 12], fill=RED, width=1)
d.line([W - 12, H - 30, W - 12, H - 12], fill=RED, width=1)

# --- затемнение центра под читаемость чата ---
overlay = Image.new("L", (W, H), 0)
od = ImageDraw.Draw(overlay)
od.rectangle([30, 30, W - 31, H - 31], fill=90)
img = Image.composite(Image.new("RGB", (W, H), BLACK), img, overlay)
img = Image.blend(img, Image.new("RGB", (W, H), BLACK), 0.25)
# рамка и скобы поверх затемнения (перерисовываем)
d = ImageDraw.Draw(img)
d.rectangle([4, 4, W - 5, H - 5], outline=YELLOW_DIM, width=1)
for (x0, y0, dx, dy) in [(4, 4, 1, 1), (W - 5, 4, -1, 1), (4, H - 5, 1, -1), (W - 5, H - 5, -1, -1)]:
    d.line([x0, y0, x0 + dx * L, y0], fill=YELLOW, width=2)
    d.line([x0, y0, x0, y0 + dy * L], fill=YELLOW, width=2)

out = r"C:\XiaoZhi-PC\workspace\cp2077_bg.png"
img.save(out)
print("OK:", out, img.size)