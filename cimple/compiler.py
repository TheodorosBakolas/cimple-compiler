"""Runs the steps of the compiler one after the other."""

from dataclasses import dataclass

from cimple.c_code import CWriter
from cimple.errors import CimpleError
from cimple.mips import MipsWriter
from cimple.parser import Parser


@dataclass(frozen=True)
class Compiled:
    quads: str
    mips: str
    c: str


def compile_source(source):
    """Compiles the text of a program. Raises CimpleError if it has a mistake."""
    parser = Parser(source)
    try:
        parser.program()
    except RecursionError:
        raise CimpleError(parser.token.line, 'too many brackets or statements inside each other') from None
    return Compiled(str(parser.quads),
                    MipsWriter(parser.quads, parser.blocks).write(),
                    CWriter(parser.quads, parser.blocks).write())
