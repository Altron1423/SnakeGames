from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame as pg
import pytest

from libs.math import Position2, Size2
from libs.save.custom_map import install_map, map_info
from libs.save.save_manager import SavesManager
from libs.window.camera import Camera


BOOK = Path(__file__).resolve().parents[1] / "tools/map_generator/template.xlsx"


@pytest.fixture
def saves(tmp_path):
    class LocalSaves(SavesManager):
        path_saves = tmp_path / "saves"
        saves = []
        using_dir = []

    LocalSaves.path_saves.mkdir()
    return LocalSaves


def test_import_and_reopen(tmp_path, saves):
    assets = tmp_path / "dop_assets"
    name = install_map(BOOK, saves, assets, multiplayer=True)
    saves.saves.clear()
    saves.load_from_dir()
    assert saves.get_saves_name() == [name]
    info = map_info(saves.saves[0].path_save)
    assert info["slots"] >= 2
    assert (assets / "map/block" / (info["block"] + ".json")).is_file()
    with pytest.raises(ValueError, match="уже существует"):
        install_map(BOOK, saves, assets)
    assert saves.get_saves_name() == [name]


def test_reject_single_spawn_for_network(tmp_path, saves):
    with patch("libs.save.custom_map.read_project", return_value=([[3]], {}, {})):
        with pytest.raises(ValueError, match="две синие точки"):
            install_map(BOOK, saves, tmp_path / "dop_assets", multiplayer=True)
    assert not list(saves.path_saves.iterdir())


def test_zoom_bounds_and_center():
    pg.font.init()
    window = SimpleNamespace(surface_size=Size2(1081, 607))
    camera = Camera(window, Mock())
    camera.set_position(Position2(144, 176))
    actor = Mock()
    camera.entities[1] = actor
    assert camera.zoom_percent == 100
    for steps, percent in ((50, 150), (1, 150), (-50, 50), (-1, 50), (4, 100)):
        camera.zoom(steps)
        assert camera.zoom_percent == percent
        assert camera.position == camera.target_position == Position2(144, 176)
        center = camera.plate_size * camera.center_pos + camera.pixel_offset
        assert center.tuple == (540, 303)
        actor.set_scale.assert_called_with(camera.scale)
    assert actor.set_scale.call_count == 3
