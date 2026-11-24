import os 
import sys 
from enum import Enum, auto
from dataclasses import dataclass

from isa import Opcode, Instruction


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

        if value == 't': 
            return Token(TokenType.BOOLEAN, value, start)

        if value == 'nil':
            return Token(TokenType.BOOLEAN, value, start)

        if value.isdigit() or (len(value) > 1 and value[0] in '+-' and value[1:].isdigit()):
            return Token(TokenType.NUMBER, value, start)

        return Token(TokenType.SYMBOL, value, start)

class Parser(): 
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

        if token.type == TokenType.STRING:
            return self.advance().value 

        if token.type == TokenType.BOOLEAN:
            return self.advance().value

        if token.type == TokenType.SYMBOL:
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

class Generator:
    def __init__(self): 
        self.instructions = []
        self.registers = ["r1", "r2", "r3", "r4", "r5", "r6", "r7", "r8"]
        self.free_registers = self.registers.copy()
        self.address = 0x10
        self.global_variables = {}
        self.local_variavles = {}
        self.functions = {}

    def allocate_register(self): 
        if not self.free_registers:
            raise RuntimeError("Not enough registers")
        return self.free_registers.pop(0)

    def free_register(self, register): 
        self.free_registers.append(register)

    def emit(self, opcode, *args): 
        self.instructions.append([self.address, opcode, *args])
        self.address += 4

    def generate_ast(self, ast): 
        for i in ast:
            self.generate(i)
        self.emit('HALT')


    def generate(self, node): 
        if isinstance(node, int): 
            register = self.allocate_register()
            self.emit("ADDI", register, "zero" ,node)
            return register
        
        if node == 't': 
            register = self.allocate_register()
            self.emit("ADDI", register, "zero", 1)
            return register

        if node == 'nil': 
            register = self.allocate_register()
            self.emit("ADDI", register, "zero", 0)
            return register

        if node in list(self.global_variables): 
            register = self.allocate_register()
            self.emit("ADDI", register, "zero", self.global_variables[node])
            self.emit("LW", register, f'0({register})')
            return register

        if isinstance(node, list): 
            operation = node[0]

            if isinstance(operation, list): 
                return self.generate(operation)
            
            if operation in OPERACTION:
                return self.generate_binary(node, OPERACTION.get(operation))

            if operation == 'setq': 
                return self.generate_binary_setq(node)
            
            if operation == 'defun': 
                return self.generate_binary_defun(node)

            if operation == 'if': 
                return self.generate_binary_if(node)

            if operation == 'loop':
                return self.generate_binary_loop(node)


            if operation in list(self.functions.keys()):
                return self.emit("JAL", "rd", self.functions[operation][0] - self.address)
            

        raise ValueError(f"Unsupported expression: {node}")

    def generate_binary_loop(self, node):
        variable = node[2]
        start_value = node[4]
        limit = node[6]
        body = node[8:]

        address = self.allocate_global_variable(variable)

        register = self.generate(start_value)
        self.emit("SW", address, register)
        self.free_register(register)

        loop_start = self.address 
        register = self.allocate_register()
        self.emit("ADDI", register, 'zero', address)
        limit_register = self.generate(limit)
        exit_index = len(self.instructions)
        self.emit("BGE", register, limit_register, None)
        self.free_register(register)
        self.free_register(limit_register)

        for expression in body: 
            self.generate(expression)

        register = self.allocate_register()
        self.emit("ADDI", register, 'zero', address)
        self.emit("ADDI", register, register, 1)
        self.emit("SW", address, register)
        self.free_register(register)

        self.emit("JAL", 'zero', loop_start)
        self.instructions[exit_index][4] = self.address



    def generate_binary_if(self, node):
        condition = self.generate(node[1])

        beq_index = len(self.instructions)
        self.emit('BEQ', condition, None)        

        self.generate(node[2])
        
        jmp_index = len(self.instructions)
        self.emit('JAL', 'zero' ,None)
        
        else_address = self.address
        self.generate(node[3])
        end_address = self.address
        
        self.instructions[beq_index][3] = else_address
        self.instructions[jmp_index][3] = end_address



    def generate_binary_defun(self, node):
        name = node[1]
        if not isinstance(node[2], list): 
            SyntaxError("Not found parametrs")
        self.functions[name] = (self.address,  node[2])
        self.generate(node[3])
        self.emit("JALR", "zero", "ra", "0")

    def generate_binary_setq(self, node):
        
        name = node[1]
        value = self.generate(node[2])

        address = self.allocate_global_variable(name)
        register = self.allocate_register()
        self.emit("ADDI", register, address)
        self.emit("SW", register, value)
        return value

    def allocate_global_variable(self, name):
        if name not in self.global_variables:
            address = len(self.global_variables) * 4
            self.global_variables[name] = address

        return self.global_variables[name]

    def generate_binary(self, node, opcode):
        result = self.generate(node[1])

        for argument in node[2:]: 
            right = self.generate(argument)

            self.emit(opcode, result, result, right)

            self.free_register(right)
        return result

    def get_global_variable(self, name):
        if name not in self.global_variables:
            raise ValueError(f"Undefined variable: {name}")

        return self.global_variables[name]

OPERACTION = {
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
    "/": "DIV",
    "%": "REM",
    "and": "AND",
    "or": "OR",
    "&": "AND",
    "|": "OR",
    "=": "BEQ",
    "!=": "BNE",
    "<": "BLT",
    ">=": "BGE"
}


code = '(setq x 1) (setq y 2) (+ x y)'
lexer = Lexer(code)
tokens = lexer.tokenize()

parser = Parser(tokens)
ast = parser.parse_program()
print(ast)

generator = Generator()
generator.generate_ast(ast)

for instruction in generator.instructions: 
    print(instruction)

print(generator.global_variables)