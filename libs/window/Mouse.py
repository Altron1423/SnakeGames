from __future__ import annotations
import pygame as pg
from libs.math import Position2


class Mouse:
    """Manages mouse interaction and position tracking across multiple screens.

    Attributes:
        mouse (pg.mouse): The Pygame mouse module.
        absolute (Position2): The absolute mouse position on the screen.
        position_on_screen (Position2): The mouse position relative to the main screen.
        shift_main_screen (Position2): The shift applied to the mouse position for the main screen.
        scale (int): The scaling factor for the mouse position.
        address_data (dict[str, Screen]): A mapping of screen names to their Screen data.
    """


    mouse: pg.mouse
    absolute: Position2
    position_on_screen: Position2
    shift_main_screen: Position2
    scale: int
    address_data: dict[str, Screen]

    def __init__(self):
        """Initializes the Mouse instance with default values.
        """
        self.mouse = pg.mouse
        self.absolute = Position2(-1, -1)
        self.position_on_screen = Position2(-1, -1)
        self.shift_main_screen = Position2(0, 0)
        self.scale = 1
        self.address_data = {}

    def set_absolute(self, position: Position2):
        """Sets the absolute mouse position and updates the on-screen position.

        Args:
            position (Position2): The new absolute mouse position.
        """
        self.absolute = position
        self.position_on_screen = (self.absolute - self.shift_main_screen) // self.scale

    def update(self):
        """Updates the mouse position based on current mouse state.
        """
        if self.mouse.get_focused():
            self.set_absolute(self.__get_mouse_position__())
        else:
            self.set_absolute(Position2(-1, -1))

    def get_position(self, address_screen: str = "main"):
        """Gets the mouse position for a specific screen address.

        Args:
            address_screen (str): The screen address to get the position for. Defaults to "main".

        Returns:
            Position2: The mouse position for the given address.
        """
        if address_screen == "main":
            position = self.position_on_screen
        elif address_screen in self.address_data.keys():
            scale = self.address_data[address_screen].scale
            shift = self.address_data[address_screen].shift
            position = (self.position_on_screen - shift) // scale
        else:
            position = Position2(-1, -1)

        return position

    def add_address(self, address, data):
        """Adds a new screen address with the provided parameters.

        Args:
            address (str): The name of the new address.
            data (dict): Parameters to initialize the Screen object.
        """
        screen = self.Screen()
        screen.set_parameters(**data)
        self.address_data[address] = screen

    def __get_mouse_position__(self):
        """Gets the current mouse position from pygame.

        Returns:
            Position2: The current mouse position.
        """
        return Position2(*self.mouse.get_pos())

    class Screen:
        """Represents the mouse state for a specific screen.

        Attributes:
            shift (Position2): The shift applied to the screen.
            scale (int): The scale factor for the screen.
            scaling (bool): Whether the screen is currently scaling.
        """
        shift: Position2
        scale: int
        scaling: bool

        def __init__(self):
            """Initializes the Screen instance with default values.
            """
            self.shift = Position2(0, 0)
            self.scale = 1
            self.scaling = False

        def set_parameters(self, shift: Position2 = None, scale: int = None, scaling: bool = None):
            """Sets the parameters for the screen.

            Args:
                shift (Position2, optional): The shift to set. Defaults to None.
                scale (int, optional): The scale to set. Defaults to None.
                scaling (bool, optional): The scaling state to set. Defaults to None.
            """
            if shift is not None:
                self.shift = shift
            if scale is not None:
                self.scale = scale
            if scaling is not None:
                self.scaling = scaling
