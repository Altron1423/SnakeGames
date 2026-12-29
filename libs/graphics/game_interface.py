"""The camera occupies the full width between the two fixed HUD strips."""
import pygame as pg

from .theme import NAVY, BADGE, BLUE, EDGE, WHITE, MUTED, logo, text
from ..math import Size2
from ..save import PLATE_SIZE


class GameInterface:
    HEADER, FOOTER = 64, 48

    def __init__(self, window):
        self.window = window
        self.clock = window.manager.main_screen._application.clock
        self.map_title = None
        self.frame = None

    @property
    def surface_size(self):
        w, h = self.window.surface.get_size()
        return Size2(max(1, w), max(1, h - self.HEADER - self.FOOTER))

    def draw(self, client, field, data):
        w, h = self.window.surface.get_size()
        if not w or not h:
            return
        if self.frame is None or self.frame.get_size() != (w, h):
            self.frame = pg.Surface((w, h))
        frame = self.frame
        frame.fill(NAVY)
        frame.blit(field, (0, self.HEADER))

        if data.get("winer") is not None:
            # print(f"winer: {data['winer']=} {data['winer'][0]=} {data['winer'][0]=='!'=} ")
            if data["winer"][0] == '[' and data["winer"][-1] == ']':
                text_winer = "Ничья!"
            elif data["winer"][0] == '!':
                if data["winer"][1] == '[' and data["winer"][-1] == ']':
                    text_winer = "Результат турнира - ничья!"
                else:
                    text_winer = f"Победитель турнира {data["winer"][1:]}"
            else:
                text_winer = f"Победитель {data["winer"]}"
            text(frame, text_winer.replace(" ", ""), w//2,h//2, 59, "#000000", True, "center", w)
            text(frame, text_winer, w//2,h//2, 55, WHITE, True, "center", w)

        if data.get("status") == "menu":
            players = data.get("players", None)
            for i, player in enumerate(players):
                text(frame, player, 200, self.HEADER+30 + 30 *i, 20, "#FFFFFF", True, "midright", w // 2)


        pg.draw.line(frame, EDGE, (0, self.HEADER-1), (w, self.HEADER-1))
        pg.draw.line(frame, EDGE, (0, h-self.FOOTER), (w, h-self.FOOTER))

        if type(client.player) != str:
            player = client.player
            compact = w < 920
            x = 14 if compact else 24
            logo(frame, x, 15)
            name_width = min(136, max(44, w//6-55))
            text(frame, player.name, x+36, 31, 21, WHITE, True, width=name_width)
            x += 48 + name_width
            x += 93

            # The server owns the ProgressBar. Only read its current values.
            xp = player.xp
            length = max(0, min(192, w-x-16 if w < 600 else w//5))
            if length:
                if length >= 145:
                    text(frame, "Очки", x, 31, 18, MUTED, anchor="midright")
                text(frame, f"{xp.value}", x+length, 31, 18, WHITE, True,
                     "midright", length-48 if length >= 145 else length)

            entities = client.entities.values()
            players = sum(e.entity_type == "ClientEnemy" for e in entities)
            fruits = sum(e.entity_type == "ClientFruit" for e in entities)
            right = w-20
            if w >= 600:
                for label, count in (("Фрукты", fruits), ("Игроки", players)):
                    y = 44 if compact and label == "Фрукты" else 19 if compact else 31
                    text(frame, count, right, y, 18 if compact else 22, BLUE, True, "midright")
                    text(frame, label, right-48, y, 16, MUTED, anchor="midright")
                    if not compact:
                        right -= 136
                if compact:
                    right -= 122
            left = x + length + 12
            if right-left >= 90:
                text(frame, self.map_title or client.map_block.name, (left+right)//2, 31,
                     19, WHITE, True, "center", right-left)

            y = h-24
            mode = "Камера за игроком" if client.follow_player else "Свободная камера · WASD"
            if w < 680:
                mode = "За игроком" if client.follow_player else "Свободная"
            text(frame, mode, 62, y, 16, WHITE, True, width=w-252)
            pos = player.position
            if w >= 650:
                text(frame, f"X   {int(pos.x // PLATE_SIZE)}       Z   {int(pos.z // PLATE_SIZE)}",
                     w//2, y, 16, MUTED, anchor="center")
            if w >= 460:
                zoom_x = w-300 if w >= 880 else w-204
                text(frame, f"{client.camera.zoom_percent} %", zoom_x, y, 15, BLUE, True, "midright")
            if w >= 880:
                text(frame, f"{self.clock.get_fps():.0f} FPS", w-210, y, 15, MUTED, True, "midright")
        self.window.add_task_draw(1, (frame, (0, 0)))
