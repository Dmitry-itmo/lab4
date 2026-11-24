from lexer import Token, TokenType


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    def current_token(self) -> Token:
        return self.tokens[self.position]

    def advance(self):
        token = self.current_token()
        self.position += 1
        return token

    def parse_expression(self):
        token = self.current_token()
        if token.type == TokenType.LEFT_BRACKET:
            return self.parse_list()
        if token.type == TokenType.NUMBER:
            return int(self.advance().value)
        if token.type in (TokenType.STRING, TokenType.BOOLEAN, TokenType.SYMBOL):
            return self.advance().value
        raise SyntaxError("Unexpected token")

    def parse_list(self):
        self.expect(TokenType.LEFT_BRACKET)
        result = []
        while self.current_token().type != TokenType.RIGHT_BRACKET:
            if self.current_token().type == TokenType.EOF:
                raise SyntaxError("Unclosed list")
            result.append(self.parse_expression())
        self.expect(TokenType.RIGHT_BRACKET)
        return result

    def expect(self, token_type: TokenType) -> Token:
        token = self.current_token()
        if token.type != token_type:
            raise SyntaxError("Unexpected token")
        return self.advance()

    def parse_program(self):
        result = []
        while self.current_token().type != TokenType.EOF:
            result.append(self.parse_expression())
        return result
