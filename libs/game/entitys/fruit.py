from typing import Literal

from .item import Item


BonusType = Literal["fruits"]
BONUS_TEXTURE_MAP: dict[BonusType, str] = {
    "fruits": "fruits",
}
BONUS_SCORE_MAP: dict[BonusType, int] = {
    "fruits": 1000,
}


class Fruit(Item):
    """Server-side fruit entity."""

    entity_type: str = "Fruit"
    bonus_type: BonusType
    scored: int
    animator_name: str

    def __init__(self, bonus_type: BonusType = "fruits"):
        super().__init__()
        self.bonus_type = bonus_type
        self.scored = BONUS_SCORE_MAP[bonus_type]
        self.animator_name = BONUS_TEXTURE_MAP[bonus_type]

    @property
    def color(self):
        return self.animator_name
