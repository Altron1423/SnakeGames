from libs import dimension_loader, SaveFull
from libs.generators import DimensionGeneratorTest


class SaveCreateTest:
    """A class for testing save creation.

    This class provides methods to create a test save with pre-defined data.
    """

    @staticmethod
    def create(save: SaveFull):
        """Creates a test save.

        This method loads a new dimension, adds it to the save, and uses
        DimensionGeneratorTest to generate some data for the save.

        Args:
            save (SaveFull): The save object to be populated.
        """
        dim = dimension_loader.get_new("start_test_dim")
        save.dimensions.append(dim)
        dim_gen = DimensionGeneratorTest(dim)
        from libs.save.custom_map import map_info
        info = map_info(save.path_save)
        data = dim_gen.gen1(info["block"]) if info else dim_gen.gen1()
        save.spawn_positions, save.spawn_map_block = data
        save.created = True
