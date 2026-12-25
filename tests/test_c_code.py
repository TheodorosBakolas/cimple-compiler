import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from cimple import compile_source
from tests.random_programs import ProgramWriter

NESTED = '''
    program test
    declare total;
    function half(in x) { return (x / 2) }
    procedure add(in n, inout sum)
        declare i;
        procedure one() { sum := sum + half(in i); i := i + 1 }
    { i := 0; while (i < n) call one(); }
    { input(total); call add(in 10, inout total); print(total) }.'''


class CCodeTest(unittest.TestCase):

    def test_variables_of_the_blocks_around_are_reached_through_outer(self):
        code = compile_source(NESTED).c
        for line in (
            '#include <stdio.h>',
            'int function1_half(struct main *outer, int x_)',
            'void procedure2_add(struct main *outer, int n_, int *sum_)',
            'struct procedure2_add here = {outer, n_, sum_};',
            'here.T_2_ = function1_half(here.outer->outer, here.outer->i_);',
            '*here.outer->sum_ = here.T_3_;',
            'procedure3_one(&here);',
            'procedure2_add(&here, 10, &here.total_);',
            'scanf("%d", &here.total_);',
        ):
            with self.subTest(line):
                self.assertIn(line, code)

    @unittest.skipUnless(shutil.which('gcc'), 'needs GCC')
    def test_the_compiled_c_code_prints_the_right_numbers(self):
        programs = [(NESTED, [25], '5')]
        programs += [('program test declare int, printf, NULL; { int := 1; printf := 2; NULL := 3; print(NULL) }.',
                      [3], '')]
        programs += [(*ProgramWriter(seed).write(), '') for seed in range(1000, 1015)]
        with tempfile.TemporaryDirectory() as folder:
            code, program = Path(folder, 'test.c'), Path(folder, 'test.exe')
            for source, expected, numbers in programs:
                with self.subTest(source):
                    code.write_text(compile_source(source).c, encoding='utf-8')
                    subprocess.run(['gcc', '-fwrapv', '-o', program, code], check=True)
                    result = subprocess.run([program], input=numbers, capture_output=True, text=True, check=True)
                    self.assertEqual(expected, [int(line) for line in result.stdout.split()])


if __name__ == '__main__':
    unittest.main()
