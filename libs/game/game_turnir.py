from typing import Callable, Generator, Any
from random import randint
from time import time

from libs.save import SavesManager
from libs.ticker import Ticker, MainTicker
from libs.save import SaveFull, MapBlock, HALF_PLATE_SIZE_V
from libs.generators import SaveCreateTest
from libs.math import Position2
from libs.dtos import (
    ClientPlayerDTO
)
from .entitys import Player, Enemy
from . import GameStartException
from ..Loger import loger
from .. import GameDataToClientDTO, GameDataToServerDTO
from ..loaders.entity_loader import player_loader


def find_alive(m, a, b):
    for j in range(a, b):
        if m[j] is not None:
            return j
    raise ValueError("В блоке нет живого элемента")

class GameTurnir:
    save_manager: SavesManager
    save: SaveFull | None
    map_block: MapBlock
    get_user_action:  Callable[
        [], Generator[
            tuple[GameDataToServerDTO, str],
            Any, None
        ]
    ]
    players_in_game: dict[str, Player]
    server_player: str
    ticker: Ticker
    server_tick_rate: int
    game_tick: int
    animation_progress: float
    pause: bool
    status: str
    winer: str | None
    timed: int | None
    last_live: list
    tournament_queue: list
    battled_user: list
    battle_index: int

    def __init__(self):
        """Initializes the game server."""
        # self.load_players = {}
        self.players_in_game = {}
        self.server_player = None
        self.save = None
        self.ticker = MainTicker
        self.server_tick_rate = 30
        self.game_tick = 0
        self.animation_progress = 0.0
        self.pause = True
        self.pre_pause = None
        self.game_was_run = False
        self.status = "menu"
        self.winer = None
        self.timed = None
        self.last_live = []
        self.tournament_queue = []
        self.battle_index = 0
        self.battled_user = []
        loger.status("GameServer loaded complete")

    def set_game_data(
            self,
            save_manager,
            count_player: int,
            get_user_action: Callable[
                [], Generator[
                    tuple[GameDataToServerDTO, str],
                    Any, None
                ]
            ],
            send_to_user: Callable[[GameDataToClientDTO, str], None],
            player_name: str
    ) -> None:
        """Sets the game data and initializes the player.

        Args:
            save_full (SaveFull): The saving instance.
            get_user_action (Callable): Function to get player actions.
            send_to_user (Callable): Function to send data.
            player_name (str): The name of the player.
        """
        self.save_manager = save_manager
        self.get_user_action = get_user_action
        self.send_to_user = send_to_user
        self.max_player = count_player
        self.server_player = player_name

    def player_connect(self, name: str) -> Player:
        """Handles a player connection.

        Args:
            name (str): The player's name.

        Returns:
            Player: The connected player instance.
        """
        player = self.summon_new_player(name)
        self.players_in_game[name] = player
        return player

    def player_disconnect(self, name: str):
        """Handles a player disconnection.

        Args:
            name (str): The player's name.
        """
        player = self.players_in_game.get(name)
        if player is not None:
            player.disconnect()
            self.players_in_game.pop(name)

    def summon_new_player(self, name: str) -> Player:
        """Creates and initializes a new player.

        Args:
            name (str): The player's name.

        Returns:
            Player: The newly created player instance.
        """
        player = player_loader.get_new("human")
        if len(list(self.players_in_game.keys())) < self.max_player:
            self.players_in_game[name] = player
            return player
        loger.error("Failed spawn player")
        raise RuntimeError("Failed spawn player")

        # for i in range(len(self.save.spawn_positions)):
        #     position, use = self.save.spawn_positions[i]
        #     if not use:
        #         player.set_default(
        #                 name=name,
        #                 map_block=self.save.spawn_map_block,
        #                 position=position + HALF_PLATE_SIZE_V
        #         )
        #         self.save.spawn_positions[i][1] = True
        #         break
        # else:
        #     loger.error("Failed spawn player")
        #     raise RuntimeError("Failed spawn player")
        #
        # self.load_players[name] = player
        # return player


    def start(self):
        """Starts the server.

        Raises:
            GameStartException: If the save object is not set.
        """


    def load_new_map(self):
        self.save = ""
        if self.save.need_created():
            SaveCreateTest.create(self.save)
        if not self.save:
            raise GameStartException()
        self.map_block = self.save.spawn_map_block
        if any(c and c.fruit_weights is not None for row in self.map_block.form for c in row):
            self.map_block.spawn_fruit()
        loger.status("GameServer started")

    def server_player_update(self, act: GameDataToServerDTO) -> None:
        if act.action == "re_pause":
            # print(self.status, len(list(self.players_in_game.keys())), bin(len(list(self.players_in_game.keys()))).count("1"))
            if self.status == "battle":
                if self.timed is not None and self.pre_pause is not None:
                    self.pause = self.pre_pause
                    self.pre_pause = None
                    self.timed = None
                elif self.timed is not None and self.pre_pause is None:
                    self.pre_pause = self.__select_winner__()
                    self.timed = int(self.ticker)
                    print("Preload")
                else:
                    self.pause = not self.pause
                    self.game_was_run = False
            elif self.status == "menu":
                l = list(self.players_in_game.keys())
                if len(l) > 1 and bin(len(l)).count("1") == 1:
                    self.tournament_queue = []
                    self.battle_index = -1
                    for _ in range(len(l)):
                        self.tournament_queue.append(
                            l.pop(randint(0, len(l) - 1))
                        )
                    self.__next_battle__()
                    self.status = "battle"
                    self.pause = False

        if self.status == "battle":
            map_block_name = self.map_block.name
            entities = self.map_block.get_entity_dto
            position = Position2(
                (self.map_block.size_coordinate // 2).tuple
            )
        else:
            map_block_name = ""
            entities = []
            position = Position2(0, 0)


        self.send_to_user(
            GameDataToClientDTO(
                game_tick=self.game_tick,
                map_block=map_block_name,
                entities=entities,
                player=ClientPlayerDTO(
                    name=self.server_player,
                    id=0,
                    xp="<ProgressBar:0/1/100>",
                    self_segments=[],
                    lvl=0
                ),
                position=position,
                data={
                    "animation_tick": self.animation_progress,
                    "winer": self.winer,
                    "status": self.status,
                    "players": list(self.players_in_game.keys())
                },
            ),
            self.server_player
        )

    def client_player_update(self, act: GameDataToServerDTO, user_name) -> None:
        player = self.players_in_game[user_name]
        player.set_changes_from_client(act, self.game_tick)

        if not self.pause:
            if user_name in self.battled_user:
                player.update(self.game_tick)

        if self.status == "battle":
            pass

        self.send_to_user(
            player.get_data_for_client(
                self.game_tick,
                {
                    "animation_tick": self.animation_progress,
                    "winer": self.winer,
                    "status": self.status,
                    "players": list(self.players_in_game.keys()),
                    "map_name": self.map_block.name if self.status == "battle" else ""
                }),
            user_name
        )

    def buttle_update(self):
        lps = list(self.map_block.players.keys())
        if self.max_player > 1 and len(lps) <= 1:
            self.pause = True
            self.animation_progress = 0.0
            if self.game_was_run:
                if len(lps) == 1:
                    self.winer = lps[0]
                elif len(lps) == 0:
                    self.winer = str(self.last_live)

                if self.battle_index == len(self.tournament_queue) - 2:
                    self.winer = f"!{self.winer}"
                elif self.timed is None:
                    self.timed = int(self.ticker) + self.server_tick_rate * 15+1
            self.last_live = lps.copy()
        elif self.ticker % self.server_tick_rate and not self.pause:
                self.game_tick += 1
                self.game_was_run = True
                # self.map_block.form[0][0].print_map_in_cli()

                if self.game_tick % 30 == 0 and not self.pause:
                    was_create = self.map_block.spawn_fruit()
                    loger.log(f"create fruit {was_create=}")

        if not self.pause:
            self.animation_progress = (int(self.ticker) % self.server_tick_rate) / self.server_tick_rate
        elif self.timed is not None and self.pre_pause is not None and self.timed + self.server_tick_rate * 5 <= int(self.ticker):
            self.pause = self.pre_pause
            self.pre_pause = None
            self.timed = None
        elif self.timed is not None and self.pre_pause is None and self.timed <= int(self.ticker):
            self.pre_pause = self.__select_winner__()
            print("Preload")
        elif self.timed is not None:
            pass
            # print(self.timed, int(self.ticker))
            # print("   ", self.timed is not None and self.pre_pause is None and self.timed <= int(self.ticker),
            #       self.timed is not None and self.timed + self.server_tick_rate * 5 <= int(self.ticker)
            #       )



    def main(self):
        """The main server loop iteration."""
        if self.status == "battle":
            self.buttle_update()

        for act, user_name in self.get_user_action():
            if user_name == self.server_player:
                self.server_player_update(act)
            else:
                self.client_player_update(act, user_name)
        self.__result_update()

    def __next_battle__(self):
        for player_name, player in self.players_in_game.items():
            if player_name in self.battled_user:
                player.transition_from()
            else:
                player.map_block = None

        while True:
            self.battle_index += 1
            if self.battle_index == len(self.tournament_queue) - 1:
                raise StopIteration
            l, r, a, b = self.__get_buttled__()
            print(f"{l=}, {r=}, {a=}, {b=}")
            if a == 0:
                self.tournament_queue[l] = None
            elif b == 0:
                self.tournament_queue[r] = None
            else:
                self.battled_user = [a, b]
                print(self.battled_user)
                break

        self.__load__()
        for player_name, player in self.players_in_game.items():
            player.orientation.set(1, 0)
            player.new_orientation.set(1, 0)
            if player_name in self.battled_user:
                self.__summon_user_in_battle__(player_name)
            else:
                player.set_default(
                    name=player_name,
                    map_block=self.map_block,
                    position=HALF_PLATE_SIZE_V * 10
                )
                player.dead()

    def __summon_user_in_battle__(self, player_name):
        player = self.players_in_game[player_name]
        for i in range(len(self.save.spawn_positions)):
            position, use = self.save.spawn_positions[i]
            if not use:
                player.set_default(
                    name=player_name,
                    map_block=self.save.spawn_map_block,
                    position=position + HALF_PLATE_SIZE_V
                )
                self.save.spawn_positions[i][1] = True
                break
        else:
            loger.error("Failed spawn player")

    def __load__(self):
        save = self.save_manager.saves[
            randint(0, len(self.save_manager.saves) - 1)
        ].name
        print("Load save:", save)
        self.save = self.save_manager.load_full_save(save)
        self.map_block = self.save.spawn_map_block


    def __result_update(self):
        if not self.pause and self.status == "batle":
            for user_name, player in self.players_in_game.items():
                player.update(self.game_tick)

        for user_name, player in self.players_in_game.items():
            player.was_update = False
        if self.save:
            self.save.update()

    def __get_buttled__(self):
        n = len(self.tournament_queue)
        level = 0
        start = 0

        while True:
            matches_on_level = n >> (level + 1)
            if self.battle_index < start + matches_on_level:
                break
            start += matches_on_level
            level += 1

        p = self.battle_index - start
        half = 1 << level
        block_start = p * (half << 1)

        left_idx = find_alive(
            self.tournament_queue,
            block_start,
            block_start + half
        )
        right_idx = find_alive(
            self.tournament_queue,
            block_start + half,
            block_start + 2 * half
        )

        return left_idx, right_idx, self.tournament_queue[left_idx], self.tournament_queue[right_idx]

    def __select_winner__(self) -> bool:
        l, r, p1, p2 = self.__get_buttled__()
        if self.winer[0] == '[':
            self.tournament_queue[l] = 0
            self.tournament_queue[r] = None
        elif p1 == self.winer:
            self.tournament_queue[r] = None
        elif p2 == self.winer:
            self.tournament_queue[l] = None

        if self.battle_index < len(self.players_in_game):
            try:
                self.__next_battle__()
            except StopIteration:
                return True
        self.winer = None
        return False

    def saving(self):
        ...
