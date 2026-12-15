from enum import IntEnum

IN_ADDRESS = 0x80
OUT_ADDRESS = 0x84

class Opcode(IntEnum):
    NOP  = 0x00
    LW   = 0x01
    SW   = 0x02
    LB   = 0x03
    SB   = 0x04
    ADD  = 0x05
    SUB  = 0x06
    MUL  = 0x07
    DIV  = 0x08
    REM  = 0x09
    AND  = 0x0A
    OR   = 0x0B
    XOR  = 0x0C
    NOT  = 0x0D
    NEG  = 0x0E
    ADDI = 0x0F
    ANDI = 0x10
    ORI  = 0x11
    BEQ  = 0x12
    BNE  = 0x13
    BLT  = 0x14
    BGE  = 0x15
    JAL  = 0x16
    JALR = 0x17
    EI   = 0x18
    DI   = 0x19
    IRET = 0x1A
    LUI  = 0x1B
    HALT = 0x3F

REGISTER_COMMANDS = {
    Opcode.ADD,
    Opcode.SUB,
    Opcode.MUL,
    Opcode.DIV,
    Opcode.REM,
    Opcode.AND,
    Opcode.OR,
    Opcode.XOR,
    Opcode.NOT,
    Opcode.NEG
}

IMMEDIATE_COMMANDS = {
    Opcode.ADDI,
    Opcode.ANDI,
    Opcode.ORI,
    Opcode.JALR,
    Opcode.LW,
    Opcode.LB
}

STORE_BRANCH_COMMANDS = {
    Opcode.SW, 
    Opcode.SB,
    Opcode.BEQ,
    Opcode.BNE,
    Opcode.BLT,
    Opcode.BGE
}

UPPER_AND_JUMP_COMMANDS = {
    Opcode.LUI,
    Opcode.JAL
}

SYSTEM_COMMANDS = {
    Opcode.NOP,
    Opcode.EI,
    Opcode.DI,
    Opcode.IRET,
    Opcode.HALT
}

REGISTER = {
    'zero': 0,
    'ra': 1,
    'sp': 2,
    **{f'r{i}': i for i in range(1, 32)}
}

str_to_opcode = {
    'NOP': Opcode.NOP,
    'LW': Opcode.LW,
    'SW': Opcode.SW,
    'LB': Opcode.LB,
    'SB': Opcode.SB,

    'ADD': Opcode.ADD,
    'SUB': Opcode.SUB,
    'MUL': Opcode.MUL,
    'DIV': Opcode.DIV,
    'REM': Opcode.REM,

    'AND': Opcode.AND,
    'OR': Opcode.OR,
    'XOR': Opcode.XOR,
    'NOT': Opcode.NOT,
    'NEG': Opcode.NEG,

    'ADDI': Opcode.ADDI,
    'ANDI': Opcode.ANDI,
    'ORI': Opcode.ORI,

    'BEQ': Opcode.BEQ,
    'BNE': Opcode.BNE,
    'BLT': Opcode.BLT,
    'BGE': Opcode.BGE,

    'JAL': Opcode.JAL,
    'JALR': Opcode.JALR,

    'EI': Opcode.EI,
    'DI': Opcode.DI,
    'IRET': Opcode.IRET,

    'LUI': Opcode.LUI,
    'HALT': Opcode.HALT,
}

def to_bytes(code, data): 

    binary_bites = bytearray()
    sum = 0 
    for i in data: 
        sum += len(data[i])
    binary_bites.extend(len(code).to_bytes(4, 'little'))
    binary_bites.extend(sum.to_bytes(4, 'little'))
    for instr in code: 
        opcode_bin = str_to_opcode[instr[1]]
        if opcode_bin in IMMEDIATE_COMMANDS:
            imm = instr[4]
            rd = REGISTER[instr[2]]
            rs1 = REGISTER[instr[3]] 
            binary_instr = (
                (opcode_bin & 0x3F)
                | ((rd & 0x1F) << 6)
                | ((rs1 & 0x1F) << 11)
                | ((imm & 0xFFFF) << 16)
            )
        elif opcode_bin in REGISTER_COMMANDS: 
            rd = REGISTER[instr[2]]
            rs1 = REGISTER[instr[3]]
            rs2 = REGISTER[instr[4]]

            binary_instr = (
                (opcode_bin & 0x3F)
                | ((rd & 0x1F) << 6)
                | ((rs1 & 0x1F) << 11)
                | ((rs2 & 0x1F) << 16)
            )

        elif opcode_bin in STORE_BRANCH_COMMANDS:
            imm = instr[4]
            rs1 = REGISTER[instr[2]]
            rs2 = REGISTER[instr[3]]

            binary_instr = (
                (opcode_bin & 0x3F)
                | ((imm & 0x1F) << 6)
                | ((rs1 & 0x1F) << 11)
                | ((rs2 & 0x1F) << 16)
                | (((imm >> 5) & 0x7FF) << 21)
            )

        elif opcode_bin in UPPER_AND_JUMP_COMMANDS:
            imm = instr[3]
            rd = REGISTER[instr[2]]

            binary_instr = (
                (opcode_bin & 0x3F)
                | ((rd & 0x1F) << 6)
                | ((imm & 0x1FFFFF) << 11)
            )

        else:
            binary_instr = opcode_bin & 0x3F


        binary_bites.extend((
            binary_instr & 0xFF,
            (binary_instr >> 8) & 0xFF,
            (binary_instr >> 16) & 0xFF,
            (binary_instr >> 24) & 0xFF
        ))
    for i in data:
        if isinstance(data[i], str): 
            cstr =  [ord(ch) for ch in data[i]]
            binary_bites.extend(cstr)
    
    return bytes(binary_bites)

