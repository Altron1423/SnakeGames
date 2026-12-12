from typing import Callable, Generator, Any

from libs.ticker import Ticker, MainTicker
from libs.math import Position2
from . import GameStartException
from libs.save import SaveFull, MapBlock, PLATE_SIZE
from libs.generators import SaveCreateTest
from .entitys import Player, Enemy, Entity, Fruit
from .. import GameDataToClientDTO, GameDataToServerDTO
from ..Loger import loger
from ..loaders.entity_loader import player_loader


class GameServer:
    """Manages the game server-side execution, including player connections, entity updates, and saving game state.

    Attributes:
        save (SaveFull): Instance for managing game state persistence.
        get_user_action (Callable[[], Generator[tuple[GameDataToServerDTO, str], Any, None]]): Function to get player actions.
        send_to_user (Callable[[GameDataToClientDTO, str], None]): Function to send data to users.
        load_players (dict[str, Player]): Dictionary of all loaded player objects.
        players_in_game (dict[str, Player]): Dictionary of players currently in the game.
    """
    save: SaveFull
    map_block: MapBlock
    get_user_action:  Callable[
        [], Generator[
            tuple[GameDataToServerDTO, str],
            Any, None
        ]
    ]
    send_to_user: Callable[[GameDataToClientDTO, str], None]
    load_players: dict[str, Player]
    players_in_game: dict[str, Player]
    ticker: Ticker
    game_tick: int
    pause: bool

    def __init__(self):
        """Initializes the game server."""
        self.load_players = {}
        self.players_in_game = {}
        self.ticker = MainTicker
        self.game_tick = 0
        self.pause = True
        loger.status("GameServer loaded complete")

    def set_game_data(
            self, save_full: SaveFull,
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
        self.save = save_full
        if self.save.need_created():
            SaveCreateTest.create(self.save)
        self.get_user_action = get_user_action
        self.send_to_user = send_to_user
        player =  self.summon_new_player(player_name)
        self.players_in_game[player_name] = player

    def summon_new_player(self, name: str) -> Player:
        """Creates and initializes a new player.

        Args:
            name (str): The player's name.

        Returns:
            Player: The newly created player instance.
        """
        player = player_loader.get_new("human")
        player.set_default(
                name=name,
                map_block=self.save.spawn_map_block,
                position=self.save.spawn_position + Position2(PLATE_SIZE, PLATE_SIZE) // 2
        )
        self.load_players[name] = player
        return player

    def player_connect(self, name: str) -> Player:
        """Handles a player connection.

        Args:
            name (str): The player's name.

        Returns:
            Player: The connected player instance.
        """
        player = self.load_players.get(name)
        if player is None:
            player = self.summon_new_player(name)
        else:
            player.connect()
        self.players_in_game[name] = player
        return player

    def player_disconnect(self, name: str):
        """Handles a player disconnection.

        Args:
            name (str): The player's name.
        """
        player = self.load_players.get(name)
        player.disconnect()
        self.players_in_game.pop(name)

    def start(self):
        """Starts the server.

        Raises:
            GameStartException: If the save object is not set.
        """
        if not self.save:
            raise GameStartException()
        self.map_block = self.save.spawn_map_block
        loger.status("GameServer started")

    def __print_map_in_cli__(self):
        ch: "MapChunk" = self.map_block.form[0][0]
        ls = 0
        line_count = 2 + 2
        mp = [[] for _ in range(ch.size.z * line_count)]
        for pos in ch.size:
            p = ch.get_plate(pos)
            lst = list(map(lambda x: str(x).split(".")[4][:-1], p.entities))
            for c, l in enumerate([str(p)] + lst + [""] * (line_count - len(lst) - 2)):
                if len(l) > 0 and l[0] == "<":
                    if p.name == "test_plate1":
                        s = f"|{l:<42}|"
                    elif p.name == "test_plate2":
                        s = f"|{l:>42}|"
                    else:
                        s = f"|{l:^42}|"
                else:
                    s = f"|{l:^42}|"
                mp[pos.z * line_count + c].append(s)
                if c == 0:
                    ls += len(s)
            if pos.x == 0:
                mp[(pos.z + 1) * line_count - 1] = [f"{"=" * ls}"]
                ls = 0
        for line in mp:
            for column in line:
                print(column, end="")
            print()
        print("\n\n")

    def main(self):
        """The main server loop iteration."""
        if self.ticker % 12 and not self.pause:
            self.game_tick += 1

            # self.__print_map_in_cli__()

            if self.game_tick % 50 == 0 and not self.pause:
                was_create = self.map_block.add_fruit(Fruit("fruits"))
                loger.log(f"create fruit {was_create=}")
        for act, user_name in self.get_user_action():
            player = self.players_in_game[user_name]
            # loger.log(f"Server {user_name=} act.move={act.move}")

            player.set_changes_from_client(act, self.game_tick)


            if not self.pause:
                player.update(self.game_tick)
            if act.action == "re_pause":
                self.pause = not self.pause
            elif act.action == "1":
                self.summon_enemyTESTING(player)
            self.send_to_user(
                player.get_data_for_client(self.game_tick),
                user_name
            )

        self.save.update()

    def saving(self):
        """Saves the current game state."""
        self.save.saving()
        loger.status("GameMain saving")

    def summon_enemyTESTING(self, player: Player) -> None:
        """Spawns a test enemy near a player.

        Args:
            player (Player): The player near which to spawn the enemy.
        """
        enemy = Enemy()
        enemy.position = player.position + 0
        player.map_block.add_entity(enemy)

    def register_entity_in_world(self, entity: Entity) -> None:
        """Registers an entity in the world.
        Args:
            entity (Entity): The entity to register.
        """
        entity.map_block.add_entity(entity)
