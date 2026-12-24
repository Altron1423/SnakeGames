from pathlib import Path

ROOT = Path(__file__).parents[2]
PSEUDO_DIR = ROOT / "psevdo_bots" / "psevdo_code" # я знаю что pseudo, но у нас уже прижилось psevdo так что сохраним
COMPILED_DIR = ROOT / "psevdo_bots" / "compiled"
MODELS_DIR = ROOT / "models"


def available() -> list[str]:
    bots = [
        f"pseudo:{p.stem}"
        for p in sorted(COMPILED_DIR.glob("*.py"))
        if not p.name.startswith("_")
    ]
    models = [f"model:{p.stem}" for p in sorted(MODELS_DIR.glob("*.joblib"))]
    return bots + models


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
    kind_ru = "модель" if kind == "model" else "псевдобот"
    return f"{name} ({kind_ru})"


def compiled_path(name: str) -> Path:
    return COMPILED_DIR / f"{name}.py"


def model_path(name: str) -> Path:
    return MODELS_DIR / f"{name}.joblib"


def compile_all(constants: dict) -> list[tuple[str, str | None]]:
    """Компилирует все *.py из PSEUDO_DIR в COMPILED_DIR.

    Возвращает список (имя, ошибка): ошибка равна None, если файл скомпилирован.
    """
    from libs.file_works.compilator import Compilator

    COMPILED_DIR.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, str | None]] = []
    for source in sorted(PSEUDO_DIR.glob("*.py")):
        if source.name.startswith("_"):
            continue
        target = COMPILED_DIR / f"{source.stem}.py"
        try:
            compilator = Compilator(target)
            compilator.set_constants(constants)
            compilator.compile(source)
        except Exception as error:
            results.append((source.stem, str(error)))
        else:
            results.append((source.stem, None))
    return results