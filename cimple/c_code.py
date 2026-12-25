"""Turns the quads into C, as a second way to run and check them.

Each block becomes a C function. Its variables are kept together in a struct named "here", which also points to
the struct of the block around it, like the frames in the MIPS code.
"""

from cimple.quads import ARITHMETIC, BY_REFERENCE, COMPARISONS, RESULT
from cimple.symbols import Variable

COMPARISON_OPERATORS = {'=': '==', '<>': '!='}


class CWriter:

    def __init__(self, quads, blocks):
        self.quads = quads
        self.blocks = blocks
        self.labels = {block.scope: block.subprogram.label for block in blocks}
        self.block = None  # the block being written
        self.arguments = []  # for the next call
        self.result = None  # the variable that gets the result of the next call

    def write(self):
        parts = ['/* Compile with "gcc -fwrapv": numbers that grow too large wrap around, as in MIPS. */\n'
                 '#include <stdio.h>\n']
        parts += [self.struct(block) for block in self.blocks]
        parts += [f'{self.signature(block)};\n' for block in self.blocks]
        parts += [self.function(block) for block in self.blocks]
        return '\n'.join(parts)

    # A block

    def struct(self, block):
        variables = [f'*{_name(variable)}' if variable.by_reference else _name(variable)
                     for variable in block.scope.variables]
        members = [f'{self.outer_type(block)}outer;'] + ([f'int {", ".join(variables)};'] if variables else [])
        lines = [f'struct {block.subprogram.label} {{'] + [f'    {member}' for member in members]
        return '\n'.join(lines + ['};\n'])

    def outer_type(self, block):
        outer = block.scope.outer
        return f'struct {self.labels[outer]} *' if outer else 'void *'

    def signature(self, block):
        subprogram = block.subprogram
        if subprogram.kind == 'program':
            return 'int main(void)'
        parameters = [f'{self.outer_type(block)}outer']
        parameters += [f'int {"*" if by_reference else ""}{_name(name)}'
                       for name, by_reference in subprogram.parameters]
        returned = 'int' if subprogram.kind == 'function' else 'void'
        return f'{returned} {subprogram.label}({", ".join(parameters)})'

    def function(self, block):
        self.block = block
        subprogram = block.subprogram
        first_values = ['0']
        if subprogram.kind != 'program':
            first_values = ['outer'] + [_name(name) for name, _ in subprogram.parameters]
        lines = [self.signature(block), '{', f'    struct {subprogram.label} here = {{{", ".join(first_values)}}};']
        targets = self.quads.jump_targets()
        for number in range(block.start, block.end + 1):
            if number in targets:
                lines.append(f'L_{number}:')
            statement = self.statement(self.quads[number])
            if statement:
                lines.append(f'    {statement}')
        return '\n'.join(lines + ['}\n'])

    def statement(self, quad):
        operator = quad.operator
        first, second, last = self.value(quad.first), self.value(quad.second), self.value(quad.last)
        if operator == ':=':
            return f'{last} = {first};'
        if operator in ARITHMETIC:
            return f'{last} = {first} {operator} {second};'
        if operator in COMPARISONS:
            return f'if ({first} {COMPARISON_OPERATORS.get(operator, operator)} {second}) goto L_{last};'
        if operator == 'jump':
            return f'goto L_{last};'
        if operator == 'out':
            return f'printf("%d\\n", {first});'
        if operator == 'inp':
            return f'scanf("%d", {self.address(quad.first)});'
        if operator == 'par':
            return self.pass_argument(quad.first, quad.second)
        if operator == 'call':
            return self.call(quad.first)
        if operator == 'retv':
            return f'return {first};'
        if operator == 'halt':
            return 'return 0;'
        if operator == 'end_block':
            return {'function': 'return 0;', 'procedure': 'return;'}.get(self.block.subprogram.kind)
        return None  # begin_block needs nothing

    # Calls

    def pass_argument(self, value, mode):
        """Keeps the argument for the call that follows."""
        if mode == RESULT:
            self.result = self.value(value)
        else:
            self.arguments.append(self.address(value) if mode == BY_REFERENCE else self.value(value))

    def call(self, subprogram):
        levels = self.block.scope.level - subprogram.level
        outer = 'here.' + 'outer->' * (levels - 1) + 'outer' if levels else '&here'
        call = f'{subprogram.label}({", ".join([outer, *self.arguments])});'
        if subprogram.kind == 'function':
            call = f'{self.result} = {call}'
        self.arguments = []
        return call

    # Reaching variables

    def value(self, value):
        if not isinstance(value, Variable):
            return str(value)
        return ('*' if value.by_reference else '') + self.place(value)

    def address(self, variable):
        return ('' if variable.by_reference else '&') + self.place(variable)

    def place(self, variable):
        levels = self.block.scope.level - variable.level
        return 'here.' + 'outer->' * levels + _name(variable)


def _name(variable):
    """The underscore keeps the names apart from words that mean something in C."""
    return f'{variable}_'
