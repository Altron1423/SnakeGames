"""Shared drawing primitives for the menus and in-game HUD."""
from functools import lru_cache

import pygame as pg

NAVY = "#10141e"
PANEL = "#192233"
EDGE = "#35445b"
BLUE = "#89ceff"
BADGE = "#243952"
WHITE = "#f5f7fc"
MUTED = "#a8b6ca"


@lru_cache(maxsize=32)
def font(size, bold):
    return pg.font.SysFont("segoeui", size, bold=bold)


def text(surface, value, x, y, size=17, color=WHITE, bold=False, anchor="midleft", width=None):
    face = font(size, bold)
    value = str(value)
    if width is not None and face.size(value)[0] > width:
        if width < face.size("…")[0]:
            return
        value = value[:int(width)]
        while value and face.size(value + "…")[0] > width:
            value = value[:-1]
        value += "…"
    image = face.render(value, True, color)
    surface.blit(image, image.get_rect(**{anchor: (x, y)}))


def logo(surface, x, y, step=7):
    for row, pattern in enumerate(("111", "100", "111", "001", "111")):
        for col, cell in enumerate(pattern):
            if cell == "1":
                pg.draw.rect(surface, BLUE, (x + col*step, y + row*step, step-1, step-1))


TITLES = {
    "main_menu": "SNAKE GAMES",
    "settings": "Настройки",
    "single_saves": "Одиночная игра",
    "online_servers": "Сетевая игра",
    "download_screen": "Подключение",
}


def menu(surface, name):
    w, h = surface.get_size()
    if name == "game_select":
        surface.fill("#141b28")
        pg.draw.line(surface, EDGE, (0, 0), (w, 0))
        pg.draw.line(surface, EDGE, (0, h-1), (w, h-1))
        return
    if name not in TITLES:
        return
    surface.fill(NAVY)
    if name in ("single_saves", "online_servers"):
        text(surface, TITLES[name], max(w//2, (w+148)//2 if w < 550 else 0), 40, 23, WHITE, True, "center", w-170)
        return
    # Pixel motif framing the menu, kept clear of the controls.
    for i in range(1, max(1, (w-450)//64)):
        for j in range(1, h//32):
            color = BADGE if (i*3+j) % 9 == 0 else PANEL
            for x in (32*i, w-32*i):
                pg.draw.rect(surface, color, (x-2, j*32, 4, 4))
    y = max(30, h//2-145)
    logo(surface, w//2-15, y-63, 10)
    text(surface, TITLES[name], w//2, y+20, 35, WHITE, True, "center")


def button(surface, rect, caption, status, primary=False):
    if not rect.colliderect(surface.get_rect()):
        return
    fill = {1: PANEL, 2: "#549fd9", 3: "#b1dfff", 4: BLUE} if primary else {
        1: NAVY, 2: "#365a80", 3: BADGE, 4: PANEL
    }
    pg.draw.rect(surface, fill[status], rect, border_radius=8)
    if not primary:
        pg.draw.rect(surface, BLUE if status == 3 else EDGE, rect, 1, border_radius=8)
    color = MUTED if status == 1 else NAVY if primary else WHITE
    size = 16 if rect.height < 45 else 20
    if caption == "Добавить пользовательскую карту" and rect.width < 370:
        caption = "Добавить карту" if rect.width < 240 else "Добавить карту Excel"
    text(surface, caption, *rect.center, size, color, True, "center", rect.width-12)
