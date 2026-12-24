from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
from typing import Callable

def load_function(path: Path) -> Callable:
    """Загружает run(snake, map) из готового .py-файла без компиляции."""
    if not path.is_file():
        raise FileNotFoundError(f"Скомпилированный бот не найден: {path}")
    name = f"compiled_bot_{path.stem}"
    spec = spec_from_file_location(name, str(path.resolve()))
    if spec is None or spec.loader is None:
        raise ImportError(f"Не удалось загрузить модуль: {path}")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run

class Compilator:
    path:           Path | None
    target_path:    Path

    commands: dict
    constants: dict
    function: Callable

    def __init__(self, target_path: Path):
        self.path = None
        self.target_path = target_path
        self.commands = {
            "TypeBlock()": "map.TypeBlock()"
        }
        self.constants = {}
        self.default_code_block = "\n" + "\n".join([f"{key} = {value}" for key, value in self.constants.items()])
        self.default_code_block += """

def run(snake, map):""".format(**self.constants)
        # print(target_path)
        # if not target_path.is_file():
        #     target_path.parent.mkdir(parents=True, exist_ok=True)
        #     with target_path.open("a", encoding="utf-8") as file:
        #         file.write(
        #             self.default_code_block
        #             +
        #             "\n    pass"
        #         )

    def set_constants(self, constants: dict):
        self.constants = constants
        self.default_code_block = "\n" + "\n".join([f"{key} = {value}" for key, value in self.constants.items()])
        self.default_code_block += """

def run(snake, map):""".format(**self.constants)


    def compile(self, path: Path):
        self.path = path
        self._compile()

    # def load(self):
    #     name = "compiling_code"
    #     path = str(self.target_path.resolve())
    #     spec = spec_from_file_location(name, path)
    #     mod = module_from_spec(spec)
    #     spec.loader.exec_module(mod)
    #     self.function = mod.run
    #     return self.function
    def load(self):
        self.function = load_function(self.target_path)
        return self.function

    def _compile(self):
        if self.path is None or self.target_path is None:
            return
        text = self.default_code_block
        with self.path.open("r", encoding="utf-8") as file:
            for raw_line in file.readlines():
                lines = self._cleen_line(raw_line)
                text += "".join(["\n    " + line for line in lines])
            text += "\n    ..."
        compile(text, str(self.target_path), "exec")
        self.target_path.parent.mkdir(parents=True, exist_ok=True)
        with self.target_path.open("w", encoding="utf-8") as file:
            file.write(text)

    def _cleen_line(self, line: str) -> list[str]:
        line = line.replace("\n", "")
        if "#" in line:
            line = line.split("#")[0]

        # игнорим строки с импортами, чтобы не ломать их
        #if line.lstrip().startswith(("import ", "from ")):
        #    return [line]

        line = line.replace("import ", " ")
        line = line.replace("exec(", "(")

        line = line.replace("snake", "snake_u")
        line = line.replace("map", "map_u")
        line = line.replace("PosInfo(", "map.PosInfo(")

        line = line.replace("позиция(", "map.PosInfo(")
        
        line = line.replace("иначе если", "elif")
        line = line.replace("если", "if")
        line = line.replace("иначе", "else")

        line = line.replace("Вперед","return")
        
        if "пока " in line and " в " in line:
            line = line.replace("пока ","for ")
            l1, l2 = line.split(" в ", maxsplit = 1)
            l2 = l2.replace(":", "")
            line = f"{l1} in range({l2}):"


        if "завершить" in line:
            line = line.replace("завершить", "return")
            
        if "прервать" in line:
            line = line.replace("прервать", "break")

        if "цикл " in line:
            line = line.replace("цикл ", "while ")

        # основные логические операции
        if " и " in line:
            line = line.replace(" и ", " and ")

        if " или " in line:
            line = line.replace(" или ", " or ")

        if " не " in line:
            line = line.replace(" не ", " not ")
        ######
        i = 0
        while i < len(line):
            if line[i] == " ":
                i += 1
            else:
                shift = " " * i
                line  = line[i:]
                break
        else:
            return []

        line = line.strip(" ")

        if line.find("Right()") != -1 or line.find("Вправо()")!= -1:
            line = line.replace("Right()", "snake.Right()")
            line = line.replace("Вправо()", "snake.Right()")
            lines = [f"{shift}{line}", f"{shift}return"]
        elif line.find("Left()") != -1 or line.find("Влево()")!= -1:
            line = line.replace("Left()", "snake.Left()")
            line = line.replace("Влево()", "snake.Left()")
            lines = [f"{shift}{line}", f"{shift}return"]
        else:
            lines = [f"{shift}{line}"]

        return lines

if __name__ == "__main__":
    compilator = Compilator(
        Path() / "tests/result_program.txt"
    )
    compilator.compile(Path() / "tests/test_program.txt")
