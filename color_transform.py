from PIL import Image
from pathlib import Path

def hex_to_rgba(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i+2], 16) for i in (0, 2, 4, 6))

def apply_variant(img, mapping):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if px[x, y] in mapping:
                px[x, y] = mapping[px[x, y]]
    return out

def make_strip(src_path, variants, out_path="strip.png", gap=4):
    base = Image.open(src_path).convert("RGBA")
    tiles = []
    for v in variants:
        rgba_map = {hex_to_rgba(k): hex_to_rgba(val) for k, val in v["map"].items()}
        tiles.append(apply_variant(base, rgba_map))

    w, h = base.size
    total_w = w * len(tiles) + gap * (len(tiles) - 1)
    strip = Image.new("RGBA", (total_w, h), (0, 0, 0, 0))
    x = 0
    for t in tiles:
        strip.paste(t, (x, 0))
        x += w + gap
    strip.save(out_path)
    return out_path
# Каждый вариант: [[old, new], ...] в порядке:
# [тело, пятна, обводка тела, обводка пятен]

VARIANTS = [
    {   # 1. Изумруд + золото (рекомендую)
        "name": "emerald_gold",
        "map": {
            "#CFFF70FF": "#2ECC71FF",
            "#EAF520FF": "#F4D35EFF",
            "#8FDE5DFF": "#145A32FF",
            "#B5DF62FF": "#8A6D1FFF",
        },
    },
    {   # 2. Синий + коралл
        "name": "blue_coral",
        "map": {
            "#CFFF70FF": "#3A86FFFF",
            "#EAF520FF": "#FF6B6BFF",
            "#8FDE5DFF": "#1B3A6BFF",
            "#B5DF62FF": "#8C2F2FFF",
        },
    },
    {   # 3. Фиолет + бирюза
        "name": "purple_teal",
        "map": {
            "#CFFF70FF": "#9B5DE5FF",
            "#EAF520FF": "#00F5D4FF",
            "#8FDE5DFF": "#4B2A7AFF",
            "#B5DF62FF": "#008C7AFF",
        },
    },
    {   # 4. Пустыня
        "name": "desert",
        "map": {
            "#CFFF70FF": "#D4A373FF",
            "#EAF520FF": "#6B705CFF",
            "#8FDE5DFF": "#6F4E37FF",
            "#B5DF62FF": "#3D4035FF",
        },
    },
    {   # 5. Красно-белая
        "name": "red_white",
        "map": {
            "#CFFF70FF": "#E63946FF",
            "#EAF520FF": "#F1FAEEFF",
            "#8FDE5DFF": "#6A040FFF",
            "#B5DF62FF": "#6C757DFF",
        },
    },
    {   # 6. Лайм + янтарь
        "name": "lime_amber",
        "map": {
            "#CFFF70FF": "#7CB518FF",
            "#EAF520FF": "#FFB703FF",
            "#8FDE5DFF": "#3A5A00FF",
            "#B5DF62FF": "#9A5B00FF",
        },
    },
]
# Использование:
# make_strip("snake.png", VARIANTS, "snake_variants.png")
def export_all(src_path: Path, variants:list, dr: Path, prefix="snake"):
    base = Image.open(src_path).convert("RGBA")
    for v in variants:
        rgba_map = {hex_to_rgba(k): hex_to_rgba(val) for k, val in v["map"].items()}
        apply_variant(base, rgba_map).save(dr / f"{prefix}_{v['name']}.png")

direct = Path().cwd() / "src" / "data" / "images"
export_all(direct / "Snake_texture.png", VARIANTS, direct)