import unittest

from tests.helpers import run
from tests.random_programs import ProgramWriter


class RandomProgramsTest(unittest.TestCase):

    def test_random_programs_print_the_right_numbers(self):
        for seed in range(200):
            source, expected = ProgramWriter(seed).write()
            with self.subTest(seed=seed):
                self.assertEqual(expected, run(source), source)


if __name__ == '__main__':
    unittest.main()
