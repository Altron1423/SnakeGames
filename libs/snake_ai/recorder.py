import json
from datetime import datetime
from pathlib import Path

from ..math import Position2
from ..save.map_plate import PLATE_SIZE


GRID_SIZE = 15
GRID_RADIUS = GRID_SIZE // 2
CENTER_INDEX = GRID_RADIUS * GRID_SIZE + GRID_RADIUS

ACTION_FORWARD = "forward"
ACTION_RIGHT = "right"
ACTION_LEFT = "left"

WALL = "wall"
HEAD = "head"


class DatasetRecorder:
    """Пишет в JSONL пары: сетка 15x15 вокруг головы + поворот на следующем тике."""

    def __init__(self, directory: Path, prefix: str = "session") -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = self.directory / f"{prefix}_{stamp}.jsonl"
        self._file = self.path.open("w", encoding="utf-8")

        self.frames = 0
        self._pending = None
        self._prev_cell = None
        self._prev_heading = None

    def observe(self, map_block, position, entities, player_id=None) -> None:
        """position — act.position текущего тика, entities — состояние прошлого тика."""
        cell = self._cell(position)

        if self._prev_cell is None:
            self._prev_cell = cell
            return

        delta = (cell[0] - self._prev_cell[0], cell[1] - self._prev_cell[1])

        if delta == (0, 0):
            return

        if abs(delta[0]) + abs(delta[1]) != 1:
            self._prev_cell = cell
            self._prev_heading = None
            self._pending = None
            return

        if self._prev_heading is not None:
            grid = self._build_grid(
                map_block,
                self._prev_cell,
                self._prev_heading,
                entities,
                player_id,
            )
            if self._pending is not None:
                self._write_frame(self._prev_heading)
            self._pending = {"grid": grid, "heading": self._prev_heading}

        self._prev_cell = cell
        self._prev_heading = delta

    def close(self) -> None:
        if self._file.closed:
            return
        self._file.flush()
        self._file.close()

    def _write_frame(self, cur_heading) -> None:
        frame = {
            "grid": self._pending["grid"],
            "action": self._turn_label(self._pending["heading"], cur_heading),
        }
        self._file.write(json.dumps(frame, separators=(",", ":")) + "\n")
        self.frames += 1
        if self.frames % 30 == 0:
            self._file.flush()

    @staticmethod
    def _cell(position) -> tuple[int, int]:
        return int(position.x) // PLATE_SIZE, int(position.z) // PLATE_SIZE

    @staticmethod
    def _turn_label(prev: tuple[int, int], cur: tuple[int, int]) -> str:
        if cur == prev:
            return ACTION_FORWARD
        if cur == (-prev[1], prev[0]):
            return ACTION_RIGHT
        return ACTION_LEFT

    def _build_grid(self, map_block, center, heading, entities, player_id):
        up = heading
        right = (-heading[1], heading[0])

        tokens = {}
        for entity in entities:
            if player_id is not None and entity.id == player_id:
                continue
            tokens[self._cell(entity.position)] = entity.class_type

        grid = []
        for row in range(GRID_RADIUS, -GRID_RADIUS - 1, -1):
            for col in range(-GRID_RADIUS, GRID_RADIUS + 1):
                cx = center[0] + up[0] * row + right[0] * col
                cz = center[1] + up[1] * row + right[1] * col
                cell = (cx, cz)
                token = tokens.get(cell)
                if token is None:
                    token = self._terrain_token(map_block, cx, cz)
                grid.append(token)

        grid[CENTER_INDEX] = HEAD # тут делема. можно убить, но индексы поплывут
        return grid

    @staticmethod
    def _terrain_token(map_block, cx: int, cz: int) -> str:
        try:
            _, plate, _ = map_block.get_info_positon(
                abs_plate_position=Position2(cx, cz)
            )
        except Exception:
            return WALL
        if plate is None:
            return WALL
        return plate.name