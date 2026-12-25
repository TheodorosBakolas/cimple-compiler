"""Writes random Cimple programs and works out what they print without using the compiler.

Every part of a program is a pair: its text, and a Python function that does the same thing.
"""

import operator
import random

ARITHMETIC = {'+': operator.add, '-': operator.sub, '*': operator.mul}
COMPARISONS = {'=': operator.eq, '<>': operator.ne, '<': operator.lt,
               '<=': operator.le, '>': operator.gt, '>=': operator.ge}
NAMES = 'abcdef'
MOST_STEPS = 3000


def to_32_bits(number):
    return (number + 2 ** 31) % 2 ** 32 - 2 ** 31


def divide(left, right):
    return abs(left) // right if left >= 0 else -(abs(left) // right)


class TooManySteps(Exception):
    """The program would run for too long to be a useful test."""


class Memory:
    """The variables of one running block. A variable is a list with one number, so it can be shared."""

    def __init__(self, outer=None):
        self.outer = outer
        self.variables = {}

    def variable(self, name):
        memory = self
        while name not in memory.variables:
            memory = memory.outer
        return memory.variables[name]


class Block:
    """What a block can use while it is being written."""

    def __init__(self, outer=None, changeable=()):
        self.outer = outer
        self.names = dict(outer.names) if outer else {}  # name -> may this block change it?
        for name in self.names:
            self.names[name] = self.names[name] and name in changeable
        self.functions = dict(outer.functions) if outer else {}    # name -> (parameters, call)
        self.procedures = dict(outer.procedures) if outer else {}
        self.counters = []

    def changeable(self):
        return [name for name, allowed in self.names.items() if allowed]


