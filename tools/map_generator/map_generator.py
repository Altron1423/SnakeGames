"""Экспорт заливки Excel в карты SnakeGames. Python 3.10+, без зависимостей."""
import argparse
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.dom import minidom
from zipfile import ZipFile, BadZipFile

CHUNK = 16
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


def read_layers(path, grid, width, height):
    """Read type settings and aligned weights. Legacy books have no settings."""
    with ZipFile(path) as book:
        paths = sheet_paths(book)
        if "Настройки" not in paths:
            if "growth" in paths or "fruits" in paths:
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
            if kind not in paths:
                raise ValueError(f"Настройки!B{i} - нет листа {kind}.")
            limit = number(limit, f"Настройки!E{i}")
            if not isinstance(limit, int) or enabled.lower() not in ("да", "нет"):
                raise ValueError(f"Настройки, строка {i} - целый лимит и Да или Нет.")
            settings[kind] = dict(name=label or kind, weight=number(weight, f"Настройки!D{i}"),
                                  limit=limit, enabled=enabled.lower() == "да")
            xml = ET.fromstring(book.read(paths[kind]))
            if any(xml.find(".//{*}"+tag) is not None for tag in ("mergeCell", "conditionalFormatting")):
                raise ValueError(f"{kind} - уберите объединения и условное форматирование.")
            layer = [[int(c == FLOOR) for c in line] for line in grid]
            for cell in xml.iterfind(".//{*}c"):
                ref = cell.get("r")
                value = cell_value(cell, strings)
                style = formats[int(cell.get("s", 0))]
                fill = fills[int(style.get("fillId", 0))]
                if value:
                    n = number(value, f"{kind}!{ref}")
                else:
                    code = tile(fill, f"{kind}!{ref}")
                    if code in (WALL, SPAWN):
                        raise ValueError(f"{kind}!{ref} - стены и старт задаются на листе Карта.")
                    n = WEIGHTS[code]
                x, z = coordinates(ref)
                if z >= height or x >= width:
                    if value or n != 1:
                        raise ValueError(f"{kind}!{ref} - ячейка за границей карты.")
                elif grid[z][x] == FLOOR:
                    layer[z][x] = n
            layers[kind] = layer
        if not settings:
            raise ValueError("Заполните настройки начиная со строки 6.")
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


def read_map(path, dimensions=False):
    # XLSX - архив XML. Номер стиля ячейки указывает на запись с номером заливки.
    with ZipFile(path) as book:
        paths = sheet_paths(book)
        if "Карта" not in paths:
            raise ValueError("Нет листа Карта.")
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
    if width > 128 or height > 112:
        raise ValueError("Размер для dev ограничен 128 x 112. Проверьте дальние закрашенные ячейки.")
    for z in range(height):
        for x in range(width):
            if x in (0, width-1) or z in (0, height-1):
                if cells.get((x, z)) != WALL:
                    raise ValueError(f"{address(x,z)} - закройте край карты чёрной стеной.")
            elif cells.get((x, z)) == SPAWN:
                # При старте голова смотрит вправо, два сегмента находятся слева.
                if x < 3 or any(cells.get((x-i, z)) in (WALL, SPAWN) for i in (1, 2)):
                    raise ValueError(f"{address(x,z)} - оставьте две клетки пола слева для хвоста.")
                if cells.get((x+1, z)) in (WALL, SPAWN):
                    raise ValueError(f"{address(x,z)} - освободите клетку справа для первого шага.")

    # Изолированные карманы без старта не должны накапливать фрукты.
    stack = [p for p, code in cells.items() if code == SPAWN]
    visited = set(stack)
    while stack:
        x, z = stack.pop()
        for p in ((x+1,z), (x-1,z), (x,z+1), (x,z-1)):
            if p not in visited and cells.get(p) != WALL:
                visited.add(p)
                stack.append(p)
    for z in range(height):
        for x in range(width):
            if (x,z) not in visited and cells.get((x,z)) != WALL:
                cells[x,z] = RED
    if not any(WEIGHTS[cells.get(p, FLOOR)] for p in visited):
        print("Внимание! На карте нет доступных клеток для фруктов.")
    # Дополнение справа и снизу сохраняет исходные координаты.
    w, h = width + (-width % CHUNK), height + (-height % CHUNK)
    if (w, h) != (width, height):
        print(f"Поле {width}x{height} дополнено стенами до {w}x{h}.")
    grid = [[cells.get((x,z), FLOOR) if x < width and z < height else WALL
             for x in range(w)] for z in range(h)]
    return (grid, width, height) if dimensions else grid


