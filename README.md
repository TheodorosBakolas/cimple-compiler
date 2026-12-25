# Cimple Compiler

A compiler for Cimple, a small teaching language, written from scratch in Python. It turns a program into assembly code for MIPS processors, and it can run the result too.

This was the project of the [Compilers](https://www.cse.uoi.gr/course/compilers/?lang=en) course at the Department of Computer Science and Engineering, University of Ioannina. The first commit holds my version from May 2021, which stopped at the intermediate code. In December 2026 I came back to it, fixed its bugs, gave it a clear structure and wrote the missing part: the checks on names and the MIPS code.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/steps-dark.webp">
  <img alt="A small program in Cimple, the intermediate code the compiler makes from it, and the MIPS assembly for one of its lines. The program prints 55" src="images/steps-light.webp" width="100%">
</picture>
</p>

## What it can do

- **The whole language:** functions and procedures that can call themselves and sit inside each other, `if`, `while` and the three "case" statements of Cimple, and arguments passed by value (`in`) or by reference (`inout`).
- **Clear messages:** it stops at the first mistake and says what is wrong and on which line.
- **Real assembly:** apart from loading a number, every line it writes is one real MIPS instruction, so the code also runs in simulators such as [MARS](https://github.com/dpetersanderson/MARS).
- **C as a second output:** every program is also written as C.

Numbers go up to 2,147,483,647, the largest one that fits in a MIPS register. The definition of Cimple allows twice as much.

```
wrong.ci: line 10: 'half' needs 1 argument, not 2
wrong.ci: line 11: 'b' is not declared
```

## How it works

| Step | File | What it does |
|---|---|---|
| 1 | `lexer.py` | Splits the text into names, numbers, keywords and symbols |
| 2 | `parser.py` | Checks the grammar and writes the intermediate code, a list of simple steps |
| | `symbols.py` | Keeps the names each block declares, and their place in memory |
| 3 | `mips.py` | Turns each step into MIPS instructions |
| | `c_code.py` | Turns each step into C |

Start with `parser.py`: it has one method for each rule of the grammar.

The two hardest parts:

- **Jumps to places that don't exist yet.** When the compiler reads `while (a < b)`, it doesn't know where the loop ends. It leaves the jump open and fills in the target later.
- **Variables of the blocks around.** A procedure inside another one can use the outer one's variables, even when it calls itself many times. Every call keeps a link to the right block around it, and the code follows these links.

## Run it

You need Python 3.10 or newer and nothing else. From the project folder:

```
python -m cimple examples/primes.ci --run
```

This writes `primes.int` (the intermediate code), `primes.asm` (the MIPS assembly) and `primes.c` next to the program, then runs it with a small simulator that comes with the compiler. Without `--run` it only compiles.

| Example | What it shows |
|---|---|
| `squares.ci` | The program in the picture |
| `primes.ci` | Functions that call other functions |
| `fibonacci.ci` | A function that calls itself |
| `sort.ci` | `inout` arguments, and a procedure inside another |
| `cases.ci` | `switchcase`, `forcase` and `incase` |
| `lcm.ci` | A loop with input |

## Tests

```
python -m unittest
```

The tests run 99% of the code. One of them writes 200 random programs, works out separately what each should print, and compares. If GCC is installed, some programs are also compiled as C and compared. I ran random programs in MARS too, and all gave the right numbers.
