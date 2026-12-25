"""Step 1: splits the text of a program into tokens."""

import string
from dataclasses import dataclass

from cimple.errors import CimpleError

KEYWORDS = {
    'program', 'declare', 'function', 'procedure', 'in', 'inout',
    'if', 'else', 'while', 'switchcase', 'forcase', 'incase', 'case', 'default',
    'call', 'return', 'input', 'print', 'not', 'and', 'or',
}
SYMBOLS = {':=', '<=', '>=', '<>', '+', '-', '*', '/', '=', '<', '>',
           '(', ')', '[', ']', '{', '}', ',', ';', '.'}

LETTERS = string.ascii_letters
DIGITS = string.digits

LONGEST_NAME = 30
LARGEST_NUMBER = 2 ** 31 - 1  # what fits in a MIPS register

NUMBER = 'a number'
NAME = 'a name'
END = 'the end of the file'


@dataclass(frozen=True)
class Token:
    kind: str  # NUMBER, NAME, END, or the keyword or symbol itself
    text: str
    line: int


def tokenize(source):
    """Returns the tokens of the program, with one END token after them."""
    tokens = []
    line = 1
    position = 0
    while position < len(source):
        char = source[position]
        start = position
        if char.isspace():
            position += 1
        elif char == '#':
            position = _end_of_comment(source, start, line)
        else:
            token = _read_token(source, start, line)
            tokens.append(token)
            position += len(token.text)
        line += source.count('\n', start, position)
    tokens.append(Token(END, '', line))
    return tokens


def _read_token(source, start, line):
    char = source[start]
    if char in DIGITS:
        return _read_number(source, start, line)
    if char in LETTERS:
        return _read_word(source, start, line)
    for text in (source[start:start + 2], char):
        if text in SYMBOLS:
            return Token(text, text, line)
    raise CimpleError(line, f"unknown character '{char}'")


def _read_number(source, start, line):
    text = _read_while(source, start, DIGITS)
    if source[start + len(text):start + len(text) + 1] in tuple(LETTERS):
        raise CimpleError(line, 'a name must start with a letter, not a digit')
    if int(text) > LARGEST_NUMBER:
        raise CimpleError(line, f'{text} is too large, the largest number is {LARGEST_NUMBER}')
    return Token(NUMBER, text, line)


def _read_word(source, start, line):
    text = _read_while(source, start, LETTERS + DIGITS)
    if text in KEYWORDS:
        return Token(text, text, line)
    if len(text) > LONGEST_NAME:
        raise CimpleError(line, f"the name '{text}' is longer than {LONGEST_NAME} characters")
    return Token(NAME, text, line)


def _read_while(source, start, allowed):
    end = start
    while end < len(source) and source[end] in allowed:
        end += 1
    return source[start:end]


def _end_of_comment(source, start, line):
    end = source.find('#', start + 1)
    if end == -1:
        raise CimpleError(line, "this comment has no closing '#'")
    return end + 1
