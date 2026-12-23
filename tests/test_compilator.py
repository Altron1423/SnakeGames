import tempfile
import unittest
from pathlib import Path

from libs.file_works.compilator import Compilator


class CompilatorTestCase(unittest.TestCase):
    def test_compiling_1(self):
        test_dir = Path(__file__).parent
        with tempfile.TemporaryDirectory() as temp_dir:
            result_path = Path(temp_dir) / "compiled_program.py"
            compilator = Compilator(result_path)
            compilator.compile(test_dir / "test_program.txt")

            output = result_path.read_text(encoding="utf-8")
            self.assertIn("def run(snake, map):", output)
            self.assertIn("import os", output)
            self.assertIn("snake.Right()", output)
            self.assertIn("snake.Left()", output)
            self.assertIn("map.PosInfo(0, 1)", output)
            self.assertTrue(output.rstrip().endswith("..."))


if __name__ == "__main__":
    unittest.main()
