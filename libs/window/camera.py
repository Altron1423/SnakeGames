import pygame as pg

from typing import Callable

from ..graphics.game_interface import GameInterface
from .. import MapPlate, PLATE_SIZE, PLATE_SIZE_V
from ..game import ClientEnemy
from libs.animator_controller.entity_animator import EntityAnimator
from ..loaders.image_loader import image_loader
from ..loaders.tile_map_loader import tile_map_loader
from ..math import Size2, Position2, Vector2


def rect(position: Position2, size: Size2) -> tuple[int, int, int, int]:
    """Converts Position2 and Size2 to a tuple of (x, y, width, height) for pygame.

    Args:
        position (Position2): The top-left position.
        size (Size2): The size of the rectangle.

    Returns:
        tuple[int, int, int, int]: A tuple representing the rectangle.
    """
    return position.x, position.z, size.x, size.z


def get_sign(x: int | float) -> int:
    """Returns the sign of a number.

    Args:
        x (int | float): The number to get the sign of.

    Returns:
        int: 1 if positive, -1 if negative, 0 if zero.
    """
    if x > 0:
        return 1
    elif x < 0:
        return -1
    return 0


def get_name(map_plate: tuple[MapPlate, int] | None) -> str | None:
    """Gets the name (texture) of a map plate if it is on layer 2.

    Args:
        map_plate (tuple[MapPlate, int] | None): A tuple containing the MapPlate and its layer, or None.

    Returns:
        str | None: The texture name of the plate, or None if not applicable.
    """
    if map_plate is not None and map_plate[0].layer == 2:
        return map_plate[0].texture
    return None


def gen_size_plates(start_plate: Position2, end_plate: Position2):
    """Generates a range of positions for plates.

    Args:
        start_plate (Position2): The starting position.
        end_plate (Position2): The ending position.

    Yields:
        Position2: The next plate position.
    """
    for z in range(start_plate.z, end_plate.z + 1):
        for x in range(start_plate.x, end_plate.x + 1):
            yield Position2(x, z)


