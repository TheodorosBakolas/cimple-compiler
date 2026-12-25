"""A compiler from Cimple, a small teaching language, to MIPS assembly and C."""

from cimple.compiler import Compiled, compile_source
from cimple.errors import CimpleError

__all__ = ['Compiled', 'CimpleError', 'compile_source']
