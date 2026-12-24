from pathlib import Path


class Settings:
    parameters: dict[str, int | bool | str]

    def __init__(self):
        self.parameters = {
            "dataset_logging": False,
            "bot": "pseudo:right",
        }

    def load_from_file(self, path_load: Path):
        with path_load.open("r") as f:
            ...

    def save_to_file(self, path_save: Path):
        with path_save.open("w") as f:
            ...

    def __getitem__(self, key: str):
        if key in self.parameters:
            return self.parameters[key]
        else:
            raise KeyError

    def __setitem__(self, key, value):
        if key in self.parameters:
            self.parameters[key] = value
        else:
            raise KeyError


SETTINGS = Settings()
