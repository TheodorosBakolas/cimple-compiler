import unittest

from cimple import compile_source
from cimple.simulator import ProgramStopped
from tests.helpers import run_statements


class ExpressionsTest(unittest.TestCase):

    def test_order_of_operations(self):
        for expression, result in {
            '2 + 3 * 4': 14, '(2 + 3) * 4': 20, '20 - 5 - 3': 12, '100 / 5 / 2': 10, '7 - 2 * 3 + 1': 2,
            '-3 + 5': 2, '-(3 + 5)': -8, '+4': 4, '-2 * 3': -6, '2 * (-3)': -6,
        }.items():
            with self.subTest(expression):
                self.assertEqual([result], run_statements(f'print({expression})'))

    def test_division_rounds_towards_zero(self):
        self.assertEqual([3, -3, -3, 3], run_statements(
            'print(7 / 2); print(-7 / 2); print(7 / (-2)); a := -7; print(a / (-2))'))

    def test_numbers_wrap_around_at_32_bits(self):
        self.assertEqual([-2147483648], run_statements('print(2147483647 + 1)'))

    def test_dividing_by_zero_stops_the_program(self):
        with self.assertRaisesRegex(ProgramStopped, 'divided by zero'):
            run_statements('a := 0; print(1 / a)')


class ConditionsTest(unittest.TestCase):

    def check(self, conditions):
        for condition, expected in conditions.items():
            with self.subTest(condition):
                printed = run_statements(f'a := 1; b := 2; if ({condition}) print(1); else print(0);')
                self.assertEqual([int(expected)], printed)

    def test_comparisons(self):
        self.check({
            'a = 1': True, 'a = b': False, 'a <> b': True, 'a <> 1': False,
            'a < b': True, 'b < a': False, 'a < 1': False, 'a > b': False, 'b > a': True, 'a > 1': False,
            'a <= b': True, 'a <= 1': True, 'b <= a': False, 'a >= b': False, 'a >= 1': True, 'b >= a': True,
        })

    def test_and_or_not_and_brackets(self):
        self.check({
            'a = 1 and b = 2': True, 'a = 1 and b = 1': False, 'a = 2 and b = 2': False,
            'a = 2 or b = 2': True, 'a = 1 or b = 1': True, 'a = 2 or b = 1': False,
            'a = 1 or a = 1 and b = 1': True, '[a = 1 or a = 1] and b = 1': False,
            'not [a = 1]': False, 'not [a = 2]': True, 'not [a = 1 and b = 1]': True,
            'not [not [a = 1] or b = 1]': True, 'a = 2 or not [b = 1 or b = 3] and a = 1': True,
        })


class StatementsTest(unittest.TestCase):

    def test_if_without_else(self):
        self.assertEqual([1, 3], run_statements('if (1 = 1) print(1);; if (1 = 2) print(2);; print(3)'))

    def test_while(self):
        self.assertEqual([0, 1, 2, 9], run_statements('a := 0; while (a < 3) { print(a); a := a + 1 }; print(9)'))

    def test_while_that_never_runs(self):
        self.assertEqual([9], run_statements('while (1 = 2) print(1);; print(9)'))

    def test_switchcase_runs_only_the_first_true_case(self):
        for value, expected in ((1, 10), (2, 20), (3, 20), (9, 40)):
            with self.subTest(value):
                self.assertEqual([expected, 0], run_statements(f'''
                    a := {value};
                    switchcase
                        case (a = 1) print(10);
                        case (a < 4) print(20);
                        case (a = 3) print(30);
                        default print(40);;
                    print(0)'''))

    def test_forcase_starts_again_until_no_case_is_true(self):
        self.assertEqual([1, 2, 3, 100, 0], run_statements('''
            a := 0;
            forcase
                case (a < 3) { a := a + 1; print(a) }
                case (a = 0) print(50);
                default print(100);;
            print(0)'''))

    def test_incase_runs_every_true_case_and_starts_again(self):
        self.assertEqual([1, 10, 2, 20, 30, 0], run_statements('''
            a := 0;
            b := 0;
            incase
                case (a < 2) { a := a + 1; print(a) }
                case (b < 3) { b := b + 1; print(b * 10) };
            print(0)'''))

    def test_incase_inside_incase(self):
        self.assertEqual([2, 6], run_statements('''
            a := 0;
            b := 0;
            incase
                case (a < 2)
                {
                    a := a + 1;
                    c := 0;
                    incase case (c < 3) { c := c + 1; b := b + 1 }
                };
            print(a);
            print(b)'''))

    def test_empty_statements(self):
        self.assertEqual([1], run_statements(';; print(1);;'))


class QuadsTest(unittest.TestCase):

    def test_quads_of_a_loop(self):
        quads = compile_source('program loop declare a; { a := 5; while (a > 0) a := a - 1;; print(a) }.').quads
        self.assertEqual([
            '0: begin_block loop _ _',
            '1: := 5 _ a',
            '2: > a 0 4',
            '3: jump _ _ 7',
            '4: - a 1 T_1',
            '5: := T_1 _ a',
            '6: jump _ _ 2',
            '7: out a _ _',
            '8: halt _ _ _',
            '9: end_block loop _ _',
        ], quads.splitlines())


if __name__ == '__main__':
    unittest.main()
