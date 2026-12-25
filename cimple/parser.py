"""Step 2: checks the program and turns it into quads.

There is one method for each rule of the grammar. Jumps forward are written before their target is
known, so conditions return two lists of quads: the jumps to fill in for "true" and those for "false".
"""

from cimple.errors import CimpleError
from cimple.lexer import END, NAME, NUMBER, tokenize
from cimple.quads import BY_REFERENCE, BY_VALUE, COMPARISONS, RESULT, Block, QuadList
from cimple.symbols import Scope, Subprogram, Variable


class Parser:

    def __init__(self, source):
        self.tokens = tokenize(source)
        self.position = 0
        self.quads = QuadList()
        self.blocks = []
        self.scope = None       # the names of the block being read
        self.subprogram = None  # the block being read
        self.subprogram_count = 0
        self.temporary_count = 0

    # Reading tokens

    @property
    def token(self):
        return self.tokens[self.position]

    def accept(self, *kinds):
        """Moves past the current token and returns its text, if it is one of these kinds."""
        token = self.token
        if token.kind not in kinds:
            return None
        self.position += 1
        return token.text or token.kind

    def expect(self, kind):
        text = self.accept(kind)
        if text is None:
            raise self.expected(kind if kind in (NAME, END) else f"'{kind}'")
        return text

    def expected(self, wanted):
        """The error for a token that doesn't belong here."""
        token = self.token
        found = token.kind if token.kind == END else f"'{token.text}'"
        return CimpleError(token.line, f'expected {wanted} but found {found}')

    def error(self, message):
        """The error for something that was just read."""
        return CimpleError(self.tokens[self.position - 1].line, message)

    # The program and its parts

    def program(self):
        self.expect('program')
        self.block(Subprogram(self.expect(NAME), 'program', level=-1, label='main'))
        self.expect('.')
        self.expect(END)

    def block(self, subprogram):
        outer = self.scope, self.subprogram
        self.scope, self.subprogram = Scope(self.scope), subprogram
        for name, by_reference in subprogram.parameters:
            self.declare(name, by_reference)
        self.declarations()
        self.subprograms()

        start = self.quads.emit('begin_block', subprogram)
        self.statements()
        if subprogram.kind == 'program':
            self.quads.emit('halt')
        end = self.quads.emit('end_block', subprogram)
        self.blocks.append(Block(subprogram, self.scope, start, end))

        if subprogram.kind == 'function' and not subprogram.has_return:
            raise self.error(f"function '{subprogram}' has no return")
        self.scope, self.subprogram = outer

    def declarations(self):
        while self.accept('declare'):
            if self.token.kind == NAME:
                self.declare(self.expect(NAME))
                while self.accept(','):
                    self.declare(self.expect(NAME))
            self.expect(';')

    def declare(self, name, by_reference=False):
        self.check_new(name)
        self.scope.add_variable(name, by_reference)

    def check_new(self, name):
        if name in self.scope.names:
            raise self.error(f"'{name}' is declared twice")

    def subprograms(self):
        while kind := self.accept('function', 'procedure'):
            name = self.expect(NAME)
            self.check_new(name)
            self.subprogram_count += 1
            label = f'{kind}{self.subprogram_count}_{name}'
            subprogram = Subprogram(name, kind, self.scope.level, label, self.parameters())
            self.scope.add_subprogram(subprogram)
            self.block(subprogram)

    def parameters(self):
        parameters = []
        self.expect('(')
        if self.token.kind != ')':
            parameters.append(self.parameter())
            while self.accept(','):
                parameters.append(self.parameter())
        self.expect(')')
        return parameters

    def parameter(self):
        by_reference = self.passing_mode() == 'inout'
        return self.expect(NAME), by_reference

    def passing_mode(self):
        mode = self.accept('in', 'inout')
        if not mode:
            raise self.expected("'in' or 'inout'")
        return mode

    # Statements

    def statements(self):
        if self.accept('{'):
            self.statement()
            while self.accept(';'):
                self.statement()
            self.expect('}')
        else:
            self.statement()
            self.expect(';')

    def statement(self):
        """Reads one statement. An empty one is allowed."""
        if self.token.kind == NAME:
            self.assignment()
        elif self.accept('if'):
            self.if_statement()
        elif self.accept('while'):
            self.while_statement()
        elif self.accept('switchcase'):
            self.switchcase_statement()
        elif self.accept('forcase'):
            self.forcase_statement()
        elif self.accept('incase'):
            self.incase_statement()
        elif self.accept('call'):
            self.call_statement()
        elif self.accept('return'):
            self.return_statement()
        elif self.accept('input'):
            self.input_statement()
        elif self.accept('print'):
            self.print_statement()

    def assignment(self):
        variable = self.variable()
        self.expect(':=')
        self.quads.emit(':=', self.expression(), '_', variable)

    def if_statement(self):
        when_false = self.condition_and_statements()
        skip_else = self.quads.emit('jump')
        self.quads.backpatch(when_false, self.quads.next_number)
        if self.accept('else'):
            self.statements()
        self.quads.backpatch([skip_else], self.quads.next_number)

    def while_statement(self):
        start = self.quads.next_number
        when_false = self.condition_and_statements()
        self.quads.emit('jump', '_', '_', start)
        self.quads.backpatch(when_false, self.quads.next_number)

    def switchcase_statement(self):
        """Runs the first case that is true, or the default."""
        jumps_to_end = []
        while self.accept('case'):
            when_false = self.condition_and_statements()
            jumps_to_end.append(self.quads.emit('jump'))
            self.quads.backpatch(when_false, self.quads.next_number)
        self.expect('default')
        self.statements()
        self.quads.backpatch(jumps_to_end, self.quads.next_number)

    def forcase_statement(self):
        """Runs the first case that is true and starts again. When none is true, runs the default and ends."""
        start = self.quads.next_number
        while self.accept('case'):
            when_false = self.condition_and_statements()
            self.quads.emit('jump', '_', '_', start)
            self.quads.backpatch(when_false, self.quads.next_number)
        self.expect('default')
        self.statements()

    def incase_statement(self):
        """Runs every case that is true, and starts again if there was one."""
        found = self.new_temporary()
        start = self.quads.emit(':=', 0, '_', found)
        while self.accept('case'):
            when_false = self.condition_and_statements()
            self.quads.emit(':=', 1, '_', found)
            self.quads.backpatch(when_false, self.quads.next_number)
        self.quads.emit('=', found, 1, start)

    def condition_and_statements(self):
        """Reads "( condition ) statements" and returns the jumps for when the condition is false."""
        self.expect('(')
        when_true, when_false = self.condition()
        self.expect(')')
        self.quads.backpatch(when_true, self.quads.next_number)
        self.statements()
        return when_false

    def call_statement(self):
        procedure = self.find(self.expect(NAME))
        self.check_kind(procedure, 'procedure')
        self.call(procedure)

    def return_statement(self):
        if self.subprogram.kind != 'function':
            raise self.error("'return' is only allowed in a function")
        self.subprogram.has_return = True
        self.expect('(')
        self.quads.emit('retv', self.expression())
        self.expect(')')

    def input_statement(self):
        self.expect('(')
        self.quads.emit('inp', self.variable())
        self.expect(')')

    def print_statement(self):
        self.expect('(')
        self.quads.emit('out', self.expression())
        self.expect(')')

    # Conditions

    def condition(self):
        when_true, when_false = self.and_condition()
        while self.accept('or'):
            self.quads.backpatch(when_false, self.quads.next_number)
            more_true, when_false = self.and_condition()
            when_true += more_true
        return when_true, when_false

    def and_condition(self):
        when_true, when_false = self.simple_condition()
        while self.accept('and'):
            self.quads.backpatch(when_true, self.quads.next_number)
            when_true, more_false = self.simple_condition()
            when_false += more_false
        return when_true, when_false

    def simple_condition(self):
        if self.accept('not'):
            when_true, when_false = self.condition_in_brackets()
            return when_false, when_true
        if self.token.kind == '[':
            return self.condition_in_brackets()
        return self.comparison()

    def condition_in_brackets(self):
        self.expect('[')
        jumps = self.condition()
        self.expect(']')
        return jumps

    def comparison(self):
        left = self.expression()
        operator = self.accept(*COMPARISONS)
        if not operator:
            raise self.expected('a comparison (= <> < <= > >=)')
        right = self.expression()
        return [self.quads.emit(operator, left, right)], [self.quads.emit('jump')]

    # Expressions. Each method returns where the value is: a number or a variable.

    def expression(self):
        sign = self.accept('+', '-')
        value = self.term()
        if sign == '-':
            value = self.calculate('-', 0, value)
        while operator := self.accept('+', '-'):
            value = self.calculate(operator, value, self.term())
        return value

    def term(self):
        value = self.factor()
        while operator := self.accept('*', '/'):
            value = self.calculate(operator, value, self.factor())
        return value

    def factor(self):
        if self.token.kind == NUMBER:
            return int(self.expect(NUMBER))
        if self.accept('('):
            value = self.expression()
            self.expect(')')
            return value
        if self.token.kind != NAME:
            raise self.expected('a value')
        if self.tokens[self.position + 1].kind != '(':
            return self.variable()
        function = self.find(self.expect(NAME))
        self.check_kind(function, 'function')
        return self.call(function)

    def calculate(self, operator, left, right):
        result = self.new_temporary()
        self.quads.emit(operator, left, right, result)
        return result

    # Calls

    def call(self, subprogram):
        """Reads the arguments and calls the subprogram. Returns the result of a function."""
        # All arguments are worked out first: one of them can contain another call.
        for value, mode in self.arguments(subprogram):
            self.quads.emit('par', value, mode)
        result = None
        if subprogram.kind == 'function':
            result = self.new_temporary()
            self.quads.emit('par', result, RESULT)
        self.quads.emit('call', subprogram)
        return result

    def arguments(self, subprogram):
        arguments = []
        self.expect('(')
        if self.token.kind != ')':
            arguments.append(self.argument())
            while self.accept(','):
                arguments.append(self.argument())
        modes = [mode for _, mode in arguments]
        wanted = [BY_REFERENCE if by_reference else BY_VALUE for _, by_reference in subprogram.parameters]
        if len(modes) != len(wanted):
            arguments_word = 'argument' if len(wanted) == 1 else 'arguments'
            raise self.error(f"'{subprogram}' needs {len(wanted)} {arguments_word}, not {len(modes)}")
        if modes != wanted:
            raise self.error(f"'in' and 'inout' don't match the parameters of '{subprogram}'")
        self.expect(')')
        return arguments

    def argument(self):
        if self.passing_mode() == 'in':
            return self.expression(), BY_VALUE
        return self.variable(), BY_REFERENCE

    # Names

    def find(self, name):
        symbol = self.scope.find(name)
        if symbol is None:
            raise self.error(f"'{name}' is not declared")
        return symbol

    def variable(self):
        symbol = self.find(self.expect(NAME))
        if not isinstance(symbol, Variable):
            raise self.error(f"'{symbol}' is a {symbol.kind}, not a variable")
        return symbol

    def check_kind(self, symbol, kind):
        actual = 'variable' if isinstance(symbol, Variable) else symbol.kind
        if actual != kind:
            raise self.error(f"'{symbol}' is a {actual}, not a {kind}")

    def new_temporary(self):
        self.temporary_count += 1
        return self.scope.add_variable(f'T_{self.temporary_count}')
