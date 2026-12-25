"""The names a program declares, and where each one lives in memory.

Every running block (the program, a function or a procedure) has its own frame in memory:

    0   the address to return to
    4   the frame of the block around it, to reach that block's variables
    8   the address where a function puts its result
    12  parameters, then variables, then temporary values, 4 bytes each
"""

from dataclasses import dataclass, field

RETURN_ADDRESS = 0
OUTER_FRAME = 4
RESULT_ADDRESS = 8
FIRST_VARIABLE = 12
WORD = 4


@dataclass(eq=False)
class Variable:
    """A variable, a parameter or a temporary value."""
    name: str
    level: int   # how deeply nested the block that owns it is, 0 for the program
    offset: int  # its place in that block's frame
    by_reference: bool = False  # an inout parameter: its place holds an address

    def __str__(self):
        return self.name


@dataclass(eq=False)
class Subprogram:
    """A function or a procedure, or the program itself."""
    name: str
    kind: str    # 'function', 'procedure' or 'program'
    level: int   # the level of the block that declares it
    label: str   # its name in the assembly code
    parameters: list = field(default_factory=list)  # (name, by_reference) pairs
    has_return: bool = False

    def __str__(self):
        return self.name


class Scope:
    """The names declared in one block. Unknown names are looked up in the block around it."""

    def __init__(self, outer=None):
        self.outer = outer
        self.level = outer.level + 1 if outer else 0
        self.names = {}
        self.variables = []

    @property
    def frame_size(self):
        return FIRST_VARIABLE + WORD * len(self.variables)

    def add_variable(self, name, by_reference=False):
        variable = Variable(name, self.level, self.frame_size, by_reference)
        self.names[name] = variable
        self.variables.append(variable)
        return variable

    def add_subprogram(self, subprogram):
        self.names[subprogram.name] = subprogram

    def find(self, name):
        """Returns the closest symbol with this name, or None."""
        scope = self
        while scope:
            if name in scope.names:
                return scope.names[name]
            scope = scope.outer
        return None
