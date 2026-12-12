import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from translator.isa import Opcode, from_bytes

class DataPath: 
    data_memory_size = None 
    data_memory = None 
    data_address = None

    instruction_memory_size = None 
    instruction_memory = None
    instruction_address = None
     
    registerFile = None 

    instructin_buffer = None

    instruction_0 = None 
    instruction_1 = None 

    output_buffer = ""


    def __init__(self, data_memory_size, instruction_memory_size, input_tokens): 
        assert data_memory_size > 0, "Data_memory size should be non-zero"
        assert instruction_memory_size > 0, "Data_memory size should be non-zero"
        
        self.data_memory_size = data_memory_size
        self.data_memory = [0] * data_memory_size
        self.data_address = 0 
        
        self.registerFile = RegisterFile(32)

        self.instructin_buffer = [0] * 2

        self.instruction_0 = 0
        self.instruction_1 = 0 

        self.instruction_memory_size = instruction_memory_size
        self.instruction_memory = [0] * instruction_memory_size
        self.instruction_address = 0

    
    def signal_latch_register(self, register):
        self.register[register] = self.data_memory[self.data_address]

    def signal_wr(self, sel): 
        assert sel in {
            Opcode.LW,
            Opcode.LB
        }, "internal error, incorrect selector: {}".format(sel)



class RegisterFile:
    registers = None
    
    def __init__(self, count):
        assert count > 0, "Count register size should be non-zero"
        self.registers = [0] * count

    def write_register(self, register, data): 
        if register == 0: 
            return
        self.registers[register] = data

    def read_register(self, register):
        if register == 0: 
            return 0 
        return self.registers[register]


class ControlUnit: 
    program = None 
    program_counter = None 
    data_path = None 
    _tick = None 
    step = None

    def __init__(self, program, data_path):
        self.program = program 
        self.program_counter = 0 
        self.data_path = data_path
        self._tick = 0 
        self.step = 0

    def tick(self): 
        self._tick += 1

    def current_tick(self):
        return self._tick

    def pc_next(self): 
        self.program_counter += 4

    def pc_offset(self, offset):
        self.program_counter += offset 

    def process_next_tick(self):
        instr = self.program[self.program_counter]
        opcode = instr["opcode"]
        self.tick()
        self.pc_next()
        if opcode is Opcode.HALT.name:
            raise StopIteration()
        
        if opcode is Opcode.ADDI.name: 
            rs1 = instr["rs1"]
            rd = instr["rd"]
            imm = instr["imm"]
            self.tick()
            sum = self.data_path.registerFile.read_register(rs1) + imm
            self.data_path.registerFile.write_register(rd, sum)

        if opcode is Opcode.ADD.name:    
            rs1 = instr["rs1"]
            rs2 = instr["rs2"]
            rd = instr["rd"]
            self.tick()
            sum = self.data_path.registerFile.read_register(rs1) + self.data_path.registerFile.read_register(rs2)
            self.data_path.registerFile.write_register(rd, sum)

        if opcode is Opcode.JAL.name:
            rd = instr["rd"]
            imm = instr["imm"]
            print(rd)
            pc_next = self.program_counter + 4
            self.data_path.registerFile.write_register(rd, pc_next)
            self.pc_offset(imm)
            self.tick


    def __repr__(self):
        state_repr = "TICK: {:3} PC: {:3}/{} ADDR: {:3}".format(
            self._tick,
            self.program_counter,
            self.step,
            self.data_path.data_address
        )

        instr = self.program[self.program_counter]
        opcode = instr["opcode"]
        instr_repr = str(opcode)
        instr_hex = f"{instr["bin"]}"

        return "{} \t{:4} [{}]".format(state_repr, instr_repr, instr_hex)

def simulation(code, input_tokens, data_memory_size, instruction_memory_size,limit):
    data_path = DataPath(data_memory_size, instruction_memory_size, input_tokens)
    control_unit = ControlUnit(code, data_path)

    logging.debug("%s", control_unit)
    try: 
        while control_unit._tick < limit: 
            control_unit.process_next_tick()
            logging.debug("%s", control_unit)
    except EOFError:
        logging.warning("Input buffer is empty!")
    except StopIteration: 
        pass

    if control_unit._tick >= limit: 
        logging.warning("Limit exceeded!")
    logging.info("output_buffer: %s", repr("".join(data_path.output_buffer)))
    return "".join(data_path.output_buffer), control_unit.current_tick()

def main(code_file, input_file):
    with open(code_file, "rb") as file: 
        binary_code = file.read()
    code = from_bytes(binary_code)

    with open(input_file, encoding="utf-8") as file:
        input_text = file.read()
        input_token = []
        for char in input_text: 
            input_token.append(char)

    output, ticks = simulation(
        code,
        input_tokens=input_token,
        data_memory_size=100,
        instruction_memory_size=100,
        limit=100,
    )

    print("".join(output))
    print("ticks:", ticks)

if __name__ == "__main__": 
    logging.getLogger().setLevel(logging.DEBUG)
    assert len(sys.argv) == 3, "Wrong arguments: machine.py <code_file> <input_file>"
    _, code_file, input_file = sys.argv
    main(code_file, input_file)    