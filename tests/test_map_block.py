import unittest
from unittest.mock import patch

from libs.game.entitys.fruit import Fruit
from libs.save.map_block import MapBlock, MapChunk
from libs.save.map_plate import MapPlate
from libs.math import Size2, Position2


class MapBlockTestCase(unittest.TestCase):
    def setUp(self):
        self.block = MapBlock(Size2(2, 1), "test")
        self.chunks = []
        for x in range(2):
            chunk = MapChunk(str(x), Size2(16, 16))
            chunk.fruit_weights = [[0] * 16 for _ in range(16)]
            chunk.height_map = [[100] * 16 for _ in range(16)]
            for pos in chunk.size:
                chunk.set_plate_on(MapPlate("test_plate1"), pos)
            self.block.set_chunk_on(chunk, Position2(x, 0))
            self.chunks.append(chunk)

    def test_legacy_fruit_overflow(self):
        for chunk in self.chunks:
            chunk.fruit_weights = None
            chunk.height_map = [[1] * 16 for _ in range(16)]
        with patch("libs.save.map_block.choices", side_effect=lambda cells, **kw: cells[:1]):
            for _ in range(3):
                self.assertTrue(self.block.add_fruit(Fruit("fruits")))
        self.assertEqual([chunk.get_fruit_count for chunk in self.chunks], [2, 1])

    def test_new_registered_fruit_uses_common_layer(self):
        from libs.game.entitys.fruit import BONUS_SCORE_MAP, BONUS_TEXTURE_MAP
        self.block.fruit_settings = {k: dict(enabled=False) for k in BONUS_SCORE_MAP}
        chunk = self.chunks[0]
        chunk.fruit_weights = {"*": [[0]*16 for _ in range(16)]}
        chunk.fruit_weights["*"][2][3] = 5
        with patch.dict(BONUS_SCORE_MAP, berry=10), patch.dict(BONUS_TEXTURE_MAP, berry="fruits"):
            self.assertTrue(self.block.spawn_fruit())
            self.assertEqual(chunk._fruits[0].bonus_type, "berry")
            self.assertNotIn("berry", self.block.fruit_settings)

    def test_cell_across_chunk_boundaries_after_copy(self):
        from libs.generators.map_block import MapBlockGenerator
        block = MapBlock(Size2(2, 2), "small")
        for pos in block.size:
            chunk = MapChunk("chunk", Size2(5, 5))
            chunk.height_map = [[100]*5 for _ in range(5)]
            for cell in chunk.size:
                plate = MapPlate("test_plate1")
                plate.type = "spawn" if cell.x == 3 and cell.z in (1, 3) else "floor"
                plate.color, plate.texture, plate.layer = [0, 0, 0], None, 0
                chunk.set_plate_on(plate, cell)
            block.set_chunk_on(chunk, pos)
        for current in (block, block.__copy__()):
            self.assertEqual(len(MapBlockGenerator.gen1(current)), 8)
            for x, z in ((4, 4), (4, 5), (5, 4), (5, 5), (9, 9)):
                _, plate, _ = current.get_info_positon(abs_plate_position=Position2(x, z))
                self.assertIs(plate, current.form[z//5][x//5].map[z%5][x%5])

    def test_limit_and_removal(self):
        a, b = self.chunks
        a.fruit_weights[2][1:4] = [1, 1, 1]
        fruits = [Fruit("fruits") for _ in range(3)]
        for fruit in fruits[:2]:
            self.assertTrue(self.block.add_fruit(fruit))
        self.assertNotEqual(fruits[0].position, fruits[1].position)
        self.assertEqual(a.get_fruit_count, 2)
        self.assertFalse(self.block.add_fruit(fruits[2]))
        b.fruit_weights[3][2] = 5
        self.assertTrue(self.block.add_fruit(fruits[2]))
        self.assertEqual(fruits[2].position, Position2(18*32+16, 3*32+16))
        self.assertEqual(b.get_fruit_count, 1)
        fruits[2].dead()
        self.assertEqual(b.get_fruit_count, 0)
        self.assertTrue(self.block.add_fruit(Fruit("fruits")))

    def test_weighted_selection_across_chunks(self):
        a, b = self.chunks
        a.fruit_weights[2][:4] = [1, 5, 10, 10]
        a.map[2][2].entities.append(object())
        a.map[2][3].name = "test_plate2"
        b.fruit_weights[1][:2] = [10, 5]
        b.map[1][1].name = "test_spawn"
        with patch("libs.save.map_block.choices", side_effect=lambda cells, **kw: cells[-1:]) as pick:
            self.assertTrue(self.block.add_fruit(Fruit("fruits")))
            self.assertEqual(pick.call_args.kwargs["weights"], [1, 5, 10])
        self.assertEqual(b.get_fruit_count, 1)

    def test_overlapping_layers_and_type_limit(self):
        chunk = self.chunks[0]
        self.block.fruit_settings = {
            k: dict(weight=w, limit=1, enabled=True)
            for k, w in (("growth", 60), ("fruits", 40))
        }
        chunk.fruit_weights = {k: [[0]*16 for _ in range(16)] for k in self.block.fruit_settings}
        chunk.fruit_weights["growth"][2][3] = 0.5
        chunk.fruit_weights["fruits"][2][3] = 10
        with patch("libs.save.map_block.choices", side_effect=lambda cells, **kw: cells[:1]) as pick:
            self.assertTrue(self.block.spawn_fruit())
            self.assertEqual(pick.call_args_list[0].kwargs["weights"], [60, 40])
            self.assertEqual(pick.call_args_list[1].kwargs["weights"], [0.5])
        self.assertFalse(self.block.spawn_fruit())  # shared cell occupied
        chunk.fruit_weights["growth"][2][4] = 1
        self.assertFalse(self.block.spawn_fruit())  # growth at limit
        chunk.fruit_weights["fruits"][2][5] = 5
        self.assertTrue(self.block.spawn_fruit())
        self.assertEqual([e.bonus_type for e in self.block.enemies], ["growth", "fruits"])
        self.block.enemies[0].dead()
        self.block.fruit_settings["growth"]["enabled"] = False
        self.assertFalse(self.block.spawn_fruit())
        self.block.fruit_settings["growth"]["enabled"] = True
        self.assertTrue(self.block.spawn_fruit())

    def test_no_candidates(self):
        self.assertFalse(self.block.add_fruit(Fruit("fruits")))
        self.assertFalse(self.block.enemies)
        self.assertFalse(self.block.fruits_on_chunk)

    def test_legacy_height(self):
        chunk = self.chunks[0]
        chunk.fruit_weights = None
        chunk.height_map[5][6] = 101
        self.assertEqual(list(chunk.fruit_cells()), [(Position2(6, 5), 1)])


if __name__ == "__main__":
    unittest.main()
