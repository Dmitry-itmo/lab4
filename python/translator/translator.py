import os
import sys

from generator import Generator
from lexer import Lexer
from parse import Parser
from isa import to_bytes, to_hex, from_bytes

def main(source, target):
    library_path = ".\\stdlib\\string.lisp"
    assert source.endswith(".lisp"), "Wrong argument: <input_file> should be .lisp format"
    with open(source, encoding="utf-8") as f: 
        source = f.read() 

    with open(library_path, "r", encoding="utf-8") as file:
        library_source = file.read()

    source = library_source + "\n" + source


    lexer = Lexer(source)
    tokens = lexer.tokenize()

    parser = Parser(tokens)
    tree = parser.parse_program()

    generator = Generator()
    generator.generate_ast(tree)

    code = generator.instructions
    data = generator.data_memory
    binary_code = to_bytes(code, data)
    hex_code = to_hex(code, data)
    end = int.from_bytes(binary_code[0:4], byteorder="little")*4 + 8
    decoded = from_bytes(binary_code[8:end])
    for address, instruction in decoded.items():
        print(address, instruction)
    os.makedirs(os.path.dirname(os.path.abspath(target)) or ".", exist_ok=True)

    if target.endswith(".bin"):
        with open(target, "wb") as f:
            f.write(binary_code)
        with open(target[:-4] + ".hex", "w") as f:
            f.write(hex_code)

if __name__ == "__main__": 
    assert len(sys.argv) == 3, "Wrong arguments: translator.py <input_file> <target_file>"
    _, source, target = sys.argv
    main(source, target)
