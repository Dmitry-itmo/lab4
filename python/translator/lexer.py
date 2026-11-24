from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    LEFT_BRACKET = auto()
    RIGHT_BRACKET = auto()
    SYMBOL = auto()
    NUMBER = auto()
    STRING = auto()
    BOOLEAN = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: str
    position: int


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.position = 0

    def tokenize(self):
        tokens = []
        while self.position < len(self.source):
            char = self.source[self.position]
            if char.isspace():
                self.position += 1
                continue
            if char == '(':
                tokens.append(Token(TokenType.LEFT_BRACKET, '(', self.position))
                self.position += 1
                continue
            if char == ')':
                tokens.append(Token(TokenType.RIGHT_BRACKET, ')', self.position))
                self.position += 1
                continue
            if char == '"':
                tokens.append(self.read_string())
                continue
            if char == ';':
                while self.source[self.position] != '\n':
                    self.position += 1
                continue
            tokens.append(self.read_symbol_or_number())
        tokens.append(Token(TokenType.EOF, '', self.position))
        return tokens

    def read_string(self):
        start = self.position
        self.position += 1
        value = ''
        while self.position < len(self.source):
            char = self.source[self.position]
            if char == '"':
                self.position += 1
                return Token(TokenType.STRING, '"' + value + '"', start)
            if char == '\\':
                self.position += 1
                if self.position >= len(self.source):
                    raise ValueError("Unterminated string")
                char = self.source[self.position]
                if char == 'n':
                    value += '\n'
                elif char == 't':
                    value += '\t'
                else:
                    value += char
                self.position += 1
                continue
            value += char
            self.position += 1
        raise ValueError("Unterminated string")

    def read_symbol_or_number(self):
        start = self.position
        value = ''
        while self.position < len(self.source):
            char = self.source[self.position]
            if char.isspace() or char in '();':
                break
            value += char
            self.position += 1
        if value == 't' or value == 'nil':
            return Token(TokenType.BOOLEAN, value, start)
        if value.isdigit() or (len(value) > 1 and value[0] in '+-' and value[1:].isdigit()):
            return Token(TokenType.NUMBER, value, start)
        return Token(TokenType.SYMBOL, value, start)