class ProgramWriter:

    def __init__(self, seed):
        self.random = random.Random(seed)
        self.printed = []
        self.name_count = 0
        self.steps = 0

    def write(self):
        """Returns the text of a program and the numbers it must print."""
        while True:
            self.printed = []
            self.steps = 0
            text, run = self.block(Block(), [], depth=0)
            try:
                run(Memory())
            except TooManySteps:
                continue
            return f'program random {text}.', self.printed

    def count_step(self):
        self.steps += 1
        if self.steps > MOST_STEPS:
            raise TooManySteps

    def new_name(self, start):
        self.name_count += 1
        return f'{start}{self.name_count}'

    # Blocks

    def block(self, block, parameters, depth, is_function=False):
        variables = self.random.sample([name for name in NAMES if name not in parameters], 3)
        for name in variables + parameters:
            block.names[name] = True
        subprograms = [self.subprogram(block, depth) for _ in range(self.random.randint(0, 2))] if depth < 3 else []
        starts = [(name, self.random.randint(-50, 50)) for name in variables]
        body = [self.statement(block, 3) for _ in range(self.random.randint(2, 5))]
        shown = self.random.choice(variables)
        result = self.expression(block, 2) if is_function else None

        lines = [f'{name} := {start}' for name, start in starts] + [text for text, _ in body]
        lines.append(f'return ({result[0]})' if is_function else f'print ({shown})')
        text = (f'declare {", ".join(variables + block.counters)};\n' + ''.join(text for text, _ in subprograms)
                + '{\n' + ';\n'.join(lines) + '\n}')

        def run(memory):
            for name in block.counters:
                memory.variables[name] = [0]
            for name, start in starts:
                memory.variables[name] = [start]
            for _, run_statement in body:
                run_statement(memory)
            if is_function:
                return result[1](memory)
            self.printed.append(memory.variable(shown)[0])
        return text, run

    def subprogram(self, block, depth):
        """Writes a function or a procedure and adds it to the block. Functions change only their own variables,
        because Cimple doesn't say in which order the parts of an expression are worked out."""
        is_function = self.random.random() < 0.5
        parameters = self.random.sample(NAMES, self.random.randint(0, 3))
        by_reference = [not is_function and self.random.random() < 0.5 for _ in parameters]
        inner = Block(block, changeable=() if is_function else block.changeable())
        body, run = self.block(inner, parameters, depth + 1, is_function)
        name = self.new_name('f' if is_function else 'p')

        def call(outer_memory, arguments):
            memory = Memory(outer_memory)
            memory.variables.update(zip(parameters, arguments))
            return run(memory)

        (block.functions if is_function else block.procedures)[name] = (by_reference, call, depth)
        modes = ', '.join(f'{"inout" if mode else "in"} {parameter}' for mode, parameter in zip(by_reference, parameters))
        return f'{"function" if is_function else "procedure"} {name}({modes})\n{body}\n', run

    def call(self, block, name, subprogram, size):
        """Writes a call. Returns its text and a function that makes the call."""
        by_reference, call, depth = subprogram
        arguments = [self.changeable_variable(block) if mode else self.expression(block, size) for mode in by_reference]
        text = ', '.join(f'{"inout" if mode else "in"} {argument}'
                         for mode, (argument, _) in zip(by_reference, arguments))
        levels = 0
        outer = block
        while outer.outer and name in {**outer.outer.functions, **outer.outer.procedures}:
            outer = outer.outer
            levels += 1

        def run(memory):
            values = [value(memory) if mode else [value(memory)] for mode, (_, value) in zip(by_reference, arguments)]
            for _ in range(levels):
                memory = memory.outer
            return call(memory, values)
        return f'{name}({text})', run

    def changeable_variable(self, block):
        name = self.random.choice(block.changeable())
        return name, lambda memory: memory.variable(name)

    # Statements

    def statement(self, block, size):
        kinds = [self.assignment, self.print_statement]
        if size > 0:
            kinds += [self.if_statement, self.while_statement, self.cases_statement]
        if block.procedures:
            kinds += [self.call_statement]
        return self.random.choice(kinds)(block, size - 1)

    def statements(self, block, size):
        parts = [self.statement(block, size) for _ in range(self.random.randint(1, 3))]

        def run(memory):
            for _, run_part in parts:
                run_part(memory)
        return '{ ' + '; '.join(text for text, _ in parts) + ' }', run

    def assignment(self, block, size):
        (name, variable), (text, value) = self.changeable_variable(block), self.expression(block, 2)

        def run(memory):
            result = value(memory)
            variable(memory)[0] = result
        return f'{name} := {text}', run

    def print_statement(self, block, size):
        text, value = self.expression(block, 2)
        return f'print ({text})', lambda memory: self.printed.append(value(memory))

    def call_statement(self, block, size):
        name = self.random.choice(list(block.procedures))
        text, run = self.call(block, name, block.procedures[name], 1)
        return f'call {text}', run

    def if_statement(self, block, size):
        condition, is_true = self.condition(block, 2)
        (then_text, run_then), (else_text, run_else) = self.statements(block, size), self.statements(block, size)
        return (f'if ({condition}) {then_text} else {else_text}',
                lambda memory: run_then(memory) if is_true(memory) else run_else(memory))

    def while_statement(self, block, size):
        """A loop that ends after a few rounds, because of a counter."""
        counter = self.new_name('k')
        block.counters.append(counter)
        limit = self.random.randint(1, 3)
        condition, is_true = self.condition(block, 1)
        body, run_body = self.statements(block, size)

        def run(memory):
            count = memory.variable(counter)
            count[0] = 0
            while count[0] < limit and is_true(memory):
                count[0] += 1
                run_body(memory)
        return (f'{counter} := 0;\nwhile ({counter} < {limit} and [{condition}]) '
                f'{{ {counter} := {counter} + 1; {body[2:-2]} }}'), run

    def cases_statement(self, block, size):
        """A switchcase, forcase or incase. The last two repeat, so each of their cases has a counter."""
        kind = self.random.choice(['switchcase', 'forcase', 'incase'])
        text = kind
        cases = []
        starts = ''
        for _ in range(self.random.randint(1, 3)):
            counter = self.new_name('k')
            block.counters.append(counter)
            starts += f'{counter} := 0;\n'
            condition, is_true = self.condition(block, 1)
            body, run_body = self.statements(block, size)
            text += (f'\ncase ({counter} < 2 and [{condition}]) '
                     f'{{ {counter} := {counter} + 1; {body[2:-2]} }}')
            cases.append((counter, is_true, run_body))
        default, run_default = self.statements(block, size)
        if kind != 'incase':
            text += f'\ndefault {default}'

        def run_case(memory, case):
            counter, is_true, run_body = case
            count = memory.variable(counter)
            if count[0] >= 2 or not is_true(memory):
                return False
            count[0] += 1
            run_body(memory)
            return True

        def run(memory):
            for counter, _, _ in cases:
                memory.variable(counter)[0] = 0
            if kind == 'incase':
                while any([run_case(memory, case) for case in cases]):
                    pass
            elif kind == 'forcase':
                while any(run_case(memory, case) for case in cases):
                    pass
                run_default(memory)
            elif not any(run_case(memory, case) for case in cases):
                run_default(memory)
        return starts + text, run

    # Conditions and expressions

    def condition(self, block, size):
        kind = self.random.choice(['comparison', 'and', 'or', 'not']) if size > 0 else 'comparison'
        if kind == 'comparison':
            (left, left_value), (right, right_value) = self.expression(block, 1), self.expression(block, 1)
            symbol = self.random.choice(list(COMPARISONS))
            return (f'{left} {symbol} {right}',
                    lambda memory: COMPARISONS[symbol](left_value(memory), right_value(memory)))
        left, left_true = self.condition(block, size - 1)
        if kind == 'not':
            return f'not [{left}]', lambda memory: not left_true(memory)
        right, right_true = self.condition(block, size - 1)
        if kind == 'and':
            return f'[{left}] and [{right}]', lambda memory: left_true(memory) and right_true(memory)
        return f'{left} or {right}', lambda memory: left_true(memory) or right_true(memory)

    def expression(self, block, size):
        """One to three terms. Without brackets they are worked out from left to right."""
        sign = self.random.choice(['', '', '-'])
        first, first_value = self.term(block, size)
        rest = [(self.random.choice('+-'), *self.term(block, size)) for _ in range(self.random.randint(0, 2))]

        def value(memory):
            self.count_step()
            result = to_32_bits(-first_value(memory)) if sign else first_value(memory)
            for symbol, _, next_value in rest:
                result = to_32_bits(ARITHMETIC[symbol](result, next_value(memory)))
            return result
        return sign + first + ''.join(f' {symbol} {text}' for symbol, text, _ in rest), value

    def term(self, block, size):
        text, value = self.factor(block, size)
        choice = self.random.random()
        if choice < 0.2:
            other, other_value = self.factor(block, size)
            return f'{text} * {other}', lambda memory: to_32_bits(value(memory) * other_value(memory))
        if choice < 0.35:
            number = self.random.randint(1, 9)
            return f'{text} / {number}', lambda memory: divide(value(memory), number)
        return text, value

    def factor(self, block, size):
        choice = self.random.random()
        if size > 0 and choice < 0.2:
            text, value = self.expression(block, size - 1)
            return f'({text})', value
        if size > 0 and choice < 0.45 and block.functions:
            name = self.random.choice(list(block.functions))
            return self.call(block, name, block.functions[name], size - 1)
        if choice < 0.8:
            name = self.random.choice(list(block.names))
            return name, lambda memory: memory.variable(name)[0]
        number = self.random.randint(0, 99)
        return str(number), lambda memory: number
