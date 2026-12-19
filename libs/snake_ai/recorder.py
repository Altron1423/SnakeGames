import json
from datetime import datetime
from pathlib import Path


class DatasetRecorder:
    """Пишем в JSONL пары: матрицу в строку + итоговое действие. шляпу с вычислением и дтошками убрал, раз она теперь вынесена"""

    def __init__(self, directory: Path, prefix: str = "session") -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = self.directory / f"{prefix}_{stamp}.jsonl"
        self._file = self.path.open("w", encoding="utf-8")

        self.frames = 0

    def record(self, matrix, action) -> None:
        """matrix — 2D-список кодов клеток из AIWorker, action — дествие змейки(прямо или повороты)."""
        flat = [cell for row in matrix for cell in row]
        frame = {
            "grid": flat,
            "action": action,
        }
        self._file.write(json.dumps(frame, separators=(",", ":")) + "\n")
        self.frames += 1
        if self.frames % 30 == 0:
            self._file.flush()

    def close(self) -> None:
        if self._file.closed:
            return
        self._file.flush()
        self._file.close()