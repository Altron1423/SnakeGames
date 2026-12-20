"""Экспорт заливки Excel в карты SnakeGames. Python 3.10+, без зависимостей."""
import argparse
import json
import re
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.dom import minidom
from zipfile import ZipFile, BadZipFile

DEFAULT_CHUNK = 16
MAX_CHUNK = 64
# start_test_dim is 10x10 chunks. The start block begins at (2, 3).
BLOCK_WIDTH, BLOCK_HEIGHT = 8, 7
COMMON = "Общий"
FLOOR, WALL, SPAWN = 1, 2, 3
PLATES = {FLOOR: "test_plate1", WALL: "test_plate2", SPAWN: "test_spawn"}
GREEN, ORANGE, RED, YELLOW = 4, 5, 6, 7
WEIGHTS = {FLOOR: 1, WALL: 0, SPAWN: 0, GREEN: 5, ORANGE: 10, RED: 0, YELLOW: 2}
COLORS = {"FFFF00": YELLOW, "00B050": GREEN, "00FF00": GREEN, "FFC000": ORANGE, "FF0000": RED,
          "FFFFFF": FLOOR, "000000": WALL, "0070C0": SPAWN,
          "0000FF": SPAWN, "00B0F0": SPAWN, "0080FF": SPAWN}


def address(x, z):
    letters = ""
    while x >= 0:
        letters = chr(65 + x % 26) + letters
        x = x // 26 - 1
    return letters + str(z + 1)


def tile(fill, ref):
    pattern = fill.find("{*}patternFill")
    if pattern is not None and pattern.get("patternType", "none") == "none":
        return FLOOR
    if pattern is None or pattern.get("patternType") != "solid":
        raise ValueError(f"{ref} - нужна сплошная заливка без узора.")
    color = pattern.find("{*}fgColor")
    if color is None or float(color.get("tint", 0)):
        raise ValueError(f"{ref} - выберите цвет по коду с листа [Палитра].")
    rgb = color.get("rgb", "")[-6:].upper()
    if "theme" in color.attrib:
        rgb = {"0": "FFFFFF", "1": "000000"}.get(color.get("theme"))
    if "indexed" in color.attrib:
        rgb = {"0": "000000", "8": "000000", "1": "FFFFFF", "9": "FFFFFF",
               "4": "0000FF", "12": "0000FF"}.get(color.get("indexed"))
    if rgb not in COLORS:
        raise ValueError(f"{ref} - неизвестная заливка {rgb or color.attrib}. "
                         "Выберите цвет по коду с листа [Палитра].")
    return COLORS[rgb]


def sheet_paths(book):
    links = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
    paths = {r.attrib["Id"]: r.attrib["Target"] for r in links}
    sheets = {}
    for sheet in ET.fromstring(book.read("xl/workbook.xml")).iterfind(".//{*}sheet"):
        target = paths[next(v for k, v in sheet.items() if k.endswith("}id"))]
        sheets[sheet.get("name")] = target[1:] if target.startswith("/") else "xl/" + target
    return sheets


def cell_value(cell, strings):
    if cell.find("{*}f") is not None:
        raise ValueError(f"{cell.get('r')} - замените формулу значением.")
    if cell.get("t") == "inlineStr":
        return "".join(cell.itertext()).strip()
    value = cell.findtext("{*}v", "")
    return (strings[int(value)] if cell.get("t") == "s" else value).strip()


def number(value, where):
    try:
        n = float(value.replace(",", "."))
    except ValueError:
        raise ValueError(f"{where} - требуется число.") from None
    if not 0 <= n <= 1_000_000:
        raise ValueError(f"{where} - укажите значение от 0 до 1000000.")
    return int(n) if n.is_integer() else n


class MapGrid(list):
    """Keep the chosen tile count with the padded grid through export and import."""
    def __init__(self, rows, chunk_size):
        super().__init__(rows)
        self.chunk_size = chunk_size


