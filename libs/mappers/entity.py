from dataclasses import dataclass

from libs.dtos import EntityToClientDTO
from libs.math import Position2, Vector2


@dataclass(frozen=True, slots=True)
class EntityToClientMapper:
    """Mapper for entity data sent to the client."""

    @staticmethod
    def dto_to_dict(dto: EntityToClientDTO) -> list:
        return [
            dto.class_type,
            dto.name,
            dto.id,
            list(dto.position.tuple),
            list(dto.orientation.tuple),
            dto.color
        ]

    @staticmethod
    def dict_to_dto(data: list) -> EntityToClientDTO:
        return EntityToClientDTO(
            class_type=data[0],
            name=data[1],
            id=data[2],
            position=Position2(data[3]),
            orientation=Vector2(data[4]),
            color=data[5]
        )
