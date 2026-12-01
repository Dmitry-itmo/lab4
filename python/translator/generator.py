class Generator:
    def __init__(self): 
        self.instructions = []
        self.registers = ["r3", "r4", "r5", "r6", "r7", "r8"]
        self.free_registers = self.registers.copy()
        self.address = 0x04
        self.global_variables = {}
        self.local_variavles = {}
        self.functions = {}
        self.address_string = 0x100
        self.string = {}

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
            self.emit("ADDI", register, "zero", node)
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
            self.emit("LW", register, register, 0)
            return register

        if isinstance(node, str):
            cstr = node + '\0'
            self.string[cstr] = self.address_string
            self.address_string += len(cstr)
            register = self.allocate_register()
            self.emit("ADDI", register, "zero", self.string[cstr])
            self.free_register(register)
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

            if operation == 'while': 
                return self.generate_binary_while(node)

            if operation in list(self.functions.keys()):
                return self.emit("JAL", "ra", self.functions[operation][0] - self.address)

        raise ValueError(f"Unsupported expression: {node}")

    def generate_binary_loop(self, node):
        variable = node[2]
        start_value = node[4]
        limit = node[6]
        body = node[8:]

        address = self.allocate_global_variable(variable)

        register = self.generate(start_value)
        register_address = self.generate(address)

        self.emit("SW", register, register_address, 0)
        self.free_register(register)

        limit_register = self.generate(limit)
        self.emit("ADDI", limit_register, limit_register, 1)

        loop_start = self.address 
        
        current_register = self.allocate_register()
        self.emit("LW", current_register, register_address, 0)

        branch_address = self.address
        exit_index = len(self.instructions)
        self.emit("BGE", current_register, limit_register, None)
        self.free_register(current_register)

        for expression in body: 
            self.generate(expression)

        current_register = self.allocate_register()
        self.emit("LW", current_register, register_address, 0)
        self.emit("ADDI", current_register, current_register, 1)
        self.emit("SW", current_register, register_address, 0)

        self.free_register(current_register)
        
        jump_address = self.address
        self.emit("JAL", 'zero', loop_start - jump_address)

        exit_address = self.address
        self.instructions[exit_index][4] = exit_address - branch_address

        self.free_register(limit_register)
        self.free_register(register_address)

    def generate_binary_while(self, node):
        loop_address = self.address
        condition = self.generate(node[1])
        print(condition)

        branch_address = self.address
        exit_index = len(self.instructions)
        self.emit('BEQ', condition, 'zero', None)   
        
        self.generate(node[2:])
        self.emit('JAL', 'zero', loop_address - self.address)
        exit_address = self.address
        self.instructions[exit_index][4] = exit_address - branch_address

    def generate_binary_if(self, node):
        condition = self.generate(node[1])
        
        beq_index = len(self.instructions)
        self.emit('BEQ', condition, 'zero', None)        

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
        self.emit("JALR", "zero", "ra", 0)

    def generate_binary_setq(self, node):
        
        name = node[1]
        value = self.generate(node[2])

        address = self.allocate_global_variable(name)
        register = self.allocate_register()
        self.emit("ADDI", register, 'zero',address)
        self.emit("SW", register, value, 0)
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
            if opcode in ('BEQ', 'BNE', 'BLT', 'BGE'):
                register = self.allocate_register()
                self.emit('ADDI', register, 'zero', 1)
                self.emit(opcode, result, right, 8)
                self.emit('ADDI', register, 'zero', 0)
                self.free_register(right)
                result = register


            else:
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


