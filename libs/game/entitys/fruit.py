from typing import Literal
from libs.animator_controller import EntityAnimator
from libs.loaders import entity_animator_loader
from .item import Item


BonusType = Literal["growth"]
BONUS_TEXTURE_MAP: dict[BonusType, str] = {
    "growth": "fruit_growth",
}
BONUS_SCORE_MAP: dict[BonusType, int] = {
    "growth": 100,
}


class Fruit(Item):
    """Represents a fruit in the game with bonus effects.

    Each fruit has a bonus type that determines its effect on the player.
    Currently supports: growth (increase snake length by 1).
    """
    entity_type: str = "Fruit"
    bonus_type: BonusType
    scored: int
    animator_name: str

    def __init__(self, bonus_type: BonusType = "growth"):
        """Initializes a new Fruit instance with a specific bonus type.

        Args:
            bonus_type (BonusType): The type of bonus this fruit provides. Defaults to "growth".
        """
        super().__init__()
        self.bonus_type = bonus_type
        self.scored = BONUS_SCORE_MAP.get(bonus_type, 100)
        self.animator_name = BONUS_TEXTURE_MAP.get(bonus_type, "fruit_growth")

    def get_animator(self) -> EntityAnimator | None:
        """Retrieves the animator for this fruit's visual representation.

        Returns:
            EntityAnimator | None: The animator object if found, otherwise None.
        """
        return entity_animator_loader.get_new(self.animator_name)