def to_hex(code, data): 
    binary_code = to_bytes(code, data)
    result = []
    result.append(f"{"<ADDRESS>":<10} | {"<HEX WORD>":^14} | {"<MNEMONIC>"}")
    count = int.from_bytes(binary_code[0:4], byteorder="little") * 4
    binary_code = binary_code[8:]
    for i in range(0, count, 4): 
        if i + 3 >= len(binary_code):
            break
        word = (
                    (binary_code[i + 3] << 24)
                    | (binary_code[i + 2] << 16)
                    | (binary_code[i + 1] << 8)
                    | binary_code[i]
                ) 
        hex_word = f"{word:08X}"
        address = code[i // 4][0]

        instruction = code[i // 4][1:]

        mnemonic = instruction[0]
        operands = instruction[1:]

        regular_operands = operands[:-1] if operands and str(operands[-1]).startswith("@") else operands
        label = f"<-- {operands[-1]}" if len(regular_operands) != len(operands) else ""

        instruction = f"{mnemonic:<8} {' '.join(map(str, regular_operands)):<24} {label}"

        line = f"{address:<10} | {hex_word:^14} | {instruction}"
        result.append(line)

    result.append("\n")
    result.append(f"{"<ADDRESS>":<10} | {"<DATA>":<10}")
    for i in data:
        if isinstance(data[i], str): 
            cstr =  [hex(ord(ch)) for ch in data[i]]
            address = i
            for j in cstr:
                line = f"{address:<10} : {j:<16}"
                result.append(line)
                address += 1

    return "\n".join(result)

def from_bytes(binary_code):
    result = {}

    opcode_to_str = {value: key for key, value in str_to_opcode.items()}

    def sign_extend(value, bits):
        sign_bit = 1 << (bits - 1)
        return (value ^ sign_bit) - sign_bit
    print(binary_code)
    for address in range(0, len(binary_code), 4):
        binary_instr = int.from_bytes(
            binary_code[address:address + 4],
            byteorder="little"
        )

        opcode_bin = binary_instr & 0x3F
        opcode = opcode_to_str[opcode_bin]

        rd = (binary_instr >> 6) & 0x1F
        rs1 = (binary_instr >> 11) & 0x1F
        rs2 = (binary_instr >> 16) & 0x1F

        instruction = {"opcode": opcode}

        if opcode_bin in IMMEDIATE_COMMANDS:
            imm = (binary_instr >> 16) & 0xFFFF

            instruction.update({
                "rd": rd,
                "rs1": rs1,
                "imm": sign_extend(imm, 16)
            })

        elif opcode_bin in REGISTER_COMMANDS:
            instruction.update({
                "rd": rd,
                "rs1": rs1,
                "rs2": rs2
            })

        elif opcode_bin in STORE_BRANCH_COMMANDS:
            imm = (
                ((binary_instr >> 21) & 0x7FF) << 5
                | ((binary_instr >> 6) & 0x1F)
            )

            instruction.update({
                "rs1": rs1,
                "rs2": rs2,
                "imm": sign_extend(imm, 16)
            })

        elif opcode_bin in UPPER_AND_JUMP_COMMANDS:
            imm = (binary_instr >> 11) & 0x1FFFFF

            if opcode == "JAL":
                imm = sign_extend(imm, 21)

            instruction.update({
                "rd": rd,
                "imm": imm
            })
        instruction.update({"bin": f"{binary_instr:08X}"})
        result[address] = instruction

    return result