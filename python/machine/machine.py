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
     
    registerFile = None 

    instructin_buffer = None

    instruction_0 = None 
    instruction_1 = None 

    input_buffer = None
    output_buffer = None


    def __init__(self, data_memory_size, input_buffer): 
        assert data_memory_size > 0, "Data_memory size should be non-zero"
        
        self.data_memory_size = data_memory_size
        self.data_memory = [0] * data_memory_size
        self.data_address = 0 
        
        self.registerFile = RegisterFile(32)

        self.instructin_buffer = [0] * 2

        self.instruction_0 = 0
        self.instruction_1 = 0 

        self.input_buffer = input_buffer
        self.output_buffer = []

    
    def signal_latch_register(self, register):
        self.register[register] = self.data_memory[self.data_address]

    def signal_wr(self, sel): 
        opcode = sel["opcode"]

        if opcode is Opcode.SW.name: 
            rs1 = sel["rs1"]
            rs2 = sel["rs2"]
            imm = sel["imm"]
            
            memory_address = self.registerFile.read_register(rs2) + imm 
            value = self.registerFile.read_register(rs1) & 0xFFFF_FFFF 
            self.data_memory[memory_address:memory_address+4] = list(value.to_bytes(4, byteorder='little'))

        if opcode is Opcode.SB.name: 
            rs1 = sel["rs1"]
            rs2 = sel["rs2"]
            imm = sel["imm"]
            
            memory_address = self.registerFile.read_register(rs2) + imm
            value = self.registerFile.read_register(rs1) & 0xFF
            self.data_memory[memory_address] = value

    def signal_rd(self, sel):
        opcode = sel["opcode"] 
        
        if opcode is Opcode.LW.name:
            rs1 = sel["rs1"]
            imm = sel["imm"] 
            memory_address = self.registerFile.read_register(rs1) + imm
            
            value = self.data_memory[memory_address:memory_address+4]
            result = int.from_bytes(value, byteorder="little", signed=False)
            return result

        if opcode is Opcode.LB.name:
            rs1 = sel["rs1"]
            imm = sel["imm"] 
            memory_address = self.registerFile.read_register(rs1) + imm
            value = self.data_memory[memory_address]
            return value

        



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
    register_file = None

    def __init__(self, program, data_path):
        self.program = program 
        self.program_counter = 0 
        self.data_path = data_path
        self._tick = 0 
        self.step = 0
        self.register_file = data_path.registerFile

    def tick(self): 
        self._tick += 1

    def current_tick(self):
        return self._tick

    def pc_next(self): 
        self.program_counter += 4

    def pc_offset(self, offset):
        self.program_counter += offset - 4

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
            sum = self.register_file.read_register(rs1) + imm
            self.register_file.write_register(rd, sum)

        if opcode is Opcode.ADD.name:    
            rs1 = instr["rs1"]
            rs2 = instr["rs2"]
            rd = instr["rd"]
            self.tick()
            sum = self.register_file.read_register(rs1) + self.register_file.read_register(rs2)
            self.register_file.write_register(rd, sum)


        if opcode in (Opcode.SW.name, Opcode.SB.name):
            self.data_path.signal_wr(instr)
            self.tick()

        if opcode in (Opcode.LW.name, Opcode.LB.name):
            rd = instr["rd"]
            value = self.data_path.signal_rd(instr)
            self.register_file.write_register(rd, value)
            self.tick()

        if opcode is Opcode.BEQ.name: 
            rs1 = instr["rs1"]
            rs2 = instr["rs2"]
            imm = instr["imm"]
            value_rs1 = self.register_file.read_register(rs1)
            value_rs2 = self.register_file.read_register(rs2)
            if (value_rs1 == value_rs2): 
                self.pc_offset(imm)
            self.tick()

        if opcode is Opcode.BNE.name: 
            rs1 = instr["rs1"]
            rs2 = instr["rs2"]
            imm = instr["imm"]
            value_rs1 = self.register_file.read_register(rs1)
            value_rs2 = self.register_file.read_register(rs2)
            if (value_rs1 != value_rs2): 
                self.pc_offset(imm)    
            self.tick()

        if opcode is Opcode.JAL.name:
            rd = instr["rd"]
            imm = instr["imm"]
            pc_next = self.program_counter
            self.register_file.write_register(rd, pc_next)
            self.pc_offset(imm)
            self.tick

        if opcode is Opcode.JALR.name: 
            rd = instr["rd"]
            pc_next = self.program_counter + 4
            self.register_file.write_register(rd, pc_next)
            rs1 = instr["rs1"]
            imm = instr["imm"]
            address = (self.register_file.read_register(rs1) + imm) & 0xFFFF_FFFC
            self.program_counter = address
            self.tick()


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

def simulation(binary_code, input_tokens, data_memory_size, limit):
    
    code_size = int.from_bytes(binary_code[0:4], 'little')
    code = from_bytes(binary_code[8:(code_size*4)+8])
    data_size = int.from_bytes(binary_code[4:8], 'little')
    
    data_path = DataPath(data_memory_size, input_tokens)
    control_unit = ControlUnit(code, data_path)
    data = list(binary_code[(code_size*4)+8:])
    for i in range(0, data_size): 
        data_path.data_memory[256 + i] = data[i]
    logging.debug("%s", control_unit)
    try: 
        while control_unit._tick < limit: 
            control_unit.process_next_tick()
            logging.debug("%s", control_unit)
    except EOFError:
        logging.warning("Input buffer is empty!")
    except StopIteration: 
        pass

    print(control_unit.data_path.registerFile.registers)
    print(control_unit.data_path.data_memory[0:8])
    print(control_unit.data_path.data_memory[256:270])
    print(control_unit.data_path.data_memory[0x80:0x84])
    if control_unit._tick >= limit: 
        logging.warning("Limit exceeded!")
    logging.info("output_buffer: %s", repr("".join(data_path.output_buffer)))
    return "".join(data_path.output_buffer), control_unit.current_tick()

def main(code_file, input_file):
    with open(code_file, "rb") as file: 
        binary_code = file.read()
    with open(input_file, encoding="utf-8") as file:
        input_text = file.read()
        input_token = []
        for char in input_text: 
            input_token.append(char)

    output, ticks = simulation(
        binary_code,
        input_tokens=input_token,
        data_memory_size=0xFFFF,
        limit=2000,
    )

    print("".join(output))
    print("ticks:", ticks)

if __name__ == "__main__": 
    logging.getLogger().setLevel(logging.DEBUG)
    assert len(sys.argv) == 3, "Wrong arguments: machine.py <code_file> <input_file>"
    _, code_file, input_file = sys.argv
    main(code_file, input_file)    