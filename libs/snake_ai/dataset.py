import json
from pathlib import Path

ACTIONS = ["up", "right", "left"]


def load(recordings: list[str], directory: Path) -> tuple[list[list[int]], list[int]]:
    X = []
    y = []
    for name in recordings:
        path = directory / name
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            frame = json.loads(line)
            grid = frame["grid"]
            if len(grid) != 441:
                raise ValueError(f"{name}: кол-во полей {len(grid)} != 441")
            X.append(grid)
            y.append(ACTIONS.index(frame["action"])) # 0 прямо, 1 право, 2 лево
    return X, y