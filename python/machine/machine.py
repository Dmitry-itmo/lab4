import logging
import sys
from python.translator.isa import Opcode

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


    def __init__(self, data_memory_size, instruction_memory_size): 
        assert data_memory_size > 0, "Data_memory size should be non-zero"
        assert instruction_memory_size > 0, "Data_memory size should be non-zero"
        
        self.data_memory_size = data_memory_size
        self.data_memory = [0] * data_memory_size
        self.data_address = 0 
        
        self.registerFile = RegisterFile()

        self.instructin_buffer = [0] * 2

        self.instruction_0 = 0
        self.instruction_1 = 0 

        self.instruction_memory_size = instruction_memory_size
        self.instruction_memory = [0] * instruction_memory_size
        self.instruction_address = 0

    
    def signal_latch_register(self, register):
        self.register[register] = self.data_memory[self.data_address]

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

    def process_next_tick(self):
        instr = self.program[self.program_counter]
        opcode = instr["opcode"]

        if opcode is Opcode.HALT:
            raise StopIteration()

def simulation(code, input_tokens, data_memory_size, limit):
    pass

def main(code_file, input_file):
    pass