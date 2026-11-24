from enum import IntEnum
from dataclasses import dataclass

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

@dataclass
class Instruction: 
    opcode: Opcode
    rd: int | None = None
    rs1: int | None = None
    rs2: int | None = None
    immediate: int | None = None
    address: int | None = None
