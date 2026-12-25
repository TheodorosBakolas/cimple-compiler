"""The intermediate code: a list of simple steps, called quads.

A quad has an operator and three places, for example "+ a b T_1" for T_1 := a + b.
"""

from dataclasses import dataclass

from cimple.symbols import Scope, Subprogram

ARITHMETIC = {'+', '-', '*', '/'}
COMPARISONS = {'=', '<>', '<', '<=', '>', '>='}

# How an argument reaches a subprogram.
BY_VALUE = 'CV'
BY_REFERENCE = 'REF'
RESULT = 'RET'  # not an argument: where the function puts its result


@dataclass
class Quad:
    operator: str
    first: object = '_'
    second: object = '_'
    last: object = '_'  # the result, or the number of the quad to jump to

    def __str__(self):
        return f'{self.operator} {self.first} {self.second} {self.last}'

    @property
    def jumps(self):
        return self.operator == 'jump' or self.operator in COMPARISONS


class QuadList(list):

    @property
    def next_number(self):
        """The number the next quad will get."""
        return len(self)

    def emit(self, *parts):
        """Adds a quad and returns its number."""
        self.append(Quad(*parts))
        return len(self) - 1

    def backpatch(self, numbers, target):
        """Fills in where these jumps go, once it is known."""
        for number in numbers:
            self[number].last = target

    def jump_targets(self):
        return {quad.last for quad in self if quad.jumps}

    def __str__(self):
        return ''.join(f'{number}: {quad}\n' for number, quad in enumerate(self))


@dataclass
class Block:
    """The quads of one function, one procedure or the main program."""
    subprogram: Subprogram
    scope: Scope
    start: int
    end: int
