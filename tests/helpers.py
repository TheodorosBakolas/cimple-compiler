from cimple import compile_source
from cimple.simulator import Simulator


def run(source, *numbers):
    """Compiles and runs a program, and returns the numbers it prints. The other arguments are its input."""
    numbers = iter(numbers)
    printed = []
    Simulator(compile_source(source).mips, lambda: next(numbers), printed.append).run()
    return [int(line) for line in ''.join(printed).split()]


def run_statements(statements):
    """Runs a program that only has these statements and the variables a, b, c and d."""
    return run(f'program test declare a, b, c, d; {{ {statements} }}.')