def export(grid, name, folder, settings=None, layers=None):
    folder.mkdir(parents=True)
    (folder / "chunk").mkdir()
    (folder / "block").mkdir()

    def save(kind, data):
        file = folder / kind / (data["name"] + ".json")
        with file.open("x", encoding="utf-8") as stream:
            json.dump({"type": "map_" + kind, "data": data}, stream, ensure_ascii=False)

    form = []
    for z in range(0, len(grid), CHUNK):
        row = []
        for x in range(0, len(grid[0]), CHUNK):
            chunk = f"{name}_chunk_{x//CHUNK}_{z//CHUNK}"
            row.append(chunk)
            codes = [line[x:x+CHUNK] for line in grid[z:z+CHUNK]]
            weights = [[WEIGHTS[c] for c in line] for line in codes]
            if settings is not None:
                weights = {kind: [line[x:x+CHUNK] for line in layer[z:z+CHUNK]]
                           for kind, layer in layers.items()}
            plates = [[c if c in PLATES else FLOOR for c in line] for line in codes]
            heights = [[150 if c == WALL else 100 for c in line] for line in plates]
            save("chunk", {"name": chunk, "size": f"<Size:{CHUNK},{CHUNK}>",
                           "plates": PLATES, "map_plates": plates, "height_map": heights,
                           "fruit_weights": weights})
        form.append(row)
    save("block", {"name": name + "_block", "size": f"<Size:{len(form[0])},{len(form)}>",
                   "form": form, "fruit_settings": settings})


def grid_xml(root, width, height, style_for):
    """Build a rectangular sheet from the template's existing cell styles."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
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


def new_map(path, width, height):
    if not (6 <= width <= 128 and 3 <= height <= 112):
        raise ValueError("Ширина от 6 до 128, высота от 3 до 112.")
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
        for title, part in paths.items():
            if title in ("Настройки", "Палитра"):
                continue
            paint = {"Карта": terrain, "Предпросмотр": combined}.get(title, lambda x,z: "0")
            replacements[part] = grid_xml(ET.fromstring(src.read(part)), width, height, paint)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="Книга .xlsx с листом [Карта]")
    parser.add_argument("--new", nargs=2, type=int, metavar=("WIDTH", "HEIGHT"),
                        help="Создать пустое поле с рамкой и одной змейкой")
    parser.add_argument("--check", action="store_true", help="Только проверить карту")
    parser.add_argument("--preview", action="store_true", help="Показать карту в консоли")
    parser.add_argument("--view", action="store_true", help="Сохранить копию с совмещёнными зонами")
    args = parser.parse_args()
    if args.file is None:
        if not args.view:
            parser.error("Укажите файл .xlsx")
        from tkinter.filedialog import askopenfilename
        selected = askopenfilename(title="Выберите карту", filetypes=[("Excel", "*.xlsx")])
        if not selected:
            return
        args.file = Path(selected)
    name = re.sub(r"[^\w-]+", "_", args.file.stem).strip("_") or "arena"
    try:
        if args.new:
            new_map(args.file, *args.new)
            print(f"Создана карта {args.file}")
            return
        grid, settings, layers = read_project(args.file)
        print(f"Карта {len(grid[0])}x{len(grid)}, точек появления - "
              f"{sum(row.count(SPAWN) for row in grid)}.")
        if args.view:
            preview_book(args.file, grid, settings, layers)
            return
        if args.preview:
            for row in grid:
                print("".join(" .#S5X-2"[c] for c in row))
        if not args.check:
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
