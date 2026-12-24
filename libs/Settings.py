import json
from pathlib import Path


class Settings:
    parameters: dict[str, int | bool | str]
    path = Path.cwd() / "src" / "data" / "configs" / "settings.json"

    def __init__(self):
        self.parameters = {
            "dataset_logging": False,
            "bot": "pseudo:right",
        }
        self.load_settings()

    def __getitem__(self, key: str):
        if key in self.parameters:
            return self.parameters[key]
        raise KeyError(key)

    def __setitem__(self, key: str, value):
        if key in self.parameters:
            self.parameters[key] = value
        else:
            raise KeyError(key)

    def load_settings(self):
        if not self.path.exists():
            return

        with self.path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Settings file must contain a JSON object")

        for key, default_value in self.parameters.items():
            value = data.get(key)
            if type(value) is type(default_value):
                self.parameters[key] = value

    def save_settings(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(self.parameters, file, ensure_ascii=False, indent=4)


SETTINGS = Settings()
