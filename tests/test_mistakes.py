"""Programs with a mistake: the message must say what is wrong, and where."""

import unittest

from cimple import CimpleError, compile_source

IN_THE_PROGRAM = {  # what is wrong with the statements of an otherwise correct program
    'x := 1': "'x' is not declared",
    'a := b + x': "'x' is not declared",
    'print(f)': "'f' is a function, not a variable",
    'a := p(in 1)': "'p' is a procedure, not a function",
    'call f(in 1)': "'f' is a function, not a procedure",
    'call a()': "'a' is a variable, not a procedure",
    'a := f()': "'f' needs 1 argument, not 0",
    'a := f(in 1, in 2)': "'f' needs 1 argument, not 2",
    'call p()': "'p' needs 1 argument, not 0",
    'a := f(inout b)': "'in' and 'inout' don't match the parameters of 'f'",
    'a := f(1)': "expected 'in' or 'inout' but found '1'",
    'return (1)': "'return' is only allowed in a function",
    'a = 1': "expected ':=' but found '='",
    'a := ': "expected a value but found '}'",
    'if (a) a := 1;': "expected a comparison (= <> < <= > >=) but found ')'",
    'if (a = 1) then { a := 2 }': "'then' is not declared",
    'if (not a = 1) a := 2;': "expected '[' but found 'a'",
    'switchcase case (a = 1) a := 2;': "expected 'default' but found '}'",
    'a := (1 + 2': "expected ')' but found '}'",
    'a := 1 b := 2': "expected '}' but found 'b'",
}

WHOLE_PROGRAMS = {
    '': "line 1: expected 'program' but found the end of the file",
    'program 5': "line 1: expected a name but found '5'",
    'program test\n{\n}': "line 3: expected '.' but found the end of the file",
    'program test { }. more': "line 1: expected the end of the file but found 'more'",
    'program test declare a, a; { }.': "line 1: 'a' is declared twice",
    'program test declare a,; { }.': "line 1: expected a name but found ';'",
    'program test function f(in a, inout a) { return (1) } { }.': "line 1: 'a' is declared twice",
    'program test procedure p(in a) declare a; { } { }.': "line 1: 'a' is declared twice",
    'program test procedure p() { } function p() { return (1) } { }.': "line 1: 'p' is declared twice",
    'program test function f() { } { }.': "line 1: function 'f' has no return",
    'program test procedure p() { return (1) } { }.': "line 1: 'return' is only allowed in a function",
    'program test procedure p() declare a; { } { a := 1 }.': "line 1: 'a' is not declared",
    'program test procedure p() { call q() } procedure q() { } { }.': "line 1: 'q' is not declared",
}

LINE_NUMBERS = {  # the mistake is the last thing on its line
    'program test\ndeclare a;\n{\n    a := b\n}.': "line 4: 'b' is not declared",
    'program test\ndeclare a,\n    a\n;\n{ }.': "line 3: 'a' is declared twice",
    'program test\n{\n    return\n    (1)\n}.': "line 3: 'return' is only allowed in a function",
    'program test\nprocedure p() { }\n{\n    p\n    := 1\n}.': "line 4: 'p' is a procedure, not a variable",
    'program test\n{\n    print(1)\n    print(2)\n}.': "line 4: expected '}' but found 'print'",
}


class MistakesTest(unittest.TestCase):

    def check(self, source, message):
        with self.subTest(source):
            with self.assertRaises(CimpleError) as caught:
                compile_source(source)
            self.assertEqual(message, str(caught.exception))

    def test_mistakes_in_statements(self):
        for statements, message in IN_THE_PROGRAM.items():
            self.check('program test declare a, b;\n'
                       'function f(in x) { return (x) }\n'
                       'procedure p(in x) { }\n'
                       f'{{ {statements} }}.', f'line 4: {message}')

    def test_mistakes_in_the_structure(self):
        for source, message in WHOLE_PROGRAMS.items():
            self.check(source, message)

    def test_line_numbers(self):
        for source, message in LINE_NUMBERS.items():
            self.check(source, message)


if __name__ == '__main__':
    unittest.main()
