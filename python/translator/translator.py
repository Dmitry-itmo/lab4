from generator import Generator
from lexer import Lexer
from parse import Parser

code = '(defun foo() (+ 1 1)) (loop for i from 1 to 10 do (foo))'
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
