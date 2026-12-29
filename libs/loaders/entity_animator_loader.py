import json
import pygame as pg
from pathlib import Path

from libs import AnimatorDataMapper
from libs.loaders.loader import Loader
from .image_loader import image_loader

from ..ticker import MainTicker
from ..animator_controller import AnimationPack, EntityAnimator


class EntityAnimatorLoader(Loader):
    """A loader class for entity animators.

    This class is responsible for loading entity animator data from files.
    """
    elements: dict[str, EntityAnimator]

    def load(self, path: Path) -> None:
        """Loads an entity animator from a specified path.

        Args:
            path (Path): The path to the file containing entity animator data.
        """
        with Path(path).open("r", encoding="utf-8") as file:
            json_data = json.load(file)
            if json_data["type"] == "entity_animator":
                data = AnimatorDataMapper.dict_to_dto(json_data["data"])

                entity_animator = EntityAnimator(MainTicker.add_tick(data.name))

                for animation_pack_name in data.animation_pack:
                    animation_pack = AnimationPack()
                    ap_dto = data.animation_pack[animation_pack_name]
                    print(ap_dto, path)
                    image = image_loader.get(ap_dto.texture)
                    line = -data.size.z * ap_dto.line

                    for i in range(ap_dto.length):
                        surf = pg.Surface(data.size.tuple, pg.SRCALPHA)
                        surf.blit(
                            image,
                            (
                                -data.size.x * i,
                                line
                            )
                        )
                        animation_pack.add_surface(surf)

                    animation_pack.set_time_to_surface(ap_dto.speed)
                    animation_pack.set_size(data.size)
                    entity_animator.add_animation_pack(animation_pack_name, animation_pack)

                entity_animator.set_default_size(data.size)
                self.add(entity_animator, data.name, path)

    def get(self, name: str) -> EntityAnimator | None:
        """Retrieves an entity animator by name.

        Args:
            name (str): The name of the entity animator.

        Returns:
            EntityAnimator | None: The entity animator object if found, otherwise None.
        """
        return super().get(name)

    def get_new(self, name: str) -> EntityAnimator | None:
        """Retrieves an entity animator or a new one if not found.

        Args:
            name (str): The name of the entity animator.

        Returns:
            EntityAnimator | None: The entity animator object.
        """
        return super().get_new(name)


entity_animator_loader = EntityAnimatorLoader()
