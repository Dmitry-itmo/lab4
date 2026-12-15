import isa
class Generator:

    def __init__(self): 
        self.instructions = []
        self.registers = ["r3", "r4", "r5", "r6", "r7", "r8", "r9", 
                          "r18", "r19", "r20", "r21", "r22", "r23", 
                          "r24", "r25", "r26", "r27", "r28", "r29",
                          "r30", "r31"]
        self.return_register = "r10"
        self.free_registers = self.registers.copy()
        self.used_registers = set()
        self.address = 0x4
        self.global_variables = {}
        self.local_variavles = {}
        self.functions = {}
        self.function_parameters = {}
        self.address_string = 0x100
        self.string = {}
        self.data_memory = {}

    def allocate_register(self): 
        if not self.free_registers:
            raise RuntimeError(
                f"Not enough registers. Used: {self.used_registers}"
            )

        register = self.free_registers.pop(0)
        self.used_registers.add(register)

        return register

    def free_register(self, register): 
        if register in self.used_registers:
            self.used_registers.remove(register)
            self.free_registers.append(register)

    def emit(self, opcode, *args): 
        self.instructions.append([self.address, opcode, *args])
        self.address += 4

    def check_function(self, ast):
        funct = []
        result = []

        for node in ast:
            if not isinstance(node, list) or not node:
                result.append(node)
                continue

            if node[0] == 'defun':
                funct.append(node)
                result.append(node[1])
                continue

            new_node, nested_functions = self.check_function(node)
            result.append(new_node)
            funct.extend(nested_functions)

        return result, funct

            

    def generate_ast(self, ast):
        ast, funct = self.check_function(ast)
        buffer_address = self.address
        self.address = 0
        self.emit('JAL', 'zero', 4)
        self.address = buffer_address
        
        for i in funct: 
            self.generate(i)
        address = self.address
        self.instructions[0][3] = address
        for i in ast:
            self.generate(i)    
        self.instructions[self.address// 4 - 1].append("@start")
        self.emit('HALT')
        
        for i in list(self.functions.items()):
            self.instructions[int(i[1][0]) // 4].append(f"@{i[0]}")   
        print(funct)
        print(ast)
        
        

    def generate(self, node): 
        if isinstance(node, int): 
            register = self.allocate_register()
            self.emit("ADDI", register, "zero", node)
            self.free_register(register)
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

        if isinstance(node, str) and node in self.function_parameters:
            return self.function_parameters[node]


        if isinstance(node, str):
            cstr = node + '\0'
            self.string[cstr] = self.address_string
            self.data_memory[self.address_string] = cstr 
            self.address_string += len(cstr)
            register = self.allocate_register()
            self.emit("ADDI", register, "zero", self.string[cstr])
            self.free_register(register)
            return register

        if isinstance(node, list): 
            operation = node[0]

            if isinstance(operation, list): 
                return self.generate(operation)
            
            if operation in OPERATION:
                return self.generate_binary(node, OPERATION.get(operation))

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

            if operation in ("load-byte", "write-char"):
                return self.generate_builtin(node)

            if operation in self.functions:
                return self.generate_binary_call_function(node)

        raise ValueError(f"Unsupported expression: {node}")

    def generate_builtin(self, node):
        operation = node[0]
        arguments = node[1:]
        if operation == "load-byte":
            string_register = self.generate(arguments[0])
            offset_register = self.generate(arguments[1])

            address_register = self.allocate_register()
            result_register = self.allocate_register()

            self.emit("ADD", address_register, string_register, offset_register)
            self.emit("LB", result_register, address_register, 0)

            if string_register in self.used_registers:
                self.free_register(string_register)

            if offset_register in self.used_registers:
                self.free_register(offset_register)

            self.free_register(address_register)

            return result_register

        if operation == "write-char":
            value = self.generate(arguments[0])

            address = self.allocate_register()
            self.emit("ADDI", address, "zero", self.OUT_ADDRESS)
            self.emit("SB", value, address, 0)

            self.free_register(address)
            self.free_register(value)

            return "zero"    

    def generate_binary_call_function(self, node):
        operation = node[0]
        function_address, parameters = self.functions[operation]
        arguments = node[1:]

        if len(arguments) != len(parameters):
            raise SyntaxError(f"Invalid number of arguments for {operation}")

        if len(arguments) > 8:
            raise SyntaxError("Maximum 8 arguments supported")

        argument_registers = []

        for argument in arguments:
            register = self.generate(argument)
            argument_registers.append(register)

        parameter_registers = [
            "r10", "r11", "r12", "r13",
            "r14", "r15", "r16", "r17"
        ]

        for source, target in zip(argument_registers, parameter_registers):
            if source != target:
                self.emit("ADD", target, source, "zero")

        for register, target in zip(argument_registers, parameter_registers):
            if register != target:
                self.free_register(register)

        self.emit("JAL", "ra", function_address - self.address, f"@{operation} CALL")

        return self.return_register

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

        branch_address = self.address
        exit_index = len(self.instructions)
        self.emit('BEQ', condition, 'zero', None)   
        
        for expression in node[2:]:
            self.generate(expression)
        self.emit('JAL', 'zero', loop_address - self.address)
        exit_address = self.address
        self.instructions[exit_index][4] = exit_address - branch_address

    def generate_binary_if(self, node):
        condition = self.generate(node[1])

        branch_address = self.address
        beq_index = len(self.instructions)
        self.emit('BEQ', condition, 'zero', None)        

        self.generate(node[2])

        jump_address = self.address
        jmp_index = len(self.instructions)
        self.emit('JAL', 'zero' ,None)
        
        else_address = self.address
        self.generate(node[3])
        end_address = self.address
        
        self.instructions[beq_index][4] = else_address - branch_address
        self.instructions[jmp_index][3] = end_address - jump_address



    def generate_binary_defun(self, node):
        name = node[1]
        parameters = node[2]

        if not isinstance(parameters, list):
            raise SyntaxError("Not found parameters")

        parameter_registers = [
            "r10", "r11", "r12", "r13",
            "r14", "r15", "r16", "r17"
        ]

        if len(parameters) > len(parameter_registers):
            raise SyntaxError("Maximum 8 parameters supported")

        if len(set(parameters)) != len(parameters):
            raise SyntaxError("Duplicate parameter")

        param_map = {
            parameter: parameter_registers[index]
            for index, parameter in enumerate(parameters)
        }

        self.functions[name] = (self.address, param_map)

        old_parameters = self.function_parameters
        self.function_parameters = param_map

        result = None

        for expression in node[3:]:
            result = self.generate(expression)

        if result is not None and result != "r10":
            self.emit("ADD", "r10", result, "zero")

        self.emit("JALR", "zero", "ra", 0)
        self.function_parameters = old_parameters
        

    def generate_binary_variable(self, node):
        name = node[1]

        if name in self.function_parameters:
            return self.function_parameters[name]

        address = self.allocate_global_variable(name)

        register = self.allocate_register()
        self.emit("ADDI", register, "zero", address)
        self.emit("LW", register, register, 0)

        return register

    def generate_binary_setq(self, node):
        
        name = node[1]
        value = self.generate(node[2])

        address = self.allocate_global_variable(name)
        register = self.allocate_register()
        self.emit("ADDI", register, 'zero',address)
        self.emit("SW", value, register, 0)
        self.free_register(register)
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

OPERATION = {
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


