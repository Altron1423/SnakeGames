"""Install an Excel map as a named save without replacing the default world."""
import hashlib
import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from tools.map_generator.map_generator import SPAWN, import_map, read_project
from libs.dtos.save import CreateSaveWF_DTO
from libs.save.save_light import SaveLight


def map_info(path):
    marker = path / "custom_map.json"
    if marker.is_file():
        return json.loads(marker.read_text(encoding="utf-8"))
    return None


def install_map(book: Path, saves, assets: Path, *, multiplayer=False):
    from libs.file_works import SavesWF

    name = book.stem.strip()
    if book.suffix.lower() != ".xlsx" or not name or name.endswith(".") or Path(name).is_reserved():
        raise ValueError("Выберите карту с допустимым именем в формате .xlsx.")
    target = saves.path_saves / name
    if target.exists() or name in saves.get_saves_name():
        raise ValueError(f"Мир «{name}» уже существует. Выберите другое имя файла.")
    try:
        grid, settings, layers = read_project(book)
    except (BadZipFile, ParseError, KeyError, IndexError, StopIteration, TypeError) as exc:
        raise ValueError("Не удалось прочитать карту. Проверьте шаблон XLSX.") from exc

    slots = sum(row.count(SPAWN) for row in grid)
    if multiplayer and slots < 2:
        raise ValueError("Для сетевой игры нужны хотя бы две синие точки появления.")

    # Use a portable identifier for the network protocol, including for Cyrillic titles.
    key = "user_" + hashlib.sha256(book.read_bytes()).hexdigest()[:16]
    info = {"block": key + "_block", "slots": slots}
    assets.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=saves.path_saves) as tmp:
        SavesWF.create_save(CreateSaveWF_DTO(
            name=name, version=[0, 2, 0], last_open=datetime.now(),
            description="Пользовательская карта", path_to_save=Path(tmp)
        ))
        folder = Path(tmp) / name
        (folder / "custom_map.json").write_text(json.dumps(info), encoding="utf-8")
        if not (assets / "map/block" / (info["block"] + ".json")).exists():
            import_map(grid, key, assets, settings, layers)
        folder.rename(target)
    save = SaveLight(target)
    save.fast_load()
    saves.saves.append(save)
    return name
