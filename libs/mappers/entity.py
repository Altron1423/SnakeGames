from dataclasses import dataclass

from libs.dtos import EntityToClientDTO
from libs.math import Position2, Vector2


@dataclass(frozen=True, slots=True)
class EntityToClientMapper:
    """Mapper for entity data sent to the client."""

    @staticmethod
    def dto_to_dict(dto: EntityToClientDTO) -> list:
        return [
            dto.name,
            dto.id,
            list(dto.position.tuple),
            list(dto.orientation.tuple),
            dto.color
        ]

    @staticmethod
    def dict_to_dto(data: list) -> EntityToClientDTO:
        return EntityToClientDTO(
            name=data[0],
            id=data[1],
            position=Position2(data[2]),
            orientation=Vector2(data[3]),
            color=data[4]
        )
