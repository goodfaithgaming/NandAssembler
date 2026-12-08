import argparse
import struct

from lark import Lark, Transformer


class NandTransformer(Transformer):
    def hex(self, n):
        (n,) = n
        return int(n, base=16)
    
    def decimal(self, n):
        (n,) = n
        return int(n, base=10)
    
    def binary(self, n):
        (n,) = n
        return int(n, base=2)

    def octal(self, n):
        (n,) = n
        return int(n, base=8)
    
    def registers(self, items):
        reg_set = set(items)
        if len(reg_set) == len(items):
            return reg_set
        else:
            raise ValueError("Duplicate target registers")
    
    def REGISTER(self, n):
        (n,) = n
        return n
    
    def X(self, n):
        (n,) = n
        return n
    
    def Y(self, n):
        (n,) = n
        return n
    
    def add(self, n):
        if len(n) == 2:
            return Operation(n[0],n[1], "add")
        else:
            return Operation("0", n[0], "add")
    
    def sub(self, n):
        if len(n) == 2:
            return Operation(n[0],n[1], "sub")
        else:
            return Operation("0", n[0], "sub")
    
    def line(self, children):
        if len(children) == 1:
            return Instruction(None, None, children[0].children[0])
        elif len(children) == 2:
            return Instruction(None, *children)
        else:
            return Instruction(*children)
    
    def jump_condition(self, n):
        (n,) = n
        return n

    JLT = lambda self, _: 0b100
    JEQ = lambda self, _: 0b010
    JGT = lambda self, _: 0b001
    JLE = lambda self, _: 0b110
    JNE = lambda self, _: 0b101
    JGE = lambda self, _: 0b011
    JMP = lambda self, _: 0b111

class Instruction:
    def __init__(self, registers, operation, jump_condition):
        self.registers = registers
        self.operation = operation
        if jump_condition is not None:
            self.jump_condition = jump_condition
        else:
            self.jump_condition = 0
    
    def to_int(self):
        if isinstance(self.operation, int):
            if (self.registers == {"A"}) and  (0x8000 > self.operation >= 0):
                return self.operation
            elif self.operation == 0:
                return 0x80c0 + reg_bits(self.registers) + self.jump_condition
            elif self.operation == 1:
                return 0x85c0 + reg_bits(self.registers) + self.jump_condition
            else:
                raise NotImplementedError("Numeric operation " + str(self.registers) + " = " + str(self.operation) + " is either invalid, or not implemented.")
        else:
            if not (self.operation is None):
                return 0x8000 + reg_bits(self.registers) + self.operation.to_int() + self.jump_condition
            else:
                return 0x8000 + reg_bits(self.registers) + self.jump_condition
            


class Operation:
    def __init__(self, x, y, op):
        self.x = x
        self.y = y
        self.op = op
    
    def to_int(self):
        star = ("*A" in [self.x, self.y])

        sw = self.x not in ["D", "0"] or self.y not in ["A", "*A", "1"]
        zx = (self.x in ("0", None))
        u = self.op in ["add", "sub"]

        if u:
            op0 = self.y == "1"
            op1 = self.op == "sub"
        else:
            op0 = self.op in ["not", "or"]
            op1 = self.op in ["not", "xor"]
        
        r = 0
        r += sw << 6
        r += zx << 7
        r += op0 << 8
        r += op1 << 9
        r += u << 10
        r += star << 12

        return r

def reg_bits(registers: set):
    if registers is None:
        return 0
    a = "A" in registers
    d = "D" in registers
    star_a = "*A" in registers

    r = 0
    r += a << 5
    r += d << 4
    r += star_a << 3
    return r



parser = argparse.ArgumentParser(
    prog="NandAssembler",
    description="Assembles nandgame assembly into bytecode for the associated computer"
)

parser.add_argument("-i", "--input")
parser.add_argument("-o", "--output")
parser.add_argument("-s", "--strict", action="store_true")

endianness = parser.add_mutually_exclusive_group()
endianness.add_argument("-e", "--little-endian", action="store_false")
endianness.add_argument("-E", "--big-endian", action="store_true")

args = parser.parse_args()

with open("language.lark", "r", encoding="utf-8") as file:
    syntax = file.read()

nandgame_parser = Lark(syntax, start="start")

with open(args.input, "r", encoding="utf-8") as file:
    tree = nandgame_parser.parse(file.read())

transformed_tree = NandTransformer().transform(tree)

instruction_list = transformed_tree.children

bytecode = bytearray()

for line in instruction_list:
    if args.little_endian:
        bytecode.extend(struct.pack("<H", line.to_int()))

with open(args.output, "wb") as file:
    file.write(bytecode)