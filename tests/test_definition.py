"""The programs and the rules in the definition of the language that the other tests don't cover."""

import unittest

from cimple import CimpleError, compile_source
from cimple.simulator import ProgramStopped
from tests.helpers import run, run_statements

FACTORIAL = '''
program factorial
    # declarations #
    declare x;
    declare i, fact;
    # main #
    {
        input(x);
        fact := 1;
        i := 1;
        while (i <= x)
        {
            fact := fact * i;
            i := i + 1;
        };
        print(fact);
    }.'''

FIBONACCI = '''
program fibonacci
    declare x;
    function fibonacci(in x)
    {
        return (fibonacci(in x - 1) + fibonacci(in x - 2));
    }
    # main #
    {
        input(x);
        print(fibonacci(in x));
    }.'''

COUNT_DIGITS = '''
program countDigits
    declare x, count;
    # main #
    {
        input(x);
        count := 0;
        while (x > 0)
        {
            x := x / 10;
            count := count + 1;
        };
        print(count);
    }.'''


class DefinitionTest(unittest.TestCase):

    def test_factorial(self):
        self.assertEqual([120], run(FACTORIAL, 5))
        self.assertEqual([1], run(FACTORIAL, 0))

    def test_count_digits(self):
        self.assertEqual([5], run(COUNT_DIGITS, 90210))

    def test_fibonacci_as_printed_never_ends(self):
        with self.assertRaisesRegex(ProgramStopped, 'keeps calling itself'):
            run(FIBONACCI, 5)

    def test_fibonacci_with_an_end(self):
        source = FIBONACCI.replace('return', 'if (x < 2) return (x);;\n        return', 1)
        self.assertEqual([55], run(source, 10))

    def test_an_empty_declaration(self):
        self.assertEqual([1], run('program test declare; declare a; { a := 1; print(a) }.'))

    def test_a_subprogram_and_a_block_can_be_empty(self):
        self.assertEqual([], run('program test procedure p() ; ;.'))

    def test_a_case_needs_no_brackets(self):
        self.assertEqual([2], run_statements(
            'a := 2; switchcase case (a = 1) print(1); case (a = 2) print(2); default print(3);'))

    def test_the_program_and_a_function_can_have_the_same_name(self):
        self.assertEqual([4], run('program f function f(in f) { return (f + 1) } { print(f(in 3)) }.'))

    def test_a_procedure_can_hide_a_name_of_the_block_around_it(self):
        self.assertEqual([9, 5], run('''
            program test declare a;
                procedure show(in p) declare a; { a := p; print(a) }
            { a := 5; call show(in 9); print(a) }.'''))

    def test_many_brackets(self):
        self.assertEqual([1], run_statements(f'print({"(" * 100}1{")" * 100})'))
        with self.assertRaisesRegex(CimpleError, 'too many brackets'):
            compile_source(f'program test {{ print({"(" * 5000}1{")" * 5000}) }}.')


if __name__ == '__main__':
    unittest.main()
