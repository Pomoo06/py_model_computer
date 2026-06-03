class InstructionMemory:
    def __init__(self, size=65536):
        self.mem = [0xE000] * size
    def read(self, addr):
        a = addr & 0xFFFF
        return self.mem[a] & 0xFFFF
    def write(self, addr, value):
        a = addr & 0xFFFF
        self.mem[a] = value & 0xFFFF
    def load(self, data_dict):
        for addr, val in data_dict.items():
            self.write(addr, val)
    def clear(self):
        self.mem = [0xE000] * len(self.mem)

class DataMemory:
    def __init__(self, size=65536):
        self.mem = [0] * size
    def read_byte(self, addr):
        a = addr & 0xFFFF
        return self.mem[a] & 0xFF
    def write_byte(self, addr, value):
        a = addr & 0xFFFF
        self.mem[a] = value & 0xFF
    def read_word(self, addr):
        lo = self.read_byte(addr)
        hi = self.read_byte((addr + 1) & 0xFFFF)
        return ((hi << 8) | lo) & 0xFFFF
    def write_word(self, addr, value):
        self.write_byte(addr, value & 0xFF)
        self.write_byte((addr + 1) & 0xFFFF, (value >> 8) & 0xFF)
    def load(self, data_dict):
        for addr, val in data_dict.items():
            self.write_byte(addr, val)
    def clear(self):
        self.mem = [0] * len(self.mem)
