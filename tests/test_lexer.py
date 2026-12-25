import unittest

from cimple import CimpleError
from cimple.lexer import END, NAME, NUMBER, tokenize


class LexerTest(unittest.TestCase):

    def kinds(self, source):
        return [token.kind for token in tokenize(source)]

    def test_names_numbers_and_keywords(self):
        self.assertEqual(['while', NAME, NUMBER, END], self.kinds('while while1 42'))

    def test_symbols_without_spaces(self):
        self.assertEqual([NAME, '<=', NAME, '<>', '(', NAME, ':=', '-', NUMBER, ')', END], self.kinds('a<=b<>(c:=-1)'))

    def test_comments_are_skipped_but_their_lines_count(self):
        tokens = tokenize('a # one\ntwo\nthree #b\nc')
        self.assertEqual([('a', 1), ('b', 3), ('c', 4)], [(token.text, token.line) for token in tokens[:-1]])

    def test_an_empty_file_has_only_the_end(self):
        self.assertEqual([END], self.kinds(''))

    def test_mistakes(self):
        for source, message in {
            'a\n?': "line 2: unknown character '?'",
            'a : b': "line 1: unknown character ':'",
            '12ab': 'line 1: a name must start with a letter, not a digit',
            'a\n# never closed\n\n': "line 2: this comment has no closing '#'",
            '2147483648': 'line 1: 2147483648 is too large, the largest number is 2147483647',
            'x' * 31: f"line 1: the name '{'x' * 31}' is longer than 30 characters",
        }.items():
            with self.subTest(source), self.assertRaises(CimpleError) as caught:
                tokenize(source)
            self.assertEqual(message, str(caught.exception))

    def test_the_largest_number_and_the_longest_name_are_allowed(self):
        self.assertEqual([NUMBER, NAME, END], self.kinds('2147483647 ' + 'x' * 30))


if __name__ == '__main__':
    unittest.main()
