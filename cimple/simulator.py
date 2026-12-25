"""Runs the assembly code the compiler writes, so you can try a program without installing anything.

It knows only the instructions mips.py uses. For everything else there are full simulators such as MARS.
"""

import operator
import re

TOP_OF_MEMORY = 0x7fffeffc
BOTTOM_OF_MEMORY = TOP_OF_MEMORY - 8 * 1024 * 1024

ARITHMETIC = {'addu': operator.add, 'addiu': operator.add, 'subu': operator.sub, 'mul': operator.mul,
              'slt': operator.lt}
BRANCHES = {'beq': operator.eq, 'bne': operator.ne}
PLACE = re.compile(r'(-?\d+)\((\$\w+)\)')  # for example -12($fp)


class ProgramStopped(Exception):
    """The running program did something it can't recover from."""


class Simulator:

    def __init__(self, assembly, read_number, write):
        self.read_number = read_number
        self.write = write
        self.registers = {'$sp': TOP_OF_MEMORY}
        self.memory = {}
        self.instructions = []
        self.labels = {}
        for line in assembly.splitlines():
            line = line.split('#')[0].strip()
            if line.endswith(':'):
                self.labels[line[:-1]] = len(self.instructions)
            elif line and not line.startswith('.'):
                name, _, operands = line.partition(' ')
                self.instructions.append((name, [part.strip() for part in operands.split(',')]))

    def run(self):
        position = 0
        while position is not None:
            name, operands = self.instructions[position]
            position = self.step(name, operands, position + 1)

    def step(self, name, operands, following):
        """Runs one instruction and returns the position of the next one, or None at the end."""
        if name == 'li':
            self.registers[operands[0]] = int(operands[1])
        elif name == 'lw':
            self.registers[operands[0]] = self.memory.get(self.address(operands[1]), 0)
        elif name == 'sw':
            address = self.address(operands[1])
            if address < BOTTOM_OF_MEMORY:
                raise ProgramStopped('the program ran out of memory: a function or procedure keeps calling itself')
            self.memory[address] = self.value(operands[0])
        elif name in ARITHMETIC:
            result = ARITHMETIC[name](self.value(operands[1]), self.value(operands[2]))
            self.registers[operands[0]] = _to_32_bits(result)
        elif name == 'div':
            self.registers['lo'] = _divide(self.value(operands[0]), self.value(operands[1]))
        elif name == 'mflo':
            self.registers[operands[0]] = self.registers['lo']
        elif name == 'teq':
            if self.value(operands[0]) == self.value(operands[1]):
                raise ProgramStopped('the program divided by zero')
        elif name in BRANCHES:
            if BRANCHES[name](self.value(operands[0]), self.value(operands[1])):
                return self.labels[operands[2]]
        elif name == 'j':
            return self.labels[operands[0]]
        elif name == 'jal':
            self.registers['$ra'] = following
            return self.labels[operands[0]]
        elif name == 'jr':
            return self.value(operands[0])
        elif name == 'syscall':
            return self.system_call(following)
        else:
            raise ValueError(f'unknown instruction: {name}')
        return following

    def system_call(self, following):
        number = self.value('$v0')
        if number == 1:
            self.write(str(self.value('$a0')))
        elif number == 5:
            self.registers['$v0'] = self.read_number()
        elif number == 10:
            return None
        elif number == 11:
            self.write(chr(self.value('$a0')))
        return following

    def value(self, operand):
        return self.registers.get(operand, 0) if operand.startswith('$') else int(operand)

    def address(self, operand):
        offset, register = PLACE.fullmatch(operand).groups()
        return int(offset) + self.value(register)


def _divide(left, right):
    """Whole-number division that rounds towards zero, as MIPS does."""
    result = abs(left) // abs(right)
    return _to_32_bits(result if (left < 0) == (right < 0) else -result)


def _to_32_bits(number):
    return (number + 2 ** 31) % 2 ** 32 - 2 ** 31
