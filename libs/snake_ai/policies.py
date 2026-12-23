from pathlib import Path

ROOT = Path(__file__).parents[2]
PSEUDO_DIR = ROOT / "psevdo_bots" / "psevdo_code" # я знаю что pseudo, но у нас уже прижилось psevdo так что сохраним
COMPILED_DIR = ROOT / "psevdo_bots" / "compiled"
MODELS_DIR = ROOT / "models"


def available() -> list[str]:
    pseudo = [
        f"pseudo:{p.stem}"
        for p in sorted(PSEUDO_DIR.glob("*.py"))
        if not p.name.startswith("_")
    ]
    models = [f"model:{p.stem}" for p in sorted(MODELS_DIR.glob("*.joblib"))]
    return pseudo + models


def next_policy(current: str) -> str:
    names = available()
    if not names:
        return current
    if current in names:
        return names[(names.index(current) + 1) % len(names)]
    return names[0]


# бог машина предложил красиво сплёвывать в лог, почему бы и не взять дарованный преобразователь + в текст кнопки ложится, чтобы хоть чутка сосиска лучше смотрелась
def label(policy: str) -> str:
    kind, _, name = policy.partition(":")
    kind_ru = "модель" if kind == "model" else "псевдокод"
    return f"{name} ({kind_ru})"