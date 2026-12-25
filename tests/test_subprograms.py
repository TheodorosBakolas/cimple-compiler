import unittest

from tests.helpers import run


class SubprogramsTest(unittest.TestCase):

    def test_a_function_can_call_itself(self):
        self.assertEqual([120], run('''
            program test
                function factorial(in n)
                {
                    if (n <= 1) { return (1) };
                    return (n * factorial(in n - 1))
                }
            { print(factorial(in 5)) }.'''))

    def test_return_ends_the_function(self):
        self.assertEqual([1], run('''
            program test
                function f() { return (1); print(99); return (2) }
            { print(f()) }.'''))

    def test_calls_inside_arguments(self):
        self.assertEqual([1234], run('''
            program test
                function join(in a, in b) { return (a * 10 + b) }
            { print(join(in join(in join(in 1, in 2), in 3), in join(in 0, in 4))) }.'''))

    def test_in_copies_the_value_and_inout_changes_the_variable(self):
        self.assertEqual([1, 7], run('''
            program test
                declare a, b;
                procedure set(in x, inout y) { x := 7; y := 7 }
            { a := 1; b := 1; call set(in a, inout b); print(a); print(b) }.'''))

    def test_inout_can_be_passed_on(self):
        self.assertEqual([3], run('''
            program test
                declare a;
                procedure down(inout x, in times)
                {
                    if (times > 0) { x := x + 1; call down(inout x, in times - 1) }
                }
            { a := 0; call down(inout a, in 3); print(a) }.'''))

    def test_a_function_can_change_its_inout_argument(self):
        self.assertEqual([5, 6], run('''
            program test
                declare a, old;
                function next(inout x) declare before; { before := x; x := x + 1; return (before) }
            { a := 5; old := next(inout a); print(old); print(a) }.'''))

    def test_the_closest_declaration_wins(self):
        self.assertEqual([3, 2, 1], run('''
            program test
                declare a;
                procedure outer()
                    declare a;
                    procedure inner() declare a; { a := 3; print(a) }
                { a := 2; call inner(); print(a) }
            { a := 1; call outer(); print(a) }.'''))

    def test_variables_of_every_level_can_be_reached(self):
        self.assertEqual([1111, 5], run('''
            program test
                declare a, b;
                procedure one(inout b)
                    declare c;
                    procedure two()
                        declare d;
                        procedure three() { d := d + 1; print(a + b + c + d); b := 5 }
                    { d := 999; call three() }
                { c := 1; call two() }
            { a := 10; b := 100; call one(inout b); print(b) }.'''))

    def test_each_call_has_its_own_variables(self):
        self.assertEqual([3, 2, 1], run('''
            program test
                procedure count(in n)
                    declare mine;
                    procedure show() { print(mine) }
                {
                    mine := n;
                    if (n < 3) { call count(in n + 1) };
                    call show()
                }
            { call count(in 1) }.'''))

    def test_an_inner_procedure_can_call_the_ones_around_it(self):
        self.assertEqual([2, 1, 0, 100], run('''
            program test
                declare total;
                procedure add(in x) { total := total + x }
                procedure outer(in n)
                    procedure inner() { print(n); if (n > 0) { call outer(in n - 1) } else { call add(in 100) } }
                { call inner() }
            { total := 0; call outer(in 2); print(total) }.'''))

    def test_procedures_next_to_each_other_share_the_variables_around_them(self):
        self.assertEqual([7], run('''
            program test
                procedure outer()
                    declare shared;
                    procedure first() { shared := shared + 2 }
                    procedure second() { call first(); shared := shared + 1 }
                { shared := 4; call second(); print(shared) }
            { call outer() }.'''))

    def test_names_of_instructions_are_allowed(self):
        self.assertEqual([3], run('''
            program main
                declare j;
                function add(in lw, in sw) { return (lw + sw) }
            { j := add(in 1, in 2); print(j) }.'''))

    def test_input(self):
        self.assertEqual([-8], run('program test declare a, b; { input(a); input(b); print(a - b) }.', 2, 10))


if __name__ == '__main__':
    unittest.main()