class Camera:
    """Controls the view of the game world, including position, scale, and tile management.

    Attributes:
        window_plate_size (Size2): The size of a single plate in window units.
        window_plate_size_range (Size2): The range of plates visible in the window.
        center_pos (Position2): The center position of the view.
        count_plate_width (int): The number of plates horizontally.
        count_plate_height (int): The number of plates vertically.
        plate_size (Size2): The size of a single plate.
        surface_size (Size2): The size of the camera surface.
        scale (float): The scale factor of the camera.
        scaled_collision (Size2): The scaled collision size of the player.
        save_zone (Size2): The size of the save zone.
        surface (pg.Surface): The camera surface.
        window (Window): The window instance.
        target_position (Position2): The target position for the camera to move towards.
        position (Position2): The current position of the camera.
        player ("Player"): The player instance.
        # player_animator (EntityAnimator): The animator for the player.
        entities (dict[str, ClientEnemy]): A dictionary of entities currently in view.
        was_new (bool): Flag indicating if the world state has changed.
        first_plate (Position2): The first plate position in the current view.
        end_plate (Position2): The last plate position in the current view.
        map (list[list[None | tuple[MapPlate, int]]]): The current map data structure.
    """
    window_plate_size: Size2
    window_plate_size_range: Size2
    center_pos: Position2

    # Visible columns, from the widest view to the closest.
    ZOOM_LEVELS = (60, 50, 40, 30, 24, 20, 16, 14, 12, 10, 8)
    DEFAULT_COLUMNS = 12
    count_plate_width: int = DEFAULT_COLUMNS
    count_plate_height: int
    plate_size: Size2
    surface_size: Size2

    scale: float
    scaled_collision: Size2 = Size2(0, 0)
    save_zone: Size2
    surface: pg.Surface
    window: GameInterface
    target_position: Position2
    position: Position2
    player: "Player"
    entities: dict[str, ClientEnemy]
    was_new: bool = False
    animation_tick: int = 0

    get_info_positon: Callable[[Position2], tuple[Position2 | Vector2, MapPlate, int]]

    first_plate: Position2
    end_plate: Position2
    map: list[
        list[
            None | tuple[
                MapPlate, int
            ]
        ]
    ]

    snapshot_cache: list
    cache_background: pg.Surface | None


    def __init__(self, window: GameInterface, func: Callable[[Position2], tuple[Position2 | Vector2, MapPlate, int]]):
        """Initializes the Camera.

        Args:
            window (Window): The window instance.
            player ("Player"): The player instance.
            player_animator (EntityAnimator): The animator for the player.
        """
        self.window = window
        self.get_info_positon = func
        self.entities = {}
        self.target_position = self.position = Position2()
        self.set_surface_size()
        self.save_zone = Size2(200, 200)
        self.snapshot_cache = []
        self.cache_background = None

    @property
    def zoom_percent(self):
        return round(100 * self.DEFAULT_COLUMNS / self.count_plate_width)

    def zoom(self, steps: int):
        index = self.ZOOM_LEVELS.index(self.count_plate_width)
        target = max(0, min(len(self.ZOOM_LEVELS) - 1, index + steps))
        if target != index:
            self.count_plate_width = self.ZOOM_LEVELS[target]
            self.set_surface_size()

    def draw(self):
        """Draws the camera surface, including the map and entities.
        """
        shift = self.position * self.scale % self.plate_size - self.pixel_offset
        for i_pos in gen_size_plates(self.first_plate, self.end_plate):
            pos = i_pos * self.plate_size - shift
            data = self.get_plate(i_pos)
            if data is not None:
                map_plate, height = data
                pos_plate_draw = rect(
                    pos,
                    self.plate_size
                )
                if map_plate.layer == 1:
                    if map_plate.texture is not None:
                        surf = image_loader.get(map_plate.texture)
                        if surf is not None:
                            surf = pg.transform.scale(surf, self.plate_size.tuple)
                            self.surface.blit(surf, pos.tuple)
                    else:
                        pg.draw.rect(self.surface, map_plate.color, pos_plate_draw)

        for i_pos in gen_size_plates(self.first_plate, self.end_plate+1):
            data = self.get_tile(i_pos)
            if data[0][0] or data[0][1] or data[1][0] or data[1][1]:
                surf = tile_map_loader.get(data)
                pos = i_pos * self.plate_size - shift - self.plate_size // 2
                if surf is not None:
                    surf = pg.transform.scale(surf, self.plate_size.tuple)
                    self.surface.blit(surf, pos.tuple)
                else:
                    pos_plate_draw = rect(
                        pos,
                        self.plate_size
                    )
                    pg.draw.rect(self.surface, (255, 0, 0), pos_plate_draw, 2)

    def _draw_animated_entity(self, entity: ClientEnemy, animation_tick: float | None = None):
        """Draws one client entity using its own EntityAnimator."""
        position = (
            self.screen_center
            + (entity.position - self.position) * self.scale
        )
        surface = entity.get_surface(animation_tick)
        if surface is not None:
            rect = surface.get_rect(center=position.tuple)
            # rect = surface.get_rect(center=(position - entity.orientation * PLATE_SIZE * self.scale * animation_tick).tuple)
            self.surface.blit(surface, rect)
            if entity.name and entity.name.strip():
                # return rect
                return surface.get_rect(center=(position + entity.orientation * PLATE_SIZE * self.scale * (animation_tick - 0.5)).tuple)

    def draw_entity(self, entity: ClientEnemy, animation_tick: float | None = None):
        """Draws a remote entity and each of its body segment entities."""
        return self._draw_animated_entity(entity, animation_tick)

    def draw_entities(self, animation_tick: float | None = None):
        labels = []
        for entity in self.entities.values():
            head = self.draw_entity(entity, animation_tick)
            if head is not None and head.colliderect(self.surface.get_rect()):
                labels.append((entity.name, head))
        # Draw after the segments so they cannot cover the text.
        for name, head in labels:
            label = self.name_font.render(name, True, "black")
            self.surface.blit(label, label.get_rect(midbottom=(head.centerx, head.top - 3)))

    def get_surface(self):
        return self.surface

    def set_new_target_position(self, position: Position2):
        self.target_position = position

    def set_position(self, position: Position2):
        self.target_position = position.copy()
        self.position = position.copy()

    def move_on(self) -> Position2:
        """Calculates the movement vector from the current position to the target position.

        Returns:
            Position2: The movement vector.
        """
        move_on = (self.target_position - self.position) // 10
        return move_on

    def update_map(self):
        """Updates the local map representation by fetching plates around the player.
        """
        self.map = [
            [None] * (self.window_plate_size_range.x + 2)
            for _ in range(self.window_plate_size_range.z + 2)
        ]

        first_plate = None
        end_plate = None

        for i_pos in Position2(-1, -1) + (self.window_plate_size_range + Vector2(1, 1)):
            plate_position = self.position + (i_pos - self.center_pos) * PLATE_SIZE_V
            try:
                _, map_plate, height = self.get_info_positon(plate_position)
                if first_plate is None:
                    first_plate = i_pos
                end_plate = i_pos
                self.add_tile(i_pos, (map_plate, height))
            except:
                ...

        self.first_plate = first_plate
        self.end_plate = end_plate

    def update(self):
        """Updates the camera position, surface, and map.
        """
        self.position += self.move_on()

        if self.surface_size != self.window.surface_size:
            self.set_surface_size()
        self.surface.fill((0, 0, 0))

        if self.was_new:
            self.__update_entities__()
        if self.cache_background is None or self.snapshot_cache != [self.position, self.count_plate_width, self.surface_size]:
            self.update_map()
            self.draw()
            self.cache_background = self.surface.copy()
            self.snapshot_cache = [self.position, self.count_plate_width, self.surface_size]
        else:
            self.surface = self.cache_background.copy()
        self.draw_entities(self.animation_tick)

    def add_tile(self, position: Position2, map_plate: tuple):
        """Adds a tile to the map at the specified position.

        Args:
            position (Position2): The position to add the tile.
            map_plate (tuple): The tile data.
        """
        position += 1
        self.map[position.z][position.x] = map_plate

    def get_plate(self, position: Position2) -> tuple[MapPlate, int] | None:
        """Gets the map plate data at the specified position.

        Args:
            position (Position2): The position to query.

        Returns:
            tuple[MapPlate, int] | None: The plate data, or None if not found.
        """
        position += 1
        return self.map[position.z][position.x]

    def get_tile(self, position: Position2) -> tuple[
        tuple[
            None | str, None | str
        ],
        tuple[
            None | str, None | str
        ]
    ]:
        """Gets the tiles around a specified position.

        Args:
            position (Position2): The position to query.

        Returns:
            tuple: A nested tuple structure containing the surrounding tile data.
        """
        position -= 1
        return (
            (get_name(self.get_plate(position                )), get_name(self.get_plate(position+Position2(1, 0)))),
            (get_name(self.get_plate(position+Position2(0, 1))), get_name(self.get_plate(position+Position2(1, 1)))),
        )

    def set_surface_size(self):
        """Sets the camera surface size and recalculates plate-related dimensions.
        """
        self.surface_size = self.window.surface_size
        if not hasattr(self, "surface") or self.surface.get_size() != self.surface_size.tuple:
            self.surface = pg.Surface(self.surface_size.tuple)
        plate_size = max(1, self.surface_size.x // self.count_plate_width)
        self.plate_size = Size2(plate_size, plate_size)
        self.count_plate_height = self.surface_size.z // plate_size + 1
        columns = (self.surface_size.x + plate_size - 1) // plate_size
        self.window_plate_size = Size2(columns, self.count_plate_height)
        self.window_plate_size_range = self.window_plate_size + 2
        self.scale = self.plate_size.x / PLATE_SIZE
        self.name_font = pg.font.SysFont("arial", int(16 * self.scale), bold=True)
        # Align the tile grid and entities to the same pixel, even for odd viewport sizes.
        self.center_pos = self.window_plate_size // 2
        self.screen_center = Vector2(self.surface_size.x // 2, self.surface_size.z // 2)
        self.pixel_offset = self.screen_center - self.plate_size * self.center_pos

        self.__update_entities__()

    def __update_entities__(self):
        """Updates the scale for all entities in the view.
        """
        for entity in self.entities.values():
            entity.set_scale(self.scale)
        self.was_new = False
