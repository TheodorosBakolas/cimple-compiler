class CimpleError(Exception):
    """A mistake in the program that is being compiled."""

    def __init__(self, line, message):
        super().__init__(f'line {line}: {message}')
        self.line = line
