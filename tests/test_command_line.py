import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cimple.__main__ import main

ECHO = 'program echo declare a; { input(a); print(a) }.'


class CommandLineTest(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.program = self.folder / 'test.ci'

    def run_program(self, source, *options, typed=''):
        """Runs the command line on this program and returns what it prints and the message it ends with."""
        self.program.write_bytes(source if isinstance(source, bytes) else source.encode('utf-8'))
        message = None
        with contextlib.redirect_stdout(io.StringIO()) as printed, contextlib.redirect_stderr(io.StringIO()):
            with mock.patch('sys.stdin', io.StringIO(typed)):
                try:
                    main([str(self.program), *options])
                except SystemExit as stop:
                    message = str(stop).replace(f'{self.program}: ', '')
        return printed.getvalue(), message

    def files(self, folder):
        return sorted(path.name for path in folder.iterdir())

    def test_writes_the_results_next_to_the_program(self):
        self.assertEqual(('', None), self.run_program(ECHO))
        self.assertEqual(['test.asm', 'test.c', 'test.ci', 'test.int'], self.files(self.folder))

    def test_writes_the_results_to_another_folder(self):
        self.run_program(ECHO, '-o', str(self.folder / 'new' / 'results'))
        self.assertEqual(['test.asm', 'test.c', 'test.int'], self.files(self.folder / 'new' / 'results'))

    def test_runs_the_program(self):
        for number in ('-12', '2147483647'):
            with self.subTest(number):
                self.assertEqual((f'{number}\n', None), self.run_program(ECHO, '--run', typed=number))

    def test_wrong_input_stops_the_program_with_a_message(self):
        for typed, message in {
            'abc\n': 'the input must be a whole number',
            '': 'the program needs another number as input',
            '4294967296\n': 'the input must be between -2147483647 and 2147483647',
        }.items():
            with self.subTest(typed):
                self.assertEqual(('', message), self.run_program(ECHO, '--run', typed=typed))

    def test_a_mistake_in_the_program(self):
        self.assertEqual(('', "line 1: 'a' is not declared"), self.run_program('program test { a := 1 }.'))
        self.assertEqual(['test.ci'], self.files(self.folder))

    def test_a_missing_file(self):
        with self.assertRaises(SystemExit) as stop:
            main([str(self.folder / 'missing.ci')])
        self.assertIn('missing.ci: No such file', str(stop.exception))

    def test_files_from_windows_editors(self):
        for source in (b'\xef\xbb\xbf' + ECHO.encode(), ('# σχόλιο # ' + ECHO).encode('cp1253')):
            with self.subTest(source):
                self.assertEqual(('7\n', None), self.run_program(source, '--run', typed='7'))


if __name__ == '__main__':
    unittest.main()
