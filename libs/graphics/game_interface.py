"""Fixed game panels around the scrolling map."""
import pygame as pg

from ..loaders.image_loader import image_loader
from ..math import Size2
from ..save import PLATE_SIZE


class GameInterface:
    HEADER, SIDE, FOOTER = 60, 240, 40
    INK = (40, 37, 34)
    PAPER = (230, 230, 230)
    LIGHT = (255, 246, 225)

    def __init__(self, window):
        self.window = window
        self.clock = window.manager.main_screen._application.clock
        self.font = pg.font.SysFont("arial", 18)
        self.bold = pg.font.SysFont("arial", 18, bold=True)
        self.title = pg.font.SysFont("arial", 23, bold=True)
        self.small = pg.font.SysFont("arial", 16)
        self.frame = None
        self.map_title = None

    @property
    def surface_size(self):
        """Only the battlefield is visible to the camera."""
        w, h = self.window.surface.get_size()
        return Size2(max(120, w - self.SIDE), max(60, h - self.HEADER - self.FOOTER))

    def text(self, value, x, y, font=None, color=INK, right=False, width=None):
        font = font or self.font
        value = str(value)
        if width is not None:
            if width < 18:
                return
            if font.size(value)[0] > width:
                value = value[:width]
                while value and font.size(value + "…")[0] > width:
                    value = value[:-1]
                value += "…"
        image = font.render(value, True, color)
        rect = image.get_rect(midright=(x, y)) if right else image.get_rect(midleft=(x, y))
        self.frame.blit(image, rect)

    def resize(self, w, h):
        self.frame = pg.Surface((w, h))
        wood = image_loader.get("button_texture_1")
        self.header = pg.transform.smoothscale(wood, (w, max(self.HEADER, w//6)))
        self.band = pg.transform.smoothscale(wood, (self.SIDE, 40))

    def draw(self, client, field):
        w, h = self.window.surface.get_size()
        if not w or not h:
            return
        if self.frame is None or self.frame.get_size() != (w, h):
            self.resize(w, h)
        x = w - self.SIDE
        p = client.player
        self.frame.fill(self.PAPER)
        self.frame.blit(field, (0, self.HEADER))
        self.frame.blit(self.header, (0, 0), (0, (self.header.get_height()-60)//2, w, 60))
        if w >= 700:
            self.text("SNAKE GAMES", 22, 30, self.title, self.LIGHT)
        left = 230 if w >= 700 else 12
        self.text(f"Карта: {self.map_title or client.map_block.name}", left, 30, self.font, self.LIGHT,
                  width=x-left-8)

        def section(title, y):
            self.frame.blit(self.band, (x, y))
            self.text(title, x+24, y+20, self.bold, self.LIGHT)

        def row(label, value, y):
            self.text(label, x+18, y)
            self.text(value, w-18, y, self.bold, right=True, width=110)

        # Tighten spacing for smaller windows without scaling the text.
        gap = min(43, max(24, (h-410)//6))
        section("Статистика", 60)
        self.text(p.name, x+18, 106+gap//2, self.title, width=204)
        row("ID", p.id, 106+gap*1.5)
        row("Уровень", p.lvl, 106+gap*2.5)
        xp = p.xp
        row("Опыт", f"{xp.value} / {xp.limit}", 106+gap*3.5)
        bar = pg.Rect(x+18, 108+gap*4, 204, 12)
        pg.draw.rect(self.frame, (174, 174, 174), bar)
        filled = bar.copy()
        filled.width = round(bar.width * max(0, min(1, xp.value / max(1, xp.limit))))
        pg.draw.rect(self.frame, (69, 139, 66), filled)
        pg.draw.rect(self.frame, (95, 95, 95), bar, 1)

        entities = client.entities.values()
        players = sum(e.entity_type == "ClientEnemy" for e in entities)
        fruits = sum(e.entity_type == "ClientFruit" for e in entities)
        y = 138+gap*4
        if h >= 470:
            section("На карте", y)
            row("Игроков", players, y+44+gap//2)
            row("Фруктов", fruits, y+44+gap*1.5)
        if h >= 575:
            section("Камера", h-214)
            self.text("За игроком" if client.follow_player else "Свободная", x+18, h-152, self.bold)
            self.text("Смена режима: C" if client.follow_player else "Движение: W A S D",
                      x+18, h-125, self.small)

        pg.draw.line(self.frame, self.INK, (x, 60), (x, h-40), 2)
        pg.draw.rect(self.frame, self.INK, (0, h-40, w, 40))
        pos = p.position
        self.text(f"X: {int(pos.x // PLATE_SIZE)}     Z: {int(pos.z // PLATE_SIZE)}",
                  18, h-20, self.small, self.LIGHT)
        if w >= 440:
            mode = "за игроком" if client.follow_player else "свободная"
            self.text(f"Камера: {mode}", 170, h-20, self.small, self.LIGHT)
        self.text(f"{self.clock.get_fps():.0f} FPS", w-18, h-20, self.small, self.LIGHT, True)
        self.window.add_task_draw(1, (self.frame, (0, 0)))
