import argparse
import struct

import lark


class NandTransformer(lark.Transformer):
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
    
    def CNAME(self, n):
        return str(n)
    
    def REGISTER(self, n):
        (n,) = n
        return n
    
    def X(self, n):
        (n,) = n
        return n
    
    def Y(self, n):
        (n,) = n
        return n
    
    def op_add(self, n):
        if len(n) == 2:
            return Operation(n[0],n[1], "add")
        else:
            return Operation("0", n[0], "add")
    
    def op_sub(self, n):
        if len(n) == 2:
            return Operation(n[0],n[1], "sub")
        else:
            return Operation("0", n[0], "sub")
    
    def op_and(self, n):
        if n[1] == None:
            return Operation(n[0],"A", "and")
        else:
            return Operation(n[0], n[1], "and")
    
    def op_or(self, n):
        return Operation(n[0], n[1], "or")
    
    def op_xor(self, n):
        return Operation(n[0], n[1], "xor")
    
    def op_not(self, n):
        return Operation(n[0], None, "not")

    def jump_condition(self, n):
        (n,) = n
        return n
    
    def constant(self, children):
        return children[0]

    JLT = lambda self, _: 0b100
    JEQ = lambda self, _: 0b010
    JGT = lambda self, _: 0b001
    JLE = lambda self, _: 0b110
    JNE = lambda self, _: 0b101
    JGE = lambda self, _: 0b011
    JMP = lambda self, _: 0b111

    def data_instruction(self, children):
        return DataInstruction(children[0])
    
    def alu_instruction(self, children):
        return ALUInstruction(*children)
    
    def raw_instruction(self,children):
        return RawInstruction(children[0])
    
    def plain_jump(self,children):
        return ALUInstruction(None, Operation("0", "D", "add"), children[0])
    
    def labeled_line(self,children):
        for label in children[0:-1]:
            children[-1].add_label(label)
        return children[-1]
    
    def label(self,children):
        definitions[children[0]] = None
        return children[0]

    def define(self, children):
        if children[0] not in definitions:
            definitions[children[0]] = children[1]
        else:
            raise RuntimeError("`define` cannot be called twice, please remove constant " + children[0])
        return lark.visitors.Discard

class ALUInstruction:
    def __init__(self, registers, operation, jump_condition):
        self.registers = registers or {}
        self.operation = operation
        self.labels = []
        self.jump_condition = jump_condition or 0

    def to_int(self):
        return 0x8000 + reg_bits(self.registers) + self.operation.to_int() + self.jump_condition

    def add_label(self, label):
        self.labels.append(label)
    
    def get_labels(self):
        return self.labels
    
    def resolve_const(self, constants):
        pass
            
class DataInstruction:
    def __init__(self, value):
        self.value = value
        self.labels = []

    def to_int(self):
        return self.value

    def add_label(self, label):
        self.labels.append(label)
    
    def get_labels(self):
        return self.labels
    
    def resolve_const(self, constants):
        if isinstance(self.value, str) and (self.value in constants) and (constants[self.value] is not None):
            self.value = constants[self.value]

class RawInstruction:
    def __init__(self, value):
        self.value = value
        self.labels = []

    def to_int(self):
        return self.value

    def add_label(self, label):
        self.labels.append(label)
    
    def get_labels(self):
        return self.labels
    
    def resolve_const(self, constants):
        pass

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

nandgame_parser = lark.Lark(syntax, start="start")

with open(args.input, "r", encoding="utf-8") as file:
    tree = nandgame_parser.parse(file.read())

definitions = {}

transformed_tree = NandTransformer().transform(tree)

labels = {}

instruction_list = transformed_tree.children

for i in range(len(instruction_list) - 1, -1, -1):
    instruction_list[i].resolve_const(definitions)

for i in range(len(instruction_list) - 1, -1, -1):
    for label in instruction_list[i].get_labels():
        labels[label] = i

for i in range(len(instruction_list) - 1, -1, -1):
    instruction_list[i].resolve_const(labels)
    for label in instruction_list[i].get_labels():
        labels[label] = i


bytecode = bytearray()

for line in instruction_list:
    if args.little_endian:
        bytecode.extend(struct.pack("<H", line.to_int()))

with open(args.output, "wb") as file:
    file.write(bytecode)
