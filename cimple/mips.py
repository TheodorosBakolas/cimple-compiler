"""Step 3: turns the quads into MIPS assembly.

$fp holds the frame of the running block and $s0 the frame of the main program. Frames are placed one
below the other, so a variable is found at its offset below $fp. symbols.py shows what a frame holds.

Apart from "li", only real MIPS instructions are used, no short forms, so every simulator can run the code.
"""

from cimple.quads import ARITHMETIC, BY_VALUE, COMPARISONS, RESULT
from cimple.symbols import (FIRST_VARIABLE, OUTER_FRAME, RESULT_ADDRESS, RETURN_ADDRESS, WORD, Variable)

# The first number is in $t1 and the second in $t2.
ARITHMETIC_INSTRUCTIONS = {
    '+': ['addu $t1, $t1, $t2'],
    '-': ['subu $t1, $t1, $t2'],
    '*': ['mul $t1, $t1, $t2'],
    '/': ['teq $t2, $zero',  # stops the program when dividing by zero
          'div $t1, $t2',
          'mflo $t1'],
}
BRANCH_INSTRUCTIONS = {
    '=': ['beq $t1, $t2, {}'],
    '<>': ['bne $t1, $t2, {}'],
    '<': ['slt $t0, $t1, $t2', 'bne $t0, $zero, {}'],
    '>=': ['slt $t0, $t1, $t2', 'beq $t0, $zero, {}'],
    '>': ['slt $t0, $t2, $t1', 'bne $t0, $zero, {}'],
    '<=': ['slt $t0, $t2, $t1', 'beq $t0, $zero, {}'],
}

# System calls
PRINT_NUMBER, READ_NUMBER, EXIT, PRINT_CHARACTER = 1, 5, 10, 11
NEW_LINE = 10


class MipsWriter:

    def __init__(self, quads, blocks):
        self.quads = quads
        self.blocks = blocks
        self.block = None  # the block being written
        self.arguments = 0  # how many arguments of the next call are in place
        self.lines = []

    def write(self):
        targets = self.quads.jump_targets()
        self.add('.text')
        self.add('j main')
        for self.block in self.blocks:
            self.lines.append(f'\n{self.block.subprogram.label}:')
            for number in range(self.block.start, self.block.end + 1):
                if number in targets:
                    self.lines.append(f'L_{number}:')
                self.lines.append(f'    # {number}: {self.quads[number]}')
                self.translate(self.quads[number])
        return '\n'.join(self.lines) + '\n'

    def add(self, *instructions):
        self.lines += [f'    {instruction}' for instruction in instructions]

    def translate(self, quad):
        operator = quad.operator
        if operator == ':=':
            self.load('$t1', quad.first)
            self.store('$t1', quad.last)
        elif operator in ARITHMETIC:
            self.load('$t1', quad.first)
            self.load('$t2', quad.second)
            self.add(*ARITHMETIC_INSTRUCTIONS[operator])
            self.store('$t1', quad.last)
        elif operator in COMPARISONS:
            self.load('$t1', quad.first)
            self.load('$t2', quad.second)
            self.add(*(line.format(f'L_{quad.last}') for line in BRANCH_INSTRUCTIONS[operator]))
        elif operator == 'jump':
            self.add(f'j L_{quad.last}')
        elif operator == 'out':
            self.load('$a0', quad.first)
            self.system_call(PRINT_NUMBER)
            self.add(f'li $a0, {NEW_LINE}')
            self.system_call(PRINT_CHARACTER)
        elif operator == 'inp':
            self.system_call(READ_NUMBER)
            self.store('$v0', quad.first)
        elif operator == 'par':
            self.pass_argument(quad.first, quad.second)
        elif operator == 'call':
            self.call(quad.first)
        elif operator == 'retv':
            self.load('$t1', quad.first)
            self.add(f'lw $t0, {-RESULT_ADDRESS}($fp)', 'sw $t1, 0($t0)')
            self.leave()
        elif operator == 'begin_block':
            self.enter()
        elif operator == 'end_block' and self.block.subprogram.kind != 'program':
            self.leave()
        elif operator == 'halt':
            self.system_call(EXIT)

    def system_call(self, number):
        self.add(f'li $v0, {number}', 'syscall')

    # Entering and leaving a block

    def enter(self):
        if self.block.subprogram.kind == 'program':
            self.add('addu $fp, $sp, $zero', 'addu $s0, $fp, $zero')
        else:
            self.add(f'sw $ra, {-RETURN_ADDRESS}($fp)')

    def leave(self):
        self.add(f'lw $ra, {-RETURN_ADDRESS}($fp)', 'jr $ra')

    # Calls. The new frame starts right below the current one.

    def pass_argument(self, value, mode):
        frame_size = self.block.scope.frame_size
        if mode == RESULT:
            self.load_address('$t0', value)
            self.add(f'sw $t0, {-(frame_size + RESULT_ADDRESS)}($fp)')
            return
        if mode == BY_VALUE:
            self.load('$t0', value)
        else:
            self.load_address('$t0', value)
        offset = frame_size + FIRST_VARIABLE + WORD * self.arguments
        self.add(f'sw $t0, {-offset}($fp)')
        self.arguments += 1

    def call(self, subprogram):
        frame_size = self.block.scope.frame_size
        outer_frame = self.frame_of(subprogram.level)
        self.add(f'sw {outer_frame}, {-(frame_size + OUTER_FRAME)}($fp)',
                 f'addiu $fp, $fp, {-frame_size}',
                 f'jal {subprogram.label}',
                 f'addiu $fp, $fp, {frame_size}')
        self.arguments = 0

    # Reaching variables

    def load(self, register, value):
        if isinstance(value, Variable):
            self.add(f'lw {register}, {self.place_of(value)}')
        else:
            self.add(f'li {register}, {value}')

    def store(self, register, variable):
        self.add(f'sw {register}, {self.place_of(variable)}')

    def load_address(self, register, variable):
        frame = self.frame_of(variable.level)
        if variable.by_reference:
            self.add(f'lw {register}, {-variable.offset}({frame})')
        else:
            self.add(f'addiu {register}, {frame}, {-variable.offset}')

    def place_of(self, variable):
        if variable.by_reference:
            self.load_address('$t0', variable)
            return '0($t0)'
        return f'{-variable.offset}({self.frame_of(variable.level)})'

    def frame_of(self, level):
        """Returns the register that holds the frame of the block at this level."""
        current_level = self.block.scope.level
        if level == current_level:
            return '$fp'
        if level == 0:
            return '$s0'
        self.add(f'lw $t0, {-OUTER_FRAME}($fp)')
        for _ in range(current_level - level - 1):
            self.add(f'lw $t0, {-OUTER_FRAME}($t0)')
        return '$t0'