def check_size(width, height, size):
    if type(size) is not int or not 1 <= size <= MAX_CHUNK:
        raise ValueError(f"Настройки!D3 — целое число от 1 до {MAX_CHUNK}.")
    if width < 6 or height < 3:
        raise ValueError("Минимальный размер карты 6 × 3.")
    max_w, max_h = BLOCK_WIDTH * size, BLOCK_HEIGHT * size
    if width > max_w or height > max_h:
        required = max((width + BLOCK_WIDTH - 1) // BLOCK_WIDTH,
                       (height + BLOCK_HEIGHT - 1) // BLOCK_HEIGHT)
        hint = (f"Укажите в Настройки!D3 не меньше {required}."
                if required <= MAX_CHUNK else "Уменьшите карту.")
        raise ValueError(f"Для чанка {size} × {size} предел {max_w} × {max_h}. "
                         f"Карта {width} × {height}. {hint}")


def read_chunk_size(book, paths):
    if "Настройки" not in paths:
        return DEFAULT_CHUNK
    sheet = ET.fromstring(book.read(paths["Настройки"]))
    cell = sheet.find(".//{*}c[@r='D3']")
    if cell is None:
        return DEFAULT_CHUNK
    strings = []
    if cell.get("t") == "s":
        strings = ["".join(si.itertext()) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]
    if cell.get("t") in ("b", "e", "d") or cell.find("{*}f") is not None:
        raise ValueError("Настройки!D3 — введите размер чанка числом.")
    value = cell_value(cell, strings)
    return number(value, "Настройки!D3") if value else DEFAULT_CHUNK


def read_layers(path, grid, width, height):
    """Read type settings and aligned weights. Legacy books have no settings."""
    with ZipFile(path) as book:
        paths = sheet_paths(book)
        if "Настройки" not in paths:
            if COMMON in paths or "growth" in paths or "fruits" in paths:
                raise ValueError("Для слоёв нужен лист Настройки.")
            return None, {}
        styles = ET.fromstring(book.read("xl/styles.xml"))
        fills, formats = styles.find("{*}fills"), styles.find("{*}cellXfs")
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ["".join(si.itertext()) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        settings, layers = {}, {}
        data = ET.fromstring(book.read(paths["Настройки"]))
        for row in data.iterfind(".//{*}row"):
            i = int(row.get("r"))
            if i < 6:
                continue
            values = {c.get("r"): cell_value(c, strings) for c in row.findall("{*}c")}
            kind, label, weight, limit, enabled = [values.get(f"{col}{i}", "") for col in "BCDEF"]
            if not any((kind, label, weight, limit, enabled)):
                continue
            if not re.fullmatch("[a-z][a-z0-9_]{0,30}", kind) or kind in settings:
                raise ValueError(f"Настройки!B{i} - нужен уникальный ID латиницей.")
            if kind not in paths and COMMON not in paths:
                raise ValueError(f"Настройки!B{i} - нет листа {kind}.")
            limit = number(limit, f"Настройки!E{i}")
            if not isinstance(limit, int) or enabled.lower() not in ("да", "нет"):
                raise ValueError(f"Настройки, строка {i} - целый лимит и Да или Нет.")
            settings[kind] = dict(name=label or kind, weight=number(weight, f"Настройки!D{i}"),
                                  limit=limit, enabled=enabled.lower() == "да")
        if not settings:
            raise ValueError("Заполните настройки начиная со строки 6.")
        base = [[int(c == FLOOR) for c in line] for line in grid]
        for kind in ([COMMON] if COMMON in paths else []) + list(settings):
            if kind not in paths:
                layers[kind] = base
                continue
            xml = ET.fromstring(book.read(paths[kind]))
            if any(xml.find(".//{*}"+tag) is not None for tag in ("mergeCell", "conditionalFormatting")):
                raise ValueError(f"{kind} - уберите объединения и условное форматирование.")
            layer = [row[:] for row in base]
            for cell in xml.iterfind(".//{*}c"):
                ref = cell.get("r")
                value = cell_value(cell, strings)
                style = formats[int(cell.get("s", 0))]
                fill = fills[int(style.get("fillId", 0))]
                if value:
                    n = number(value, f"{kind}!{ref}")
                else:
                    code = tile(fill, f"{kind}!{ref}")
                    # Copied walls and starts are visual guides, like an unfilled cell.
                    if code in (FLOOR, WALL, SPAWN):
                        continue
                    n = WEIGHTS[code]
                x, z = coordinates(ref)
                if z >= height or x >= width:
                    if value or n != 1:
                        raise ValueError(f"{kind}!{ref} - ячейка за границей карты.")
                elif grid[z][x] == FLOOR:
                    layer[z][x] = n
            if kind == COMMON:
                base = layer
                layers["*"] = base
            else:
                layers[kind] = layer
        return settings, layers


def coordinates(ref):
    x = 0
    for letter in ref.rstrip("0123456789"):
        x = x * 26 + ord(letter) - 64
    return x - 1, int(ref.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")) - 1


def read_project(path):
    grid, width, height = read_map(path, dimensions=True)
    settings, layers = read_layers(path, grid, width, height)
    return grid, settings, layers


def reachable_cells(cells, width, height, seeds):
    """Follow the same four directions as a snake, staying inside the sheet bounds."""
    seen = {p for p in seeds if cells.get(p) != WALL}
    stack = list(seen)
    while stack:
        x, z = stack.pop()
        for nx, nz in ((x+1, z), (x-1, z), (x, z+1), (x, z-1)):
            if not (0 <= nx < width and 0 <= nz < height):
                continue
            p = (nx, nz)
            if p not in seen and cells.get(p) != WALL:
                seen.add(p)
                stack.append(p)
    return seen


def read_map(path, dimensions=False):
    # XLSX - архив XML. Номер стиля ячейки указывает на запись с номером заливки.
    with ZipFile(path) as book:
        paths = sheet_paths(book)
        if "Карта" not in paths:
            raise ValueError("Нет листа Карта.")
        size = read_chunk_size(book, paths)
        xml = ET.fromstring(book.read(paths["Карта"]))
        styles = ET.fromstring(book.read("xl/styles.xml"))
    fills = styles.find("{*}fills")
    formats = styles.find("{*}cellXfs")
    if xml.find(".//{*}mergeCell") is not None or xml.find(".//{*}conditionalFormatting") is not None:
        raise ValueError("Уберите объединение ячеек и условное форматирование на листе [Карта].")
    cells = {}
    for cell in xml.iterfind(".//{*}c"):
        ref = cell.attrib["r"]
        if len(cell):
            raise ValueError(f"{ref} - удалите содержимое ячейки, оставьте только заливку.")
        style = formats[int(cell.get("s", 0))]
        code = tile(fills[int(style.get("fillId", 0))], ref)
        if code == FLOOR:
            continue
        if "Настройки" in paths and code not in PLATES:
            raise ValueError(f"Карта!{ref} - задайте множитель на листе фрукта.")
        cells[coordinates(ref)] = code
    if SPAWN not in cells.values():
        raise ValueError("Добавьте хотя бы одну синюю точку появления.")
    width = max(x for x, z in cells) + 1
    height = max(z for x, z in cells) + 1
    check_size(width, height, size)
    starts = [p for p, code in cells.items() if code == SPAWN]
    visited = reachable_cells(cells, width, height, starts)
    edge = [(x, z) for x in range(width) for z in (0, height-1)]
    edge.extend((x, z) for z in range(1, height-1) for x in (0, width-1))
    for x, z in edge:
        if (x, z) in visited:
            raise ValueError(f"Карта!{address(x,z)} — от старта есть выход за край поля. "
                             "Замкните внешний контур чёрной стеной.")
    for x, z in starts:
        # При старте голова смотрит вправо, два сегмента находятся слева.
        if x < 3 or any(cells.get((x-i, z)) in (WALL, SPAWN) for i in (1, 2)):
            raise ValueError(f"{address(x,z)} - оставьте две клетки пола слева для хвоста.")
        if cells.get((x+1, z)) in (WALL, SPAWN):
            raise ValueError(f"{address(x,z)} - освободите клетку справа для первого шага.")

    # Outside the outline, even deep recesses are solid. Keep enclosed rooms intact.
    for p in reachable_cells(cells, width, height, edge):
        cells[p] = WALL
    # Изолированные карманы без старта не должны накапливать фрукты.
    for z in range(height):
        for x in range(width):
            if (x,z) not in visited and cells.get((x,z)) != WALL:
                cells[x,z] = RED
    if not any(WEIGHTS[cells.get(p, FLOOR)] for p in visited):
        print("Внимание! На карте нет доступных клеток для фруктов.")
    # Дополнение справа и снизу сохраняет исходные координаты.
    w, h = width + (-width % size), height + (-height % size)
    if (w, h) != (width, height):
        print(f"Поле {width}x{height} дополнено стенами до {w}x{h}.")
    grid = MapGrid(([cells.get((x,z), FLOOR) if x < width and z < height else WALL
                     for x in range(w)] for z in range(h)), size)
    return (grid, width, height) if dimensions else grid


def export(grid, name, folder, settings=None, layers=None):
    size = grid.chunk_size
    folder.mkdir(parents=True)
    (folder / "chunk").mkdir()
    (folder / "block").mkdir()

    def save(kind, data):
        file = folder / kind / (data["name"] + ".json")
        with file.open("x", encoding="utf-8") as stream:
            json.dump({"type": "map_" + kind, "data": data}, stream, ensure_ascii=False)

    form = []
    for z in range(0, len(grid), size):
        row = []
        for x in range(0, len(grid[0]), size):
            chunk = f"{name}_chunk_{x//size}_{z//size}"
            row.append(chunk)
            codes = [line[x:x+size] for line in grid[z:z+size]]
            weights = [[WEIGHTS[c] for c in line] for line in codes]
            if settings is not None:
                weights = {kind: [line[x:x+size] for line in layer[z:z+size]]
                           for kind, layer in layers.items()}
                if "*" in weights:
                    weights = {kind: matrix for kind, matrix in weights.items()
                               if kind == "*" or matrix != weights["*"]}
            plates = [[c if c in PLATES else FLOOR for c in line] for line in codes]
            heights = [[150 if c == WALL else 100 for c in line] for line in plates]
            save("chunk", {"name": chunk, "size": f"<Size:{size},{size}>",
                           "plates": PLATES, "map_plates": plates, "height_map": heights,
                           "fruit_weights": weights})
        form.append(row)
    save("block", {"name": name + "_block", "size": f"<Size:{len(form[0])},{len(form)}>",
                   "form": form, "fruit_settings": settings})


def grid_xml(root, width, height, style_for):
    """Build a rectangular sheet from the template's existing cell styles."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    # Excel stores sheet-specific revision IDs and namespace hints on the root.
    root.attrib.clear()
    dimension = root.find(ns+"dimension")
    if dimension is not None:
        dimension.set("ref", "A1:" + address(width-1, height-1))
    cols = root.find(ns+"cols")
    cols.clear()
    ET.SubElement(cols, ns+"col", min="1", max=str(width), width="2.5", customWidth="1")
    data = root.find(ns+"sheetData")
    data.clear()
    for z in range(height):
        row = ET.SubElement(data, ns+"row", r=str(z+1), ht="15", customHeight="1")
        for x in range(width):
            ET.SubElement(row, ns+"c", r=address(x,z), s=style_for(x, z))
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def output_styles(src):
    """Add fills only to the generated copy, preserving Excel namespace declarations."""
    doc = minidom.parseString(src.read("xl/styles.xml"))
    ns = doc.documentElement.namespaceURI
    prefix = (doc.documentElement.prefix + ":") if doc.documentElement.prefix else ""
    fills = doc.getElementsByTagNameNS(ns, "fills")[0]
    formats = doc.getElementsByTagNameNS(ns, "cellXfs")[0]

    def append(parent, tag, **attrs):
        node = doc.createElementNS(ns, prefix + tag)
        for key, value in attrs.items():
            node.setAttribute(key, value)
        parent.appendChild(node)
        return node

    palette = {}
    for key, rgb in dict(wall="000000", spawn="0070C0", growth="71C999",
                         fruits="FFBD65", overlap="9762CF", blocked="CFD6DC").items():
        fill_id = fills.getAttribute("count")
        palette[key] = formats.getAttribute("count")
        pattern = append(append(fills, "fill"), "patternFill", patternType="solid")
        append(pattern, "fgColor", rgb="FF"+rgb)
        append(formats, "xf", numFmtId="0", fontId="0", borderId="0",
               fillId=fill_id, xfId="0", applyFill="1")
        fills.setAttribute("count", str(int(fill_id)+1))
        formats.setAttribute("count", str(int(palette[key])+1))
    return palette, doc.toxml(encoding="utf-8")


def copy_book(src, path, replacements):
    with ZipFile(path, "x") as dest:
        for part in src.infolist():
            content = replacements.get(part.filename)
            dest.writestr(part, src.read(part) if content is None else content)
        for part in replacements.keys() - set(src.namelist()):
            dest.writestr(part, replacements[part])


def instruction_sheet():
    """Keep the text in columns A and C, as in the author's test_map1."""
    rows = {
        1: ("ИНСТРУКЦИЯ",),
        2: ("Листы и их назначение",),
        3: ("Лист", "Что здесь делать"),
        4: ("Карта", "Замкните чёрной стеной контур любой формы. Внутри поставьте синие старты. Снаружи оставьте пусто."),
        5: ("Общий", "Задайте веса клеток для всех фруктов. Пустая клетка имеет вес 1."),
        6: ("growth", "Только фиолетовые фрукты. Заливка или число заменяет общий вес в той же клетке."),
        7: ("fruits", "Только красные фрукты. Заливка или число заменяет общий вес в той же клетке."),
        9: ("Предпросмотр", "Запустите Preview.cmd, чтобы увидеть зоны появления фруктов и их пересечения."),
        10: ("Настройки", "Укажите сторону чанка в D3, вес выбора каждого типа фрукта и его лимит."),
        11: ("Ориентиры", "На слоях фруктов можно копировать стены и старты. Игра берёт их только с листа «Карта»."),
        12: ("Палитра", "Сверьте образцы цветов и таблицу «Как действует заливка на каждом слое»."),
        14: ("Как совместить слои", "Лист определяет тип фрукта, а заливка задаёт вес клетки. Веса не перемножаются."),
        15: ("Без исключений", "Оставьте growth и fruits пустыми. Оба типа используют веса с листа «Общий»."),
        16: ("Пример для F5", "На листе «Общий» закрасьте F5 зелёным. На growth закрасьте F5 красным, на fruits оставьте пустой."),
        17: ("Результат", "В F5 фиолетовый фрукт запрещён, а красный получает вес 5, если клетка свободна."),
        19: ("Запуск и импорт карты",),
        20: ("New.cmd", "Создаёт шаблон новой карты"),
        21: ("Preview.cmd", "Генерирует лист «Предпросмотр» в копии книги"),
        22: ("Play.cmd", "Запускает карту в игре"),
        23: ("Import.cmd", "Импортирует выбранную карту в выбранную папку"),
        24: ("Test_UI.cmd", "Проверка интерфейса"),
        25: ("Test_Layers.cmd", "Проверка пересечения фруктовых зон"),
    }
    sheet = ET.Element("worksheet", xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main")
    cols = ET.SubElement(sheet, "cols")
    for i, width in enumerate((26, 3, 112), 1):
        ET.SubElement(cols, "col", min=str(i), max=str(i), width=str(width), customWidth="1")
    data = ET.SubElement(sheet, "sheetData")
    for index, values in rows.items():
        row = ET.SubElement(data, "row", r=str(index))
        for column, text in zip("AC", values):
            cell = ET.SubElement(row, "c", r=f"{column}{index}", t="inlineStr")
            ET.SubElement(ET.SubElement(cell, "is"), "t").text = text
    return ET.tostring(sheet, encoding="utf-8", xml_declaration=True)


def add_sheet(src, replacements, title, key, content, *, index=None):
    """Register a worksheet, preserving previously added sheets in this book."""
    files = ("xl/workbook.xml", "xl/_rels/workbook.xml.rels", "[Content_Types].xml")
    book, links, types = [minidom.parseString(replacements.get(f) or src.read(f)) for f in files]
    target = f"worksheets/{key}.xml"
    rel_id = f"rId{key.capitalize()}"
    sheets = book.getElementsByTagName("sheet")
    sheet = sheets[-1].cloneNode(False)
    sheet.setAttribute("name", title)
    sheet.setAttribute("sheetId", str(max(int(s.getAttribute("sheetId")) for s in sheets)+1))
    sheet.setAttribute("r:id", rel_id)
    sheets[0].parentNode.insertBefore(sheet, sheets[index] if index is not None else None)
    rel = links.createElement("Relationship")
    rel.setAttribute("Id", rel_id)
    rel.setAttribute("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet")
    rel.setAttribute("Target", target)
    links.documentElement.appendChild(rel)
    override = types.createElement("Override")
    override.setAttribute("PartName", f"/xl/{target}")
    override.setAttribute("ContentType", "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml")
    types.documentElement.appendChild(override)
    for file, doc in zip(files, (book, links, types)):
        replacements[file] = doc.toxml(encoding="utf-8")
    replacements[f"xl/{target}"] = content


def chunk_settings(content, size):
    """Write the editable setting without rebuilding the Excel style table."""
    doc = minidom.parseString(content)
    ns = doc.documentElement.namespaceURI
    row = next(r for r in doc.getElementsByTagNameNS(ns, "row") if r.getAttribute("r") == "3")
    prefix = row.prefix + ":" if row.prefix else ""

    def append(parent, tag):
        node = doc.createElementNS(ns, prefix + tag)
        parent.appendChild(node)
        return node

    for cell in list(row.getElementsByTagNameNS(ns, "c")):
        if cell.getAttribute("r") in ("C3", "D3", "E3"):
            row.removeChild(cell)
    for ref, text in (("C3", "Сторона чанка"), ("D3", size), ("E3", f"От 1 до {MAX_CHUNK} клеток")):
        cell = append(row, "c")
        cell.setAttribute("r", ref)
        if isinstance(text, int):
            node = append(cell, "v")
        else:
            cell.setAttribute("t", "inlineStr")
            node = append(append(cell, "is"), "t")
        node.appendChild(doc.createTextNode(str(text)))
    return doc.toxml(encoding="utf-8")


def palette_sheet(content):
    """Reuse the template's actual fill styles and keep the sample addresses stable."""
    source = ET.fromstring(content)
    samples = {c.get("r"): c.get("s") for c in source.iterfind(".//{*}c") if c.get("s")}
    sheet = ET.Element("worksheet", xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main")
    cols = ET.SubElement(sheet, "cols")
    for i, width in enumerate((3, 26, 10, 30, 30, 30), 1):
        ET.SubElement(cols, "col", min=str(i), max=str(i), width=str(width), customWidth="1")
    data = ET.SubElement(sheet, "sheetData")

    def line(index, label, *values, sample=None):
        row = ET.SubElement(data, "row", r=str(index))
        for col, text in zip("BCDEF", (label, None, *values)):
            if col == "C" and sample:
                ET.SubElement(row, "c", r=f"C{index}", s=samples[sample])
            elif text is not None:
                cell = ET.SubElement(row, "c", r=f"{col}{index}", t="inlineStr")
                ET.SubElement(ET.SubElement(cell, "is"), "t").text = text

    line(2, "ПАЛИТРА", "Проценты даны для пяти свободных клеток с весами 0, 1, 2, 5 и 10 (сумма 18).")
    line(3, "Как читать цвета", "На growth и fruits пустая клетка наследует вес с листа «Общий».")
    line(5, "1. Игровое поле", "Стены и старты задаёт «Карта». На слоях фруктов их цвета служат ориентирами.")
    line(6, "Пол", "Без заливки или белый #FFFFFF. На общем слое это вес 1 (в примере 5,56%).")
    line(7, "Стена", "Чёрный #000000. Замкните внешний контур.", sample="C7")
    line(8, "Старт змейки", "Синий #0070C0. Оставьте две клетки слева и одну справа.", sample="C8")
    line(9, "2. Веса фруктов", "Красный #FF0000. Вес 0 запрещает появление на выбранном слое.", sample="C9")
    line(10, "Вес 2", "Жёлтый #FFFF00. В 2 раза чаще, чем при весе 1 (11,11%).", sample="C10")
    line(11, "Вес 5", "Зелёный #00B050. В 5 раз чаще, чем при весе 1 (27,78%).", sample="C11")
    line(12, "Вес 10", "Оранжевый #FFC000. В примере в 10 раз чаще, чем при весе 1 (55,56%).", sample="C12")
    line(13, "Точный вес", "Число заменяет вес заливки. Введите 1 для обычного веса (в примере 5,56%).")
    line(14, "3. Предпросмотр", "Эти цвета создаёт Preview.cmd. Их не нужно наносить на слои.")
    line(15, "growth", "Может появиться только фиолетовый фрукт.", sample="C15")
    line(16, "fruits", "Может появиться только красный фрукт.", sample="C16")
    line(17, "Пересечение", "Клетка подходит сразу нескольким типам.", sample="C17")
    line(18, "Нет фруктов", "Зона закрыта или нет доступных типов.", sample="C18")

    line(20, "Как действует заливка на каждом слое")
    line(21, "Заливка", "Общий", "growth (фиолетовые)", "fruits (красные)")
    line(22, "Красная", "Запрет для всех", "Запрет фиолетовых", "Запрет красных", sample="C9")
    line(23, "Без заливки / белая", "Вес 1", "Взять общий вес", "Взять общий вес")
    for i, (colour, weight) in enumerate((("Жёлтая", 2), ("Зелёная", 5), ("Оранжевая", 10)), 24):
        line(i, colour, f"×{weight} для всех", f"×{weight} для фиолетовых", f"×{weight} для красных",
             sample=f"C{i-14}")
    line(28, "1. Нарисуйте поле", "На листе «Карта» оставьте только пол, стены и старты.")
    line(29, "2. Задайте зоны", "На листе «Общий» задайте веса, а на growth и fruits укажите исключения.")
    line(30, "3. Сохраните книгу", "Перетащите её на Preview.cmd для просмотра или на Play.cmd для игры.")
    return ET.tostring(sheet, encoding="utf-8", xml_declaration=True)


def new_map(path, width, height, chunk_size=DEFAULT_CHUNK):
    check_size(width, height, chunk_size)
    if path.suffix.lower() != ".xlsx":
        raise ValueError("Укажите имя нового файла с расширением .xlsx.")
    with ZipFile(Path(__file__).with_name("template.xlsx")) as src:
        paths = sheet_paths(src)
        styles, style_xml = output_styles(src)
        start = (max(3, (width-1)//2), height//2)
        def terrain(x, z):
            if x in (0, width-1) or z in (0, height-1):
                return styles["wall"]
            return styles["spawn"] if (x,z) == start else "0"

        def combined(x, z):
            style = terrain(x, z)
            return styles["overlap"] if style == "0" else style

        replacements = {"xl/styles.xml": style_xml}
        part = paths["Настройки"]
        replacements[part] = chunk_settings(src.read(part), chunk_size)
        part = paths["Палитра"]
        replacements[part] = palette_sheet(src.read(part))
        for title, part in paths.items():
            if title in ("Настройки", "Палитра", "Инструкция"):
                continue
            paint = {"Карта": terrain, "Предпросмотр": combined}.get(title, lambda x,z: "0")
            replacements[part] = grid_xml(ET.fromstring(src.read(part)), width, height, paint)
        if COMMON not in paths:
            add_sheet(src, replacements, COMMON, "common", replacements[paths["growth"]], index=1)
        if "Инструкция" not in paths:
            add_sheet(src, replacements, "Инструкция", "instructions", instruction_sheet())
        copy_book(src, path, replacements)


def preview_book(path, grid, settings, layers):
    if settings is None:
        raise ValueError("Для совмещения слоёв используйте новый шаблон.")
    with ZipFile(path) as src:
        paths = sheet_paths(src)
        if "Предпросмотр" not in paths or "Палитра" not in paths:
            raise ValueError("Для просмотра нужны листы Предпросмотр и Палитра.")
        palette, style_xml = output_styles(src)
        active = [k for k, rule in settings.items()
                  if rule["enabled"] and rule["weight"] and rule["limit"]]
        def paint(x, z):
            if grid[z][x] == WALL:
                return palette["wall"]
            if grid[z][x] == SPAWN:
                return palette["spawn"]
            types = [k for k in active if layers[k][z][x] > 0]
            if not types:
                return palette["blocked"]
            if len(types) > 1:
                return palette["overlap"]
            return palette["fruits" if types[0] == "fruits" else "growth"]

        _, width, height = read_map(path, dimensions=True)
        with ZipFile(Path(__file__).with_name("template.xlsx")) as base:
            root = ET.fromstring(base.read(sheet_paths(base)["Предпросмотр"]))
        part = paths["Предпросмотр"]
        output = path.with_name(path.stem + "_preview.xlsx")
        i = 1
        while output.exists():
            i += 1
            output = path.with_name(f"{path.stem}_preview_{i}.xlsx")
        copy_book(src, output, {"xl/styles.xml": style_xml, part: grid_xml(root, width, height, paint)})
        print(f"Откройте лист Предпросмотр в {output}")


def check_import_names(root, files):
    # The game loads src/data first, then dop_assets, keyed by data.name.
    roots = [root]
    if root.parent.name.lower() == "dop_assets":
        roots.append(root.parent.parent / "src/data/map")
    elif root.parent.name.lower() == "data" and root.parent.parent.name.lower() == "src":
        roots.append(root.parent.parent.parent / "dop_assets/map")
    names = {file.stem for file in files}
    for folder in roots:
        for kind in ("block", "chunk"):
            for path in (folder / kind).glob("*.json"):
                if path.stem in names:
                    raise ValueError(f"Уже существует {path}. Переименуйте книгу для новой карты.")
                try:
                    key = json.loads(path.read_text(encoding="utf-8-sig"))["data"]["name"]
                except (ValueError, KeyError, TypeError) as exc:
                    raise ValueError(f"Не удалось проверить имя карты в {path}.") from exc
                if key in names:
                    raise ValueError(f"Имя {key} уже занято в {path}. Переименуйте книгу.")


def import_map(grid, name, destination, settings, layers):
    """Install only new map files. Publish the block after its chunks."""
    root = destination.resolve()
    if not root.is_dir():
        raise ValueError(f"Папка не найдена: {root}")
    if root.name.lower() != "map":
        if root.name.lower() not in ("dop_assets", "data") and not (root / "map").is_dir():
            raise ValueError("Выберите dop_assets, src/data или папку map.")
        root = root / "map"
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "map"
        export(grid, name, source, settings, layers)
        files = [p.relative_to(source) for kind in ("chunk", "block")
                 for p in (source / kind).glob("*.json")]
        check_import_names(root, files)
        written = []
        try:
            for file in files:
                target = root / file
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as out:
                    written.append(target)
                    out.write((source / file).read_bytes())
        except OSError:
            for target in reversed(written):
                target.unlink(missing_ok=True)
            raise
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="Книга .xlsx с листом [Карта]")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--new", nargs=2, type=int, metavar=("WIDTH", "HEIGHT"),
                        help="Создать пустое поле с рамкой и одной змейкой")
    parser.add_argument("--chunk-size", type=int, help="Сторона чанка для --new (по умолчанию 16)")
    parser.add_argument("--check", action="store_true", help="Только проверить карту")
    parser.add_argument("--preview", action="store_true", help="Показать карту в консоли")
    mode.add_argument("--view", action="store_true", help="Сохранить копию с совмещёнными зонами")
    mode.add_argument("--import-to", type=Path, help="Установить карту в dop_assets, src/data или map")
    mode.add_argument("--import", dest="choose", action="store_true", help="Выбрать папку для импорта")
    args = parser.parse_args()
    if args.chunk_size is not None and not args.new:
        parser.error("--chunk-size используется с --new. В готовой книге измените Настройки!D3.")
    if args.file is None:
        if args.new:
            from tkinter.filedialog import asksaveasfilename
            selected = asksaveasfilename(title="Новая карта", defaultextension=".xlsx",
                                         filetypes=[("Excel", "*.xlsx")])
            if not selected:
                return
            args.file = Path(selected)
        elif not (args.view or args.choose or args.import_to):
            parser.error("Укажите файл .xlsx")
    if args.file is None:
        from tkinter.filedialog import askopenfilename
        selected = askopenfilename(title="Выберите карту", filetypes=[("Excel", "*.xlsx")])
        if not selected:
            return
        args.file = Path(selected)
    name = re.sub(r"[^\w-]+", "_", args.file.stem).strip("_") or "arena"
    try:
        if args.new:
            new_map(args.file, *args.new, DEFAULT_CHUNK if args.chunk_size is None else args.chunk_size)
            print(f"Создана карта {args.file}")
            return
        grid, settings, layers = read_project(args.file)
        print(f"Карта {len(grid[0])}x{len(grid)}, чанк {grid.chunk_size}x{grid.chunk_size}, "
              f"сетка чанков {len(grid[0])//grid.chunk_size}x{len(grid)//grid.chunk_size}, точек появления - "
              f"{sum(row.count(SPAWN) for row in grid)}.")
        if args.view:
            preview_book(args.file, grid, settings, layers)
            return
        if args.preview:
            for row in grid:
                print("".join(" .#S5X-2"[c] for c in row))
        if args.check:
            return
        if args.choose:
            from tkinter.filedialog import askdirectory
            selected = askdirectory(title="Выберите dop_assets, src/data или map",
                                    initialdir=Path(__file__).resolve().parents[2], mustexist=True)
            if not selected:
                return
            args.import_to = Path(selected)
        if args.import_to:
            folder = import_map(grid, name, args.import_to, settings, layers)
            print(f"Импортирован блок {name}_block в {folder}")
            return
        base = args.file.resolve().parent / "export"
        folder = base / name
        version = 1
        while folder.exists():
            version += 1
            folder = base / f"{name}_{version}"
        export(grid, name, folder, settings, layers)
        print(f"Карта сохранена в {folder}")
    except (BadZipFile, ET.ParseError, KeyError, IndexError, StopIteration, TypeError):
        sys.exit("Не удалось прочитать структуру XLSX. Сохраните копию исходного шаблона.")
    except (OSError, ValueError) as error:
        sys.exit(f"Ошибка экспорта. {error}")


if __name__ == "__main__":
    main()
