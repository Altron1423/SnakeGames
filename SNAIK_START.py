import os
from pathlib import Path

import pygame as pg

from libs import GameServer, GameClient, loger
from libs.dtos import ConnectClientDTO, ConnectServerDTO
from libs.Core import CORE
from libs.Settings import SETTINGS
from libs.snake_ai.policies import label, next_policy
from libs.conecting import ServerConnector, ClientConnector

pg.init()

from libs.save import SavesManager
from libs.application import Application

from libs.graphics.interface_elements.buttons_element import Button

from libs.Settings import SETTINGS
from libs.game.AI_worker import FULL_CONSTANTS
from libs.snake_ai.policies import compile_all, label, next_policy
from libs.conecting import ServerConnector, ClientConnector

class App(Application):
    save_manager:SavesManager = SavesManager()
    server_game: GameServer | None = None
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
            "save_select": [self.select_save, None],
        }
        game = {
            "start_server_game": [self.start_server_game, None],
            "start_client_game": [self.start_client_game, None],
            "leave_game": [self.leave_game, None],
            "moving_to": [self.moving_to, None],
            "pause": [self.pause, None],
        }
        settings = {
            "toggle_dataset_log": [self.toggle_dataset_log, None],
            "toggle_bot": [self.toggle_bot, None],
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

    def open_single_game(self, bat: Button=None):
        self.save_manager.load_from_dir()
        self.main_screen.append_single_saves(self.save_manager.get_saves_name())
        self.window_manager.set_main_window("single_saves")
        self.window_manager.open_window("game_select")

    def open_multiplayer_game(self, bat: Button=None):
        self.connector = ClientConnector(self.user_data)
        self.servers = self.connector.find_servers()
        self.main_screen.append_single_saves([f"{self.servers[i].name}" for i in range(len(self.servers))])
        self.window_manager.set_main_window("online_servers")
        self.window_manager.open_window("game_select")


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
        self.save_selected = bat.text_polygon._text

    def start_server_game(self, bat: Button=None):
        if self.save_selected is None:
            return

        self.connector = ServerConnector(self.user_data)
        self.connector.start_server()

        self.client_game = GameClient(self.user_data.name)
        self.client_game.set_game_data(
            self.connector.get_data_from_server,
            self.connector.send_game_data,
            self.window_manager.get_window("main_game_screen")
        )

        self.server_game = GameServer()
        self.server_game.set_game_data(
            self.save_manager.load_full_save(
                self.save_selected
            ),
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

    def start_client_game(self, bat: Button=None):
        if self.save_selected is None:
            return

        self.connector.start_client()


        for i_server in self.servers:
            if i_server.name == self.save_selected:
                address = i_server.address
                break
        self.connector.connect(address)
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
                self.client_game.start()
                self.run_game = True
                self.open_game_screen()
            else:
                self.open_game_menu()
        else:
            loger.log("Nead download")
            loger.log(result)
            self.start_download(result["counts"], result["token"])

    def open_game_screen(self):
        self.window_manager.set_main_window("main_game_screen")
        self.window_manager.close_window("game_select")

    def start_download(self, counts:int, token:str):
        self.window_manager.set_main_window("download_screen")
        self.window_manager.close_window("game_select")
        loger.log("Start download")
        input()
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
        if self.client_game is not None:
            self.client_game.action_1()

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

    def compile_pseudo(self, bat: Button = None):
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
