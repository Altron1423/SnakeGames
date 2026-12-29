from dataclasses import dataclass

from libs import Version
from libs.mappers import ClientPlayerMapper
from libs.dtos import (
    ConnectServerDTO, ConnectClientDTO,
    GameDataToServerDTO, GameDataToClientDTO,
)
from libs.mappers.entity import EntityToClientMapper
from libs.math import Position2, Vector2


@dataclass(frozen=True, slots=True)
class ConnectServerMapper:
    """Mapper for server connection data.

    This class provides static methods to convert between ConnectServerDTO
    and dictionary representations.
    """

    @staticmethod
    def dto_to_dict(dto: ConnectServerDTO) -> dict[str, str]:
        """Converts a ConnectServerDTO to a dictionary.

        Args:
            dto (ConnectServerDTO): The server connection data DTO.

        Returns:
            dict[str, str]: A dictionary representation of the server connection data.
        """
        return {
            "version": str(dto.version),
            "name": dto.name,
        }

    @staticmethod
    def dict_to_dto(data: dict) -> ConnectServerDTO:
        """Converts a dictionary to a ConnectServerDTO.

        Args:
            data (dict): The dictionary containing server connection data.

        Returns:
            ConnectServerDTO: The reconstructed ConnectServerDTO.
        """
        return ConnectServerDTO(
            name=data["name"],
            version=Version(data["version"]),
        )

@dataclass(frozen=True, slots=True)
class ConnectClientMapper:
    """Mapper for client connection data.

    This class provides static methods to convert between ConnectClientDTO
    and dictionary representations.
    """

    @staticmethod
    def dto_to_dict(dto: ConnectClientDTO) -> dict[str, str]:
        """Converts a ConnectClientDTO to a dictionary.

        Args:
            dto (ConnectClientDTO): The client connection data DTO.

        Returns:
            dict[str, str]: A dictionary representation of the client connection data.
        """
        return {
            "version": str(dto.version),
            "name": dto.name,
            "password": dto.password
        }

    @staticmethod
    def dict_to_dto(data: dict) -> ConnectClientDTO:
        """Converts a dictionary to a ConnectClientDTO.

        Args:
            data (dict): The dictionary containing client connection data.

        Returns:
            ConnectClientDTO: The reconstructed ConnectClientDTO.
        """
        return ConnectClientDTO(
            name=data["name"],
            version=Version(data["version"]),
            password=data["password"]
        )

@dataclass(frozen=True, slots=True)
class GameDataToServerMapper:
    """Mapper for game data sent to the server.

    This class provides static methods to convert between GameDataToServerDTO
    and dictionary representations.
    """

    @staticmethod
    def dto_to_dict(dto: GameDataToServerDTO) -> dict[str, str | float | int |  None]:
        """Converts a GameDataToServerDTO to a dictionary.

        Args:
            dto (GameDataToServerDTO): The game data DTO.

        Returns:
            dict[str, str]: A dictionary representation of the game data.
        """
        return {
            "game_tick": dto.game_tick,
            "move": str(dto.move),
            "action": dto.action
        }

    @staticmethod
    def dict_to_dto(data: dict[str, list[float | int] | float | int | str]) -> GameDataToServerDTO:
        """Converts a dictionary to a GameDataToServerDTO.

        Args:
            data (dict[str, list[float] | float | str]): The dictionary containing game data.

        Returns:
            GameDataToServerDTO: The reconstructed GameDataToServerDTO.
        """
        return GameDataToServerDTO(
            game_tick=data["game_tick"],
            move=Vector2(data["move"]),
            action=data["action"]
        )

@dataclass(frozen=True, slots=True)
class GameDataToClientMapper:
    """Mapper for game data sent to the client.

    This class provides static methods to convert between GameDataToClientDTO
    and dictionary representations.
    """

    @staticmethod
    def dto_to_dict(dto: GameDataToClientDTO) -> dict[str, int | str | list | dict]:
        """Converts a GameDataToClientDTO to a dictionary.

        Args:
            dto (GameDataToClientDTO): The game data DTO.

        Returns:
            dict[str, str]: A dictionary representation of the game data.
        """
        if type(dto.entities) == list:
            entities = dto.entities
        else:
            entities = [EntityToClientMapper.dto_to_dict(g) for g in dto.entities()]
        return {
            "game_tick": dto.game_tick,
            "map_block": dto.map_block,
            "entities": entities,
            "player": ClientPlayerMapper.dto_to_dict(dto.player),
            "position": str(dto.position),
            "data": dto.data,
        }

    @staticmethod
    def dict_to_dto(data: dict) -> GameDataToClientDTO:
        """Converts a dictionary to a GameDataToClientDTO.

        Args:
            data (dict): The dictionary containing game data.

        Returns:
            GameDataToClientDTO: The reconstructed GameDataToClientDTO.
        """
        return GameDataToClientDTO(
            game_tick=data["game_tick"],
            map_block=data["map_block"],
            entities=[EntityToClientMapper.dict_to_dto(g) for g in data["entities"]],
            player=ClientPlayerMapper.dict_to_dto(data["player"]),
            position=Position2(data["position"]),
            data=data["data"],
        )
