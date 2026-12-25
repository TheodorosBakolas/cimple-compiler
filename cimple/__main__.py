"""The command line: python -m cimple program.ci"""

import argparse
import sys
from pathlib import Path

from cimple import CimpleError, compile_source
from cimple.lexer import LARGEST_NUMBER
from cimple.simulator import ProgramStopped, Simulator


def main(arguments=None):
    parser = argparse.ArgumentParser(prog='python -m cimple', description='Compiles a Cimple program.')
    parser.add_argument('program', type=Path, help='the program, for example examples/primes.ci')
    parser.add_argument('-o', '--output', type=Path, help='the folder for the results (default: next to the program)')
    parser.add_argument('--run', action='store_true', help='run the program after compiling it')
    options = parser.parse_args(arguments)

    try:
        # Only comments can hold other characters, so it doesn't matter if some of them can't be read.
        source = options.program.read_text(encoding='utf-8-sig', errors='replace')
        compiled = compile_source(source)
        save(compiled, options.output or options.program.parent, options.program.stem)
        if options.run:
            Simulator(compiled.mips, read_number, lambda text: print(text, end='')).run()
    except OSError as error:
        sys.exit(f'{error.filename}: {error.strerror}')
    except (CimpleError, ProgramStopped) as error:
        sys.exit(f'{options.program}: {error}')


def save(compiled, folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    for extension, text in (('int', compiled.quads), ('asm', compiled.mips), ('c', compiled.c)):
        path = folder / f'{name}.{extension}'
        path.write_text(text, encoding='utf-8')
        print(f'Wrote {path}', file=sys.stderr)


def read_number():
    try:
        number = int(input())
    except EOFError:
        raise ProgramStopped('the program needs another number as input') from None
    except ValueError:
        raise ProgramStopped('the input must be a whole number') from None
    if abs(number) > LARGEST_NUMBER:
        raise ProgramStopped(f'the input must be between -{LARGEST_NUMBER} and {LARGEST_NUMBER}')
    return number


if __name__ == '__main__':
    main()
