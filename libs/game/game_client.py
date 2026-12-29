from pathlib import Path
from typing import Callable, Generator, Any

from .AI_worker import AIWorker
from .entitys.fruit import BONUS_TEXTURE_MAP
from .entitys import ClientPlayer, ClientEnemy, ClientFruit, ClientSnakeSegment
from .. import GameDataToClientDTO, GameDataToServerDTO, ClientPlayerDTO, loger
from ..save import MapPlate, PLATE_SIZE, MapBlock
from ..ticker import Ticker, MainTicker
from ..math import Vector2, Position2
from ..loaders import map_loader, map_block_loader
from ..loaders.animator_loader import animator_loader
from ..loaders.entity_loader import player_loader
from ..window.screen import Window
from ..window.camera import Camera
from ..graphics.game_interface import GameInterface

L2 = 2 ** 0.5

class GameClient:
    """Manages the game client-side execution, including rendering, input handling, and communication with the server.

    Attributes:
        camera (Camera): Camera for view management.
        ticker (Ticker): Ticker for timing.
        get_data_from_server (Callable[[], Generator[GameDataToClientDTO, Any, None]]): Function to fetch data from the server.
        send_game_data (Callable[[GameDataToServerDTO], None]): Function to send data to the server.
        window (Window): Window for rendering.
        player (ClientPlayer): Client-side representation of the player.
        entities (dict[int, ClientEnemy]): Client-side representation of entities.
        action (str | None): Current player action.
    """
    camera: Camera
    raw_camera_speed: Vector2
    camera_speed: Vector2
    camera_target_position: Position2

    ticker: Ticker
    game_tick: int
    animation_tick: int
    was_live: bool

    ai_worker: AIWorker

    get_data_from_server:  Callable[
        [], Generator[GameDataToClientDTO, Any, None]
    ]
    send_game_data: Callable[[GameDataToServerDTO], None]
    window: Window
    map_block: MapBlock | None

    data: dict

    player: ClientPlayer | str
    entities: dict[int, ClientEnemy]

    action: None | str = None

    def __init__(self, player_name: str):
        """Initializes the game client.

        Args:
            player_name (str): The name of the player.
        """
        self.player = player_name
        # self.player = None
        self.ticker = MainTicker
        self.raw_camera_speed = Vector2()
        self.camera_speed = Vector2()
        self.camera_target_position = Position2()
        self.game_tick = 0
        self.animation_tick = 0
        # self.warmup_pending = False #скип первого кадра, чтобы подгрузку псевдокода/модельки никто не видел
        self.winer = None
        self.was_live = True
        self.data = {}

        path_proj = Path.cwd()
        for dop_path in ("src/data", "dop_assets"):
            path = path_proj / dop_path
            path_map = path.joinpath("map")
            path_animator = path.joinpath("animators")
            path_player = path.joinpath("entities")

            animator_loader.load_from_dir(path_animator)
            map_loader.load_from_dir(path_map)
            player_loader.load_from_dir(path_player)

        self.entities = {}

        self.map_block = None

        loger.status("GameClient loaded complete")

    def set_game_data(
            self,
            get_data_from_server: Callable[
                [], Generator[GameDataToClientDTO, Any, None]
            ],
            send_game_data: Callable[[GameDataToServerDTO], None],
            window: Window
    ) -> None:
        """Sets the communication functions and the window.

        Args:
            get_data_from_server (Callable[[], Generator[GameDataToClientDTO, Any, None]]): Function to fetch data.
            send_game_data (Callable[[GameDataToServerDTO], None]): Function to send data.
            window (Window): The window object.
        """
        self.get_data_from_server = get_data_from_server
        self.send_game_data = send_game_data
        self.window = window

        self.interface = GameInterface(window)
        self.follow_player = True
        self.camera = Camera(self.interface, self.__get_info_positon__)
        self.camera.set_new_target_position(self.camera_target_position)
        self.camera.entities = self.entities

    def __get_info_positon__(self, pos: Position2) -> tuple[Position2 | Vector2, MapPlate, int]:
        """Helper method to get position info relative to the map structure.

        Args:
            pos (Position2, optional): The position to check. Defaults to self.position.

        Returns:
            tuple[Position2, MapPlate, int]: A tuple containing the position in plate,
                                            the plate itself, and the height.
        """
        plate_position, map_plate, height = self.map_block.get_info_positon(pos)
        return plate_position * PLATE_SIZE, map_plate, height

    def moving_to(self, direction: str):
        """Updates player's orientation based on direction input.

        Args:
            direction (str): The direction string (e.g., 'up_d', 'right_u').
        """
        if direction == "up_d" or direction == "down_u":
            self.raw_camera_speed.z -= 1
        elif direction == "up_u" or direction == "down_d":
            self.raw_camera_speed.z += 1
        elif direction == "right_d" or direction == "left_u":
            self.raw_camera_speed.x += 1
        elif direction == "right_u" or direction == "left_d":
            self.raw_camera_speed.x -= 1

        if self.raw_camera_speed.x != 0 and self.raw_camera_speed.z != 0:
            self.camera_speed = Vector2(
                round(self.raw_camera_speed.x / L2, 3),
                round(self.raw_camera_speed.z / L2, 3)
            )
        else:
            self.camera_speed = self.raw_camera_speed

    def start(self):
        """Starts the game client loop.
        """
        _ = self.send_game_data
        loger.status("GameClient started")

    def toggle_camera(self):
        self.follow_player = not self.follow_player
        self.camera_target_position = self.camera.position.copy()

    def draw(self):
        """Renders the current view.
        """
        if self.map_block is not None:
            if self.follow_player:
                self.camera_target_position = self.player.position + self.player.orientation * PLATE_SIZE * (self.animation_tick - 0.5)
                self.camera.set_new_target_position(self.camera_target_position)
            else:
                new_pos = self.camera_target_position + self.camera_speed * 11
                if new_pos in self.map_block.size_coordinate:
                    self.camera_target_position = new_pos
                self.camera.set_new_target_position(self.camera_target_position)
            self.camera.update()
        self.interface.draw(self, self.camera.get_surface(), self.data)

    def update_entities(self, entities):
        """Synchronizes client entities with server data.

        Args:
            entities: The list of entity DTOs received from the server.
        """
        names = list(self.entities.keys())
        for entity in entities:
            ent = self.entities.get(entity.id)
            if ent is None:
                if entity.class_type == "Player":
                    ent = ClientEnemy()
                elif entity.class_type == "Fruit":
                    # The wire format carries the animator name in color.
                    kind = next(k for k, texture in BONUS_TEXTURE_MAP.items() if texture == entity.color)
                    ent = ClientFruit(kind)
                elif entity.class_type == "SnakeSegment":
                    ent = ClientSnakeSegment()
                else:
                    raise Exception(f"class <{entity.class_type=}> type not supported")

                ent.set_default(
                    name=entity.name,
                    map_block=self.map_block,
                    position=entity.position
                )
                self.entities[entity.id] = ent
                self.camera.was_new = True
            else:
                names.remove(entity.id)
            ent.update_from_server(entity)
        for name in names:
            self.map_block.remove_entity(self.entities[name])
            self.entities.pop(name)

    def update_player(self, player_data: ClientPlayerDTO, position: Position2):

        if type(self.player) is str:
            loger.status("Player: init on client")
            name = self.player
            self.player = ClientPlayer().set_default(
                name=name,
                map_block=self.map_block,
                position=position
            )

            self.camera_target_position = self.player.position.copy()
            self.camera.set_position(self.camera_target_position)
            self.ai_worker = AIWorker(self.player)
            self.ai_worker.map_block = self.map_block
            self.ai_worker.warmup()
            # self.warmup_pending = True
            loger.status("Dop structure was initing after player init.")

        self.player.get_data_from_server(player_data, position)

        if player_data.id > 0:
            if not self.was_live:
                self.follow_player = True
                self.camera.zoom(8)
            self.was_live = True
            try:
                self.entities[player_data.id].is_own = True
                for segment in player_data.self_segments:
                    self.entities[segment].is_own = True
            except KeyError:
                pass
        else:
            if self.was_live:
                self.camera.zoom(-100)
                self.camera_target_position.set((self.map_block.size_coordinate // 2).tuple)
            self.was_live = False
            self.follow_player = False



    def main(self):
        """The main game loop iteration.
        """
        # if self.warmup_pending:  # подготавливаем ботов уже при создании, чтобы не смотреть на пролаг при паузе
        #     self.warmup_pending = False
        #     self.ai_worker.warmup()
        tf = False
        if self.ticker:
            if type(self.player) is not str:
                dto = self.player.data_to_server()
            else:
                dto = GameDataToServerDTO(
                    game_tick=0,
                    move=Vector2(),
                    action=None,
                )
            dto.action = self.action
            # if type(self.player) is not str:
            #     dto.game_tick = str(self.player.position)
            self.action = None
            self.send_game_data(dto)

            for act in self.get_data_from_server():
                self.data = act.data
                if act.data["status"] == "menu":
                    continue
                if self.map_block is None or self.map_block.name != act.map_block:
                    self.camera.snapshot_cache = 0
                    self.map_block = map_block_loader.get_new(act.map_block)
                    self.entities.clear()
                    if type(self.player) is not str:
                        self.ai_worker.map_block = self.map_block

                self.animation_tick = act.data["animation_tick"]
                self.camera.animation_tick = self.animation_tick
                self.update_entities(act.entities)
                self.update_player(act.player, act.position)

                self.winer = act.data["winer"]
                if act.game_tick > self.game_tick:
                    if act.map_block is not None:
                        self.game_tick = act.game_tick
                        tf = True
        self.draw()
        if tf and self.player.id > 0:
            # self.map_block.form[0][0].print_map_in_cli()
            self.ai_worker.run()
            self.action = "select"

    def action_1(self):
        """Example action handler."""
        self.action = "1"

    def pause(self):
        """Example action handler."""
        self.action = "re_pause"

    def close(self):
        """Рекордер переехал в аи воркер, прокидываем закрытие для него."""
        if type(self.player) is not str:
            self.ai_worker.close()
