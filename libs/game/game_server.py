from typing import Callable, Generator, Any


from libs.ticker import Ticker, MainTicker
# from libs.math import Position2
from . import GameStartException
from libs.save import SaveFull, MapBlock, HALF_PLATE_SIZE_V
from libs.generators import SaveCreateTest
from .entitys import Player, Enemy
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
    server_tick_rate: int
    game_tick: int
    animation_progress: float
    pause: bool
    winer: str | None
    last_live: list

    def __init__(self):
        """Initializes the game server."""
        self.load_players = {}
        self.players_in_game = {}
        self.ticker = MainTicker
        self.server_tick_rate = 30
        self.game_tick = 0
        self.animation_progress = 0.0
        self.pause = True
        self.game_was_run = False
        self.winer = None
        self.last_live = []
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
        self.max_player = len(self.save.spawn_positions)
        try:
            player =  self.summon_new_player(player_name)
        except RuntimeError as err:
            loger.error("Failed spawn server player")
            raise err
        self.players_in_game[player_name] = player

    def summon_new_player(self, name: str) -> Player:
        """Creates and initializes a new player.

        Args:
            name (str): The player's name.

        Returns:
            Player: The newly created player instance.
        """
        player = player_loader.get_new("human")
        for i in range(len(self.save.spawn_positions)):
            position, use = self.save.spawn_positions[i]
            if not use:
                player.set_default(
                        name=name,
                        map_block=self.save.spawn_map_block,
                        position=position + HALF_PLATE_SIZE_V
                )
                self.save.spawn_positions[i][1] = True
                break
        else:
            loger.error("Failed spawn player")
            raise RuntimeError("Failed spawn player")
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
        if player is not None:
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
        if any(c and c.fruit_weights is not None for row in self.map_block.form for c in row):
            self.map_block.spawn_fruit()
        loger.status("GameServer started")

    def main(self):
        """The main server loop iteration."""
        # print("="*20)
        if not self.pause:
            self.animation_progress = (int(self.ticker) % self.server_tick_rate) / self.server_tick_rate
        lps = list(self.map_block.players.keys())
        if self.max_player > 1 and len(lps) <= 1:
            self.pause = True
            self.animation_progress = 0.0
            if self.game_was_run:
                if len(lps) == 1:
                    self.winer = lps[0]
                elif len(lps) == 0:
                    self.winer = str(self.last_live)
            self.last_live = lps.copy()
        elif self.ticker % self.server_tick_rate and not self.pause:
                self.game_tick += 1
                self.game_was_run = True
                # self.map_block.form[0][0].print_map_in_cli()

                if self.game_tick % 30 == 0 and not self.pause:
                    was_create = self.map_block.spawn_fruit()
                    loger.log(f"create fruit {was_create=}")

        for act, user_name in self.get_user_action():
            player = self.players_in_game[user_name]
            if self.ticker % self.server_tick_rate and not self.pause:
                loger.log(f"Server {user_name=} {act=}")
            if user_name in lps:
                # print(f"\tRemove {user_name=}")
                lps.remove(user_name)
                # print(f"\tAfter remove {lps=}")
            player.set_changes_from_client(act, self.game_tick)


            if not self.pause:
                player.update(self.game_tick)
                # input()
            # if self.pause and self.game_was_run:
            #     print("Winner", self.winer)
            if act.action == "re_pause":
                self.pause = not self.pause
                self.game_was_run = False
            self.send_to_user(
                player.get_data_for_client(
                    self.game_tick,
                    {
                        "animation_tick": self.animation_progress,
                        "winer": self.winer,
                        "status": "buttle",
                    }),
                user_name
            )
        if not self.pause:
            # print(lps)
            for user_name in lps:
                # print(f"\n\nDop update user {user_name=}")
                if user_name in self.players_in_game:
                    # input()
                    self.players_in_game[user_name].update(self.game_tick)

        for user_name, player in self.map_block.players.items():
            player.was_update = False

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
