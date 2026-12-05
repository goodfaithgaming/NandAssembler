import argparse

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
        self.jump_condition = jump_condition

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

