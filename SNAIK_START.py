import os
from pathlib import Path
import shutil

import pygame as pg

from libs import GameServer, GameClient, GameTurnir, loger
from libs.dtos import ConnectClientDTO, ConnectServerDTO
from libs.Core import CORE

pg.init()

from libs.save import SavesManager
from libs.save.custom_map import install_map, map_info
from libs.application import Application

from libs.graphics.interface_elements.buttons_element import Button

from libs.Settings import SETTINGS
from libs.game.AI_worker import FULL_CONSTANTS
from libs.snake_ai.policies import compile_all, label, next_policy
from libs.conecting import ServerConnector, ClientConnector

class App(Application):
    save_manager:SavesManager = SavesManager()
    server_game: GameServer | GameTurnir | None = None
    client_game: GameClient | None = None
    run_game: bool = False
    connector: ServerConnector | ClientConnector | None = None
    save_selected: str | None = None
    user_data: ConnectClientDTO
    servers: list[ConnectServerDTO]

    def __init__(self):
        super().__init__()

        settings_window = self.window_manager.get_window("settings")
        settings_buttons = settings_window.button_manager
        logging_state = "вкл" if SETTINGS["dataset_logging"] else "выкл"
        settings_buttons.get_button(1).set_text(f"Логирование: {logging_state}")
        settings_buttons.get_button(2).set_text(f"Бот: {label(SETTINGS['bot'])}")

        config = {
            "open_single_game": [self.open_single_game, None],
            "open_multiplayer_game": [self.open_multiplayer_game, None],
            "open_servers_file": [self.open_servers_file, None],
            "open_game_menu": [self.open_game_menu, None],
            "import_map": [self.import_map, None],
            "save_select": [self.select_save, None],
        }
        game = {
            "start_server_game": [self.start_server_game, None],
            "start_client_game": [self.start_client_game, None],
            "start_turnir_game": [self.start_turnir_game, None],
            "leave_game": [self.leave_game, None],
            "moving_to": [self.moving_to, None],
            "pause": [self.pause, None],
            "toggle_camera": [self.toggle_camera, None],
        }
        settings = {
            "toggle_dataset_log": [self.toggle_dataset_log, None],
            "toggle_bot": [self.toggle_bot, None],
            "import_code": [self.import_code, None],
            "import_psevdo_code": [self.import_psevdo_code, None],
            "compile_pseudo": [self.compile_pseudo, None],
        }
        test = {
            "action_1": [self.action_1, None]
        }
        self.add_functions({
            "window": config,
            "game": game,
            "settings": settings,
            "test": test
        })

        self.user_data = ConnectClientDTO(
            version=CORE.version,
            name="test",
            password=CORE.secret_code
        )
        self.save_manager.set_path_save(self.path.joinpath(CORE.saves_directory))
        self.compile_pseudo()

    def run_more(self):
        if self.run_game:
            try:
                self.connector.main(self.tick)
            except AttributeError as e:
                loger.error(e)
                self.leave_game()
                return
            except ConnectionResetError as e:
                loger.error(e)
                self.leave_game()
                return
            if self.server_game is not None:
                self.server_game.main()
            self.client_game.main()

    def on_resize(self):
        if self.window_manager.mainWindow.name in ("single_saves", "online_servers"):
            self.show_choices(self.scroll_offset)

    def mouse_wheel(self, steps, position):
        if not steps:
            return
        window = self.window_manager.mainWindow
        if window.name == "main_game_screen" and self.run_game:
            ui = self.client_game.interface
            field = pg.Rect(0, ui.HEADER, *ui.surface_size.tuple)
            if field.collidepoint(position):
                self.client_game.camera.zoom(steps)
        elif window.name in ("single_saves", "online_servers"):
            listing = self.window_manager.get_window("game_select")
            if pg.Rect(listing.position.tuple, listing.size.tuple).collidepoint(position):
                self.show_choices(self.scroll_offset - steps)

    def open_single_game(self, bat: Button=None):
        self.open_choices(False)

    def open_multiplayer_game(self, bat: Button=None):
        self.connector = ClientConnector(self.user_data)
        self.servers = self.connector.find_servers()
        self.open_choices(True)

    def open_choices(self, online):
        self.online = online
        self.save_manager.load_from_dir()
        self.window_manager.set_main_window("online_servers" if online else "single_saves")
        self.window_manager.open_window("game_select")
        self.refresh_choices()

    def refresh_choices(self, selected=None):
        # Keep server addresses separate from local save names, even if titles match.
        self.choices = []
        if self.online:
            self.choices.extend((f"Сервер  ·  {s.name}", s.name, s) for s in self.servers)
        for save in self.save_manager.saves:
            if self.online:
                info = map_info(save.path_save)
                if info and info["slots"] >= 2:
                    self.choices.append((f"Своя карта  ·  {save.name}  ·  мест: {info['slots']}", save.name, None))
            else:
                self.choices.append((save.name, save.name, None))
        self.selected_index = next((i for i, (_, name, server) in enumerate(self.choices)
                                    if server is None and name == selected), None)
        self.save_selected = selected
        self.selected_server = None
        self.show_choices(self.selected_index or 0)
        self.update_action()

    def show_choices(self, offset):
        listing = self.window_manager.get_window("game_select")
        count = max(1, (listing.surface.get_height() - 4) // 66)
        self.scroll_offset = max(0, min(offset, len(self.choices) - count))
        rows = self.choices[self.scroll_offset:self.scroll_offset + count]
        self.main_screen.append_single_saves([row[0] for row in rows])
        listing.scroll_range = (self.scroll_offset, len(rows), len(self.choices))
        if self.selected_index is not None:
            listing.button_manager.selected_button = self.selected_index - self.scroll_offset

    def update_action(self):
        n = 2
        if self.online:
            n = 3
        action = self.window_manager.mainWindow.button_manager.get_button(n)
        action.set_work(self.save_selected is not None)
        if self.online:
            action.set_text("Создать сервер" if self.save_selected and not self.selected_server
                            else "Подключиться")

    def import_map(self, bat=None):
        from tkinter import Tk, filedialog, messagebox
        dialog = Tk()
        dialog.withdraw()
        try:
            path = filedialog.askopenfilename(
                parent=dialog, title="Добавить пользовательскую карту",
                initialdir=self.path / "tools/map_generator", filetypes=[("Карта Excel", "*.xlsx")]
            )
            if path:
                name = install_map(Path(path), self.save_manager, self.path / "dop_assets",
                                   multiplayer=self.online)
                self.refresh_choices(name)
        except (OSError, ValueError) as error:
            messagebox.showerror("Не удалось добавить карту", str(error), parent=dialog)
        finally:
            dialog.destroy()

    def import_code(self, *bat):
        self.import_code_file(self.path / "psevdo_bots" / "compiled")

    def import_psevdo_code(self, *bat):
        self.import_code_file(self.path / "psevdo_bots" / "psevdo_code")
        self.compile_pseudo()

    def import_code_file(self, target_path: Path):
        from tkinter import Tk, filedialog, messagebox
        dialog = Tk()
        dialog.withdraw()
        try:
            desktop = Path.home() / "Desktop"
            path = filedialog.askopenfilename(
                parent=dialog, title="Добавить код",
                initialdir=desktop, filetypes=[("Фйал с кодом", "*.py")]
            )
            if path:
                shutil.copy2(Path(path), target_path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Не удалось добавить код", str(error), parent=dialog)
        finally:
            dialog.destroy()

    def open_servers_file(self, bat: Button=None):
        """Opens the saved server IP list in the default text editor."""
        path = Path.cwd() / "servers.txt"
        try:
            path.touch(exist_ok=True)
            os.startfile(str(path))
        except OSError as e:
            loger.error(e)

    def open_game_menu(self, bat: Button=None):
        self.window_manager.set_main_window("main_menu")
        self.window_manager.close_window("game_select")

    def select_save(self, bat: Button=None):
        bat.manager.selected_button = bat.id
        self.selected_index = self.scroll_offset + bat.id
        _, self.save_selected, self.selected_server = self.choices[self.selected_index]
        self.update_action()

    def start_turnir_game(self, *bat):
        self.connector = ServerConnector(self.user_data, save_name=self.save_selected)
        if not self.online:
            self.connector.LOCALHOST = "127.0.0.1"
            self.connector.server_port = 0
        self.connector.start_server()

        self.client_game = GameClient(self.user_data.name)
        self.client_game.set_game_data(
            self.connector.get_data_from_server,
            self.connector.send_game_data,
            self.window_manager.get_window("main_game_screen")
        )

        self.client_game.interface.map_title = self.save_selected
        self.server_game = GameTurnir()
        self.server_game.set_game_data(
            self.save_manager,
            8,
            self.connector.get_user_action,
            self.connector.send_to_user,
            self.user_data.name
        )
        self.connector.open_connection(
            self.server_game.player_connect,
            self.server_game.player_disconnect
        )
        self.server_game.start()
        self.client_game.start()
        self.run_game = True
        self.open_game_screen()

    def start_server_game(self, bat: Button=None):
        if self.save_selected is None:
            return

        self.connector = ServerConnector(self.user_data, save_name=self.save_selected)
        if not self.online:
            self.connector.LOCALHOST = "127.0.0.1"
            self.connector.server_port = 0
        self.connector.start_server()

        self.client_game = GameClient(self.user_data.name)
        self.client_game.set_game_data(
            self.connector.get_data_from_server,
            self.connector.send_game_data,
            self.window_manager.get_window("main_game_screen")
        )

        self.client_game.interface.map_title = self.save_selected
        self.server_game = GameServer()
        print(self.save_selected)
        self.server_game.set_game_data(
            self.save_manager.load_full_save(
                self.save_selected
            ),
            self.connector.get_user_action,
            self.connector.send_to_user,
            self.user_data.name
        )
        if not self.online:
            self.server_game.max_player = 1
        self.connector.open_connection(
            self.server_game.player_connect,
            self.server_game.player_disconnect
        )

        self.server_game.start()
        self.client_game.start()
        self.run_game = True
        self.open_game_screen()
        self.compile_pseudo()

    def start_client_game(self, bat: Button=None):
        if self.save_selected is None:
            return

        if self.selected_server is None:
            self.start_server_game()
            return
        self.connector.start_client()
        self.connector.connect(self.selected_server.address)
        self.client_game = GameClient(self.user_data.name)
        result = self.connector.synchronization_server_assets()
        if result is None:
            connection = self.connector.join_game()
            loger.log(connection)
            if connection:
                self.client_game.set_game_data(
                    self.connector.get_data_from_server,
                    self.connector.send_game_data,
                    self.window_manager.get_window("main_game_screen")
                )
                self.client_game.interface.map_title = self.save_selected
                self.client_game.start()
                self.run_game = True
                self.open_game_screen()
            else:
                self.open_game_menu()
        else:
            loger.log("Nead download")
            loger.log(result)
            self.start_download(result["counts"], result["token"])
        self.compile_pseudo()

    def open_game_screen(self):
        self.window_manager.set_main_window("main_game_screen")
        self.window_manager.close_window("game_select")

    def start_download(self, counts:int, token:str):
        self.window_manager.set_main_window("download_screen")
        self.window_manager.close_window("game_select")
        loger.log("Start download")
        # input()
        self.connector.load_new_assets(counts, token)
        self.start_client_game()
        # self.main_screen.window_manager.load_windows()


    def leave_game(self, bat: Button=None):
        self.run_game = False
        if self.client_game is not None:
            self.client_game.close()
        self.client_game = None
        if self.server_game is not None:
            self.server_game.saving()
            self.server_game = None
        self.connector.close()
        self.connector = None
        self.open_game_menu()

    def moving_to(self, bat: Button=None, direction: str = ""):
        if self.client_game is not None:
            self.client_game.moving_to(direction)

    def action_1(self, bat: Button=None):
        pass
        # if self.client_game is not None:
        #     self.client_game.action_1()

    def toggle_camera(self, bat: Button=None):
        if self.client_game is not None:
            self.client_game.toggle_camera()

    def pause(self, bat: Button=None):
        if self.client_game is not None:
            self.client_game.pause()

    def toggle_dataset_log(self, bat: Button = None):
        SETTINGS["dataset_logging"] = not SETTINGS["dataset_logging"]
        state = "вкл" if SETTINGS["dataset_logging"] else "выкл"
        if bat is not None:
            bat.set_text(f"Логирование: {state}")
        loger.status(f"Логирование датасета: {state}")

    def toggle_bot(self, bat: Button = None):
        SETTINGS["bot"] = next_policy(SETTINGS["bot"])
        state = label(SETTINGS["bot"])
        if bat is not None:
            bat.set_text(f"Бот: {state}")
        loger.status(f"Бот: {state}")

    def compile_pseudo(self, *bat):
        results = compile_all(FULL_CONSTANTS)
        ok = 0
        for name, error in results:
            if error is None:
                ok += 1
                loger.status(f"Скомпилирован бот: {name}")
            else:
                loger.error(f"Ошибка компиляции {name}: {error}")
        loger.status(f"Компиляция завершена: успешно {ok}, ошибок {len(results) - ok}")
        if self.client_game is not None:
            ai_worker = getattr(self.client_game, "ai_worker", None)
            if ai_worker is not None:
                ai_worker.reset_functions()

    def exit(self, _=None):
        if self.client_game is not None:
            self.client_game.close()
        if self.connector:
            self.connector.close()
        if self.server_game:
            self.server_game.saving()
        self.run_game = False
        super().exit()



if __name__ == "__main__":
    game = App()
    game.run()
