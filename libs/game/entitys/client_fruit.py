from libs import EntityToClientDTO, entity_animator_loader
from libs.animator_controller import EntityAnimator
from .fruit import Fruit


class ClientFruit(Fruit):
    """Client-side representation of a fruit.

    Handles visual rendering and animator updates for fruit entities.
    """

    entity_type: str = "ClientFruit"
    animator: EntityAnimator | None

    def __init__(self, bonus_type: str = "growth", ):
        """Initializes a new ClientFruit instance.

        Args:
            bonus_type (str): The type of bonus this fruit provides. Defaults to "growth".
        """
        super().__init__(bonus_type)
        self.animator = entity_animator_loader.get_new(self.animator_name)

    def update_from_server(self, data: EntityToClientDTO, animation_tick: int = 0):
        """Updates the fruit's state from server data.

        Args:
            data (EntityToClientDTO): The server data containing fruit information.
        """
        self.__move_on_positions__(data.position)
        if self.animator is not None:
            self.animator.set_type("idle")

    def set_scale(self, scale: float):
        """Sets the scale factor for the fruit's visual representation.

        Args:
            scale (float): The scale factor to apply.
        """
        if self.animator is not None:
            self.animator.set_scale(scale)

    def get_surface(self, animation_tick: int | None = None):
        """Gets the current surface for rendering the fruit.

        Returns:
            pygame.Surface | None: The current animation frame surface, or None if no animator.
        """
        if self.animator is None:
            return None
        return self.animator.get_surface(animation_tick)
