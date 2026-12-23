from dataclasses import dataclass

from libs.dtos import PlayerLoadDTO, ClientPlayerDTO
from libs.math import Position2, Vector2
from .entity import EntityToClientMapper


@dataclass(frozen=True, slots=True)
class PlayerLoadMapper:
    """Mapper for player load data."""

    @staticmethod
    def dto_to_dict(dto: PlayerLoadDTO) -> dict[str, str | dict | int | float]:
        return {
            "race": dto.race,
            "attributes": dto.attributes,
            "to_first_lvlup": dto.to_first_lvlup,
            "raising_xp": dto.raising_xp,
            "xp_boost": dto.xp_boost,
        }

    @staticmethod
    def dict_to_dto(data: dict) -> PlayerLoadDTO:
        return PlayerLoadDTO(
            race=data["race"],
            attributes=data["attributes"],
            to_first_lvlup=data["to_first_lvlup"],
            raising_xp=data["raising_xp"],
            xp_boost=data["xp_boost"],
        )


@dataclass(frozen=True, slots=True)
class ClientPlayerMapper:
    """Mapper for player state transferred from the server to a client."""

    @staticmethod
    def dto_to_dict(dto: ClientPlayerDTO) -> list:
        return [
            dto.name,
            dto.id,
            str(dto.xp),
            dto.self_segments,
            dto.lvl,
        ]

    @staticmethod
    def dict_to_dto(data: list) -> ClientPlayerDTO:
        from libs import ProgressBar

        return ClientPlayerDTO(
            name=data[0],
            id=data[1],
            xp=ProgressBar.init_from_str(data[2]),
            self_segments=data[3],
            lvl=data[3],
        )
