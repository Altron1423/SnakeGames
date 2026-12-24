import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest

from tools.map_generator import map_generator as gen


def test_instructions_in_new_map_and_preview(tmp_path):
    book = tmp_path / "arena.xlsx"
    gen.new_map(book, 48, 32, 8)
    gen.preview_book(book, *gen.read_project(book))
    for path in (book, tmp_path / "arena_preview.xlsx"):
        with ZipFile(path) as src:
            sheets = gen.sheet_paths(src)
            assert list(sheets)[1] == "Общий"
            assert list(sheets)[-1] == "Инструкция"
            root = ET.fromstring(src.read(sheets["Инструкция"]))
            cells = {c.get("r"): gen.cell_value(c, []) for c in root.iterfind(".//{*}c")}
            assert cells["A1"] == "ИНСТРУКЦИЯ"
            assert "Preview.cmd" in cells["C9"]
            assert cells["A19"] == "Запуск и импорт карты"
            assert cells["A25"] == "Test_Layers.cmd"
            assert "фиолетовые" in cells["C6"] and "красные" in cells["C7"]
            assert "вес 5" in cells["C17"]
            palette = ET.fromstring(src.read(sheets["Палитра"]))
            by_ref = {c.get("r"): c for c in palette.iterfind(".//{*}c")}
            assert [gen.cell_value(by_ref[f"{col}21"], []) for col in "DEF"] == [
                "Общий", "growth (фиолетовые)", "fruits (красные)"]
            assert gen.cell_value(by_ref["E22"], []) == "Запрет фиолетовых"
            assert gen.cell_value(by_ref["F22"], []) == "Запрет красных"
            assert gen.cell_value(by_ref["D23"], []) == "Вес 1"
            for col in "EF":
                assert gen.cell_value(by_ref[col+"23"], []) == "Взять общий вес"
            for row, weight in enumerate((2, 5, 10), 24):
                assert by_ref[f"C{row}"].get("s") == by_ref[f"C{row-14}"].get("s")
                for col in "DEF":
                    assert gen.cell_value(by_ref[f"{col}{row}"], []).startswith(f"×{weight} ")
            for ref, text in (("D2", "сумма 18"), ("D3", "наследует"), ("D6", "5,56%"),
                              ("D10", "11,11%"), ("D11", "27,78%"), ("D12", "55,56%"),
                              ("D12", "в 10 раз"), ("D13", "5,56%")):
                cell, = palette.findall(f".//{{*}}c[@r='{ref}']")
                assert text in gen.cell_value(cell, [])


def test_inheritance_and_preview(tmp_path):
    book = tmp_path / "new.xlsx"
    gen.new_map(book, 37, 25)
    edited = tmp_path / "arena.xlsx"
    with ZipFile(book) as src:
        paths = gen.sheet_paths(src)
        parts = {}
        for title, values in [(gen.COMMON, {"B2": 5, "C2": 0, "A1": 10}),
                              ("growth", {"B2": 0, "C2": 1})]:
            xml = ET.fromstring(src.read(paths[title]))
            for ref, value in values.items():
                cell = xml.find(f".//{{*}}c[@r='{ref}']")
                ET.SubElement(cell, cell.tag[:-1]+"v").text = str(value)
            parts[paths[title]] = ET.tostring(xml)
        gen.copy_book(src, edited, parts)
    grid, settings, layers = gen.read_project(edited)
    assert layers["*"][0][0] == 0
    assert layers["fruits"][1][1:3] == [5, 0]
    assert layers["growth"][1][1:3] == [0, 1]
    gen.preview_book(edited, grid, settings, layers)
    assert gen.read_project(tmp_path / "arena_preview.xlsx") == (grid, settings, layers)


@pytest.mark.parametrize("gap", [False, True])
def test_concave_outline_and_layer_guides(tmp_path, gap):
    source = tmp_path / "source.xlsx"
    edited = tmp_path / "edited.xlsx"
    gen.new_map(source, 12, 10)
    with ZipFile(source) as src:
        paths = gen.sheet_paths(src)
        parts = {}
        terrain = ET.fromstring(src.read(paths["Карта"]))
        wall = terrain.find(".//{*}c[@r='A1']").get("s")
        start = terrain.find(".//{*}c[@r='F6']").get("s")
        # A recess opens to the right. Removing J5 connects the player to L5.
        changes = {
            "Карта": {"L5": "0", "K4": wall, "K6": wall, "J4": wall, "J6": wall,
                      "J5": "0" if gap else wall},
            "Общий": {"A1": wall, "B2": start},
            "growth": {"C2": wall, "F6": start},
            "fruits": {"C2": start, "A1": wall},
        }
        for title, styles in changes.items():
            root = ET.fromstring(src.read(paths[title]))
            for ref, style in styles.items():
                root.find(f".//{{*}}c[@r='{ref}']").set("s", style)
            if title == "Общий":
                cell = root.find(".//{*}c[@r='C2']")
                ET.SubElement(cell, cell.tag[:-1]+"v").text = "5"
            parts[paths[title]] = ET.tostring(root)
        gen.copy_book(src, edited, parts)
    if gap:
        with pytest.raises(ValueError, match="Карта!L5"):
            gen.read_project(edited)
        return
    grid, _, layers = gen.read_project(edited)
    assert grid[4][8:12] == [gen.FLOOR, gen.WALL, gen.WALL, gen.WALL]
    assert grid[5][5] == gen.SPAWN and grid[1][1] == gen.FLOOR
    for layer in layers.values():
        assert layer[1][1:3] == [1, 5]
        assert layer[4][10] == layer[5][5] == 0


