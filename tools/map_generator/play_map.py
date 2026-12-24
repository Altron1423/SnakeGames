"""Запуск карты Excel в отдельном временном мире SnakeGames-dev."""
import json
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
GAME = HERE.parents[1]
if not (GAME / "SNAIK_START.py").is_file():
    GAME = GAME / "SnakeGames-dev"


def prepare(book, root):
    from map_generator import read_project, export

    grid, settings, layers = read_project(book)
    # Боты остаются в проекте. Модуль policies находит их независимо от рабочей папки.
    for folder in ("src", "dop_assets"):
        shutil.copytree(GAME / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
    for folder in ("saves", "logs"):
        (root / folder).mkdir()
    export(grid, "excel", root / "export", settings, layers)
    maps = root / "src/data/map"
    for chunk in (root / "export/chunk").glob("*.json"):
        shutil.copy(chunk, maps / "chunk")
    block = json.loads((root / "export/block/excel_block.json").read_text(encoding="utf-8"))
    block["data"]["name"] = "start_test_block"
    (maps / "block/start_test.json").write_text(json.dumps(block), encoding="utf-8")


def play(book):
    sys.path.insert(0, str(GAME))
    import SNAIK_START as game
    from libs import CreateSavesDTO
    from libs.game.entitys.fruit import BONUS_TEXTURE_MAP, BONUS_SCORE_MAP
    config = json.loads(Path("src/data/map/block/start_test.json").read_text(encoding="utf-8"))
    for kind, rule in (config["data"].get("fruit_settings") or {}).items():
        if rule["enabled"] and (kind not in BONUS_TEXTURE_MAP or kind not in BONUS_SCORE_MAP):
            sys.exit(f"Игра не поддерживает тип {kind}. Отключите его в настройках.")

    # Ограничиваем соединение этим компьютером и используем свободный порт.
    class LocalServer(game.ServerConnector):
        def start_server(self):
            self.LOCALHOST = "127.0.0.1"
            self.server_port = 0
            super().start_server()

    game.ServerConnector = LocalServer
    app = game.App()
    app.save_manager.create_saves(CreateSavesDTO(name="Excel", version=[0, 1, 0]))
    app.open_single_game()
    app.save_selected = "Excel"
    app.start_server_game()
    if hasattr(app.client_game, "interface"):
        app.client_game.interface.map_title = book.stem
    game.pg.display.set_caption(f"SnakeGames | {book.name}")
    return app


def show_overlap(app):
    """Демонстрация пересечения G4:H6 на стандартном шаблоне."""
    from libs.game.entitys.fruit import Fruit
    block = app.server_game.map_block
    if not block.fruit_settings:
        return
    for entity in list(block.enemies):
        if entity.entity_type == "Fruit":
            entity.dead()
    # Только первые два фрукта ограничиваем выбранными клетками.
    chunks = [c for row in block.form for c in row]
    original = [c.fruit_weights for c in chunks]
    try:
        for chunk in chunks:
            chunk.fruit_weights = {}
        for kind, x in (("growth", 6), ("fruits", 7)):
            cx, local_x = divmod(x, block.size_chunk.x)
            cz, local_z = divmod(4, block.size_chunk.z)
            if cz >= block.size.z or cx >= block.size.x:
                raise ValueError("Для демо нужны клетки G5 и H5.")
            index = cz * block.size.x + cx
            weights = [[0]*block.size_chunk.x for _ in range(block.size_chunk.z)]
            layer = original[index].get(kind, original[index].get("*"))
            if layer is None or not layer[local_z][local_x]:
                raise ValueError(f"Демо требует доступную зону {kind} на G5:H5.")
            weights[local_z][local_x] = layer[local_z][local_x]
            chunks[index].fruit_weights[kind] = weights
            if not block.add_fruit(Fruit(kind)):
                raise ValueError(f"Демо требует доступную зону {kind} на G5:H5.")
    finally:
        for chunk, weights in zip(chunks, original):
            chunk.fruit_weights = weights


def main():
    sys.dont_write_bytecode = True
    if len(sys.argv) > 1:
        book = Path(sys.argv[1]).resolve()
    else:
        from tkinter.filedialog import askopenfilename
        selected = askopenfilename(initialdir=HERE, title="Выберите карту SnakeGames",
                                  filetypes=[("Excel", "*.xlsx")])
        if not selected:
            return
        book = Path(selected)
    previous = Path.cwd()
    with TemporaryDirectory(prefix="SnakeMap-") as tmp:
        try:
            try:
                prepare(book, Path(tmp))
            except (ValueError, OSError) as exc:
                sys.exit(f"Ошибка карты: {exc}")
            os.chdir(tmp)
            app = play(book)
            if "--demo" in sys.argv[2:]:
                show_overlap(app)
            app.run()
        finally:
            os.chdir(previous)


if __name__ == "__main__":
    main()
