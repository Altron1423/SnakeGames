from libs import PLATE_SIZE, EntityToClientDTO, MapBlock
from libs.dtos import (
    ClientPlayerDTO,
    GameDataToServerDTO,
    GameDataToClientDTO,
    PlayerLoadDTO,
)
from libs.math import Position2, Vector2
from .entity import Entity
from .snake_segment import SnakeSegment


class Player(Entity):
    """Server-side snake head and owner of its body segments."""

    entity_type: str = "Player"
    was_selected: bool = False
    was_update: bool = False
    free_moving: bool = False
    last_game_tick: int = 0
    last_input_game_tick: int = -1
    new_orientation: Vector2
    color: str
    last_map_block: MapBlock | None

    self_segments: list[int]

    body: list[SnakeSegment]

    INITIAL_LENGTH = 4

    def __init__(self):
        super().__init__()
        self.speed = PLATE_SIZE
        self.orientation = self.new_orientation = Vector2(1, 0)
        self.body = []
        self.self_segments = []
        self.last_game_tick = 0
        self.last_input_game_tick = -1
        self.was_selected = False
        self.was_update = False
        self.last_map_block = None
        self.color = ""

    def _create_segment(
        self,
        position: Position2,
        orientation: Vector2,
    ) -> SnakeSegment:
        """Creates a body entity attached to this player's map block."""
        segment = SnakeSegment(self, orientation, self.color).set_default(
            name="",
            map_block=self.map_block,
            position=position,
        )
        return segment

    def set_default(self, name: str, map_block: MapBlock, position: Position2):
        """Initializes the head and creates the remaining starting segments."""
        super().set_default(name, map_block, position)

        if self.entity_type != "Player":
            return
        self._is_dead = False
        self.was_selected = False
        self.last_game_tick = 0
        self.last_input_game_tick = -1

        self.body = [
            self._create_segment(
                self.position - self.orientation * self.speed * index,
                self.orientation,
            )
            for index in range(1, self.INITIAL_LENGTH)
        ]
        if len(self.body) > 0:
            self.body[-1].color = f"{self.color}:t"

        self.self_segments = [segment.id for segment in self.body]
        return self

    def transition_to(self, map_block: MapBlock):
        """Transitions the entity to a new map block.

        Args:
            map_block (MapBlock): The target map block.
        """
        super().transition_to(map_block)
        map_block.add_player(self)

    def transition_from(self) -> bool:
        """Removes the entity from the current map block."""
        super().transition_from()
        if self.map_block is not None:
            self.map_block.remove_player(self)

    def set_changes_from_client(
        self,
        dto: GameDataToServerDTO,
        game_tick: int | None = None,
    ):
        """Accepts at most one cardinal direction change during a game tick."""
        if game_tick is not None and game_tick != self.last_input_game_tick:
            self.was_selected = False
            self.last_input_game_tick = game_tick
            self.orientation = self.new_orientation

        if dto.action != "select" or self.was_selected:
            return

        requested = dto.move
        is_cardinal = (
            (requested.x in (-1, 1) and requested.z == 0)
            or (requested.z in (-1, 1) and requested.x == 0)
        )
        if not is_cardinal:
            return

        # A snake cannot reverse directly into its own neck.
        if self.orientation == requested * -1:
            return

        # The DTO vector is not mutated or reused by the caller.
        self.new_orientation = requested
        self.was_selected = True

    def dead(self):
        self.last_map_block = self.map_block
        self.map_block.remove_player(self)
        super().dead()
        for segment in self.body:
            segment.dead()

    def update(self, game_tick: int):
        """Moves the head once and makes each segment follow its predecessor."""
        if self.last_game_tick == game_tick:
            return
        if self._is_dead:
            return
        if self.was_update:
            return

        self.last_game_tick = game_tick


        previous_head_position = self.position.copy()
        previous_body_positions = [
            segment.position for segment in self.body
        ]
        previous_tail_orientation = (
            self.body[-1].orientation.copy()
            if self.body
            else self.orientation.copy()
        )

        move_result, interacted_entity = self.__move_plate__()
        if move_result < 0:
            print("KABOOM!!", self.name, interacted_entity)
            self.dead()
            if interacted_entity is not None:
                main = interacted_entity.get_main_class()
                if main == interacted_entity:
                    if main.was_update or main.orientation == self.orientation * -1:
                        main.dead()
                        return

                main.add_xp(666)
            return

        for index in range (len(self.body)-1, -1, -1):
            segment = self.body[index]
            new_segment_position = (
                previous_head_position
                if index == 0
                else previous_body_positions[index - 1]
            )

            segment.__move_on_positions__(new_segment_position)
            if index - 1 >= 0:
                s = self.body[index-1]
            else:
                s = self
            if segment.orientation.manhattan != 1:
                if abs(segment.orientation.x) == 2:
                    segment.orientation = Vector2(segment.orientation.x // 2, 0)
                elif abs(segment.orientation.z) == 2:
                    segment.orientation = Vector2(0, segment.orientation.z // 2)
                else:
                    print("ERROR ORIENTATION", segment.orientation)
                    segment.orientation = Vector2(0, 0)
            if segment.orientation != s.orientation:
                if s.orientation.manhattan == 1:
                    segment.orientation += s.orientation * 2
                else:
                    segment.orientation = s.orientation.copy()



        if move_result == 1 and interacted_entity is not None:
            print("EAT!!", self.name, interacted_entity)
            self.add_xp(interacted_entity.scored)

            interacted_entity.dead()

            # The new tail occupies the cell the old tail just left.
            new_tail_position = (
                previous_body_positions[-1]
                if previous_body_positions
                else previous_head_position
            )

            if len(self.body) > 0:
                self.body[-1].color = self.color
            self.body.append(
                self._create_segment(
                    new_tail_position,
                    previous_tail_orientation,
                )
            )
            self.body[-1].color = f"{self.color}:t"

            self.self_segments.append(self.body[-1].id)

            print([e.color for e in self.body])
            print("Grow finish")

        self.was_update = True

    def __lvl_up__(self) -> None:
        super().__lvl_up__()
        print("PLAYER UP!")

    def get_data_for_client(self, game_tick, data:dict) -> GameDataToClientDTO:
        """Builds the full state sent to this player's client."""
        if self._is_dead:
            name = self.last_map_block.name
        elif self.map_block is None:
            name = ""
        else:
            name = self.map_block.name
        if self.map_block is not None or self.last_map_block is not None:
            entities = self.last_map_block.get_entity_dto if self._is_dead else self.map_block.get_entity_dto
        else:
            entities = []
        return GameDataToClientDTO(
            game_tick=game_tick,
            map_block=name,
            entities=entities,
            player=self.__player_data__,
            position=self.position,
            data={
                **data,
            },
        )

    def get_light_data(self) -> EntityToClientDTO:
        """Provides this player and its segment entities to other clients."""
        return EntityToClientDTO(
            class_type=self.entity_type,
            name=self.name,
            id=self.id,
            position=self.position,
            orientation=self.orientation,
            color=self.color,
        )

    def disconnect(self):
        """Removes the player from the current map block."""
        if self.map_block is not None:
            self.transition_from()

    def connect(self):
        """Adds the player to the current map block."""
        if self.map_block is not None:
            self.map_block.players_in_game.append(self)

    def get_near_entity(self, max_range: int) -> dict[str, int]:
        """Retrieves nearby entities within a certain range."""
        return self.map_block.get_near_entity(self.name, max_range)

    @classmethod
    def load_from_config(cls, dto: PlayerLoadDTO) -> "Player":
        """Loads the player's progression settings."""
        return super().load_from_config(dto)

    @property
    def __player_data__(self) -> ClientPlayerDTO:
        """Prepares the local player's state and segment entities for the client."""
        segments = [] if self._is_dead else self.self_segments
        return ClientPlayerDTO(
            name=self.name,
            id=self.id * (-1 if self._is_dead else 1),
            xp=self.xp,
            self_segments=segments,
            lvl=self.lvl,
        )

    def __copy__(self) -> "Player":
        """Creates a player copy with independent body segment entities."""
        player: Player = super().__copy__()
        player.map_block = self.map_block
        player.was_selected = self.was_selected
        player.last_game_tick = self.last_game_tick
        player.last_input_game_tick = self.last_input_game_tick
        player.body = [segment.__copy__() for segment in self.body]
        return player