def test_install_and_collision(tmp_path):
    book = tmp_path / "new.xlsx"
    gen.new_map(book, 37, 25)
    grid, settings, layers = gen.read_project(book)
    dest = tmp_path / "dop_assets"
    dest.mkdir()
    root = gen.import_map(grid, "arena", dest, settings, layers)
    assert root == dest / "map"
    block = root / "block/arena_block.json"
    contents = block.read_bytes()
    assert len(list((root / "chunk").glob("*.json"))) == 6
    for row in json.loads(contents)["data"]["form"]:
        for name in row:
            chunk = root / "chunk" / (name + ".json")
            assert set(json.loads(chunk.read_bytes())["data"]["fruit_weights"]) == {"*"}
    chunk.unlink()
    with pytest.raises(ValueError, match="Уже существует"):
        gen.import_map(grid, "arena", root, settings, layers)
    assert not chunk.exists() and block.read_bytes() == contents
    with pytest.raises(ValueError, match="Выберите"):
        gen.import_map(grid, "arena", tmp_path, settings, layers)


def test_legacy_template():
    grid, _, layers = gen.read_project(Path(gen.__file__).with_name("template.xlsx"))
    assert grid.chunk_size == 16
    assert "*" not in layers
    assert layers["growth"][4][6] == 5
    assert layers["fruits"][4][6] == 10


def edit_size(tmp_path, value):
    original = tmp_path / "new.xlsx"
    edited = tmp_path / "edited.xlsx"
    gen.new_map(original, 37, 25)
    with ZipFile(original) as src:
        part = gen.sheet_paths(src)["Настройки"]
        sheet = ET.fromstring(src.read(part))
        sheet.find(".//{*}c[@r='D3']/{*}v").text = value
        gen.copy_book(src, edited, {part: ET.tostring(sheet)})
    return edited


@pytest.mark.parametrize("value,size", [("8", 8), ("10", 10), ("", 16), ("64", 64)])
def test_chunk_size_from_excel(tmp_path, value, size):
    book = edit_size(tmp_path, value)
    grid, settings, layers = gen.read_project(book)
    assert grid.chunk_size == size
    nx, nz = (37+size-1)//size, (25+size-1)//size
    assert (len(grid[0]), len(grid)) == (nx*size, nz*size)
    assert grid[-1][-1] == gen.WALL
    gen.preview_book(book, grid, settings, layers)
    assert gen.read_project(tmp_path / "edited_preview.xlsx")[0].chunk_size == size
    dest = tmp_path / "dop_assets"
    dest.mkdir()
    root = gen.import_map(grid, "arena", dest, settings, layers)
    block = json.loads((root / "block/arena_block.json").read_bytes())["data"]
    assert block["size"] == f"<Size:{nx},{nz}>"
    assert len(list((root / "chunk").glob("*.json"))) == nx*nz
    for path in (root / "chunk").glob("*.json"):
        data = json.loads(path.read_bytes())["data"]
        assert data["size"] == f"<Size:{size},{size}>"
        for matrix in (data["map_plates"], data["height_map"], data["fruit_weights"]["*"]):
            assert len(matrix) == size and all(len(row) == size for row in matrix)


@pytest.mark.parametrize("value", ["0", "-1", "2.5", "65", "abc", "4"])
def test_invalid_or_too_small_chunk(tmp_path, value):
    with pytest.raises(ValueError, match="Настройки!D3"):
        gen.read_project(edit_size(tmp_path, value))


def test_import_checks_internal_ids_across_game_folders(tmp_path):
    folder = tmp_path / "src/data/map/block"
    folder.mkdir(parents=True)
    (folder / "other.json").write_text('{"data":{"name":"arena_block"}}')
    with pytest.raises(ValueError, match="arena_block"):
        gen.check_import_names(tmp_path / "dop_assets/map", [Path("block/arena_block.json")])
