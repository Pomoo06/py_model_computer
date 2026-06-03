from memory import InstructionMemory, DataMemory

OP_NOP = 0x0
OP_LDI = 0x1
OP_MOV = 0x2
OP_STR = 0x3
OP_JC  = 0x4
OP_MUL = 0x5
OP_DEC = 0x6
OP_JMP = 0x7
OP_STM = 0x8
OP_ADDM = 0x9
OP_SUBM = 0xA
OP_LDM = 0xB
OP_INC = 0xC
OP_LDR = 0xD
OP_HLT = 0xE

OPCODE_NAMES = {
    0x0: 'NOP', 0x1: 'LDI', 0x2: 'MOV', 0x3: 'STR',
    0x4: 'JC',  0x5: 'MUL', 0x6: 'DEC', 0x7: 'JMP',
    0x8: 'STM', 0x9: 'ADDM', 0xA: 'SUBM', 0xB: 'LDM',
    0xC: 'INC', 0xD: 'LDR', 0xE: 'HLT',
}

COND_NAMES = {0: 'Z', 1: 'NZ', 2: 'C', 3: 'NC'}

class CPU:
    def __init__(self, imem, dmem):
        self.imem = imem
        self.dmem = dmem
        self.reset()

    def reset(self):
        self.R = [0] * 8
        self.PC = 0
        self.IR = 0
        self.MAR = 0
        self.MDR = 0
        self.TMP = 0
        self.Z = 0
        self.C = 0
        self.N = 0
        self.address_bus = 0
        self.data_bus = 0
        self.internal_bus = 0
        self.state = 'FETCH1'
        self.cycle = 0
        self.halted = False
        self.log = []
        self.opcode = 0
        self.rd = 0
        self.rs = 0
        self.ext = 0
        self.temp_addr = 0
        self.temp_data = 0

    def step_cycle(self):
        if self.halted:
            return False
        self.cycle += 1
        exec_state = self.state
        handler = {
            'FETCH1': self._fetch1,
            'FETCH2': self._fetch2,
            'DECODE': self._decode,
            'NOP_EXEC': self._nop_exec,
            'LDI_FETCH': self._ldi_fetch,
            'LDI_WB': self._ldi_wb,
            'MOV_EXEC': self._mov_exec,
            'STR_WRITE': self._str_write,
            'STR_INC': self._str_inc,
            'JC_CHECK': self._jc_check,
            'JC_JUMP': self._jc_jump,
            'MUL_EXEC': self._mul_exec,
            'DEC_EXEC': self._dec_exec,
            'JMP_EXEC': self._jmp_exec,
            'STM_FETCH': self._stm_fetch,
            'STM_WRITEL': self._stm_writel,
            'STM_WRITEH': self._stm_writeh,
            'ADDM_READ_PTR': self._addm_read_ptr,
            'ADDM_READ_DATA': self._addm_read_data,
            'ADDM_EXEC': self._addm_exec,
            'SUBM_READ': self._subm_read,
            'SUBM_EXEC': self._subm_exec,
            'LDM_FETCH': self._ldm_fetch,
            'LDM_READL': self._ldm_readl,
            'LDM_READH': self._ldm_readh,
            'INC_EXEC': self._inc_exec,
            'LDR_READ': self._ldr_read,
            'LDR_WB': self._ldr_wb,
            'HLT': self._hlt,
        }.get(self.state)
        if handler:
            handler()
        self._log_cycle(exec_state)
        return not self.halted

    def run_instruction(self):
        while not self.halted:
            self.step_cycle()
            if self.state == 'FETCH1':
                break

    def _fetch1(self):
        self.address_bus = self.PC
        self.internal_bus = self.PC
        self.MAR = self.PC
        val = self.imem.read(self.PC)
        self.MDR = val
        self.data_bus = val
        self.state = 'FETCH2'

    def _fetch2(self):
        self.internal_bus = self.MDR
        self.IR = self.MDR
        self.data_bus = self.MDR
        self.PC = (self.PC + 1) & 0xFFFF
        self.state = 'DECODE'

    def _decode(self):
        self.opcode = (self.IR >> 12) & 0xF
        self.rd = (self.IR >> 8) & 0xF
        self.rs = (self.IR >> 4) & 0xF
        self.ext = self.IR & 0xF
        state_map = {
            0x0: 'NOP_EXEC', 0x1: 'LDI_FETCH', 0x2: 'MOV_EXEC',
            0x3: 'STR_WRITE', 0x4: 'JC_CHECK',  0x5: 'MUL_EXEC',
            0x6: 'DEC_EXEC',  0x7: 'JMP_EXEC',  0x8: 'STM_FETCH',
            0x9: 'ADDM_READ_PTR', 0xA: 'SUBM_READ', 0xB: 'LDM_FETCH',
            0xC: 'INC_EXEC', 0xD: 'LDR_READ',  0xE: 'HLT',
        }
        self.state = state_map.get(self.opcode, 'HLT')

    def _nop_exec(self):
        self.state = 'FETCH1'

    def _ldi_fetch(self):
        self.MAR = self.PC
        self.address_bus = self.PC
        self.internal_bus = self.PC
        val = self.imem.read(self.PC)
        self.MDR = val
        self.data_bus = val
        self.PC = (self.PC + 1) & 0xFFFF
        self.state = 'LDI_WB'

    def _ldi_wb(self):
        val = self.MDR & 0xFFFF
        self.R[self.rd] = val
        self.internal_bus = val
        self.state = 'FETCH1'

    def _mov_exec(self):
        val = self.R[self.rs]
        self.R[self.rd] = val
        self.internal_bus = val
        self.state = 'FETCH1'

    def _str_write(self):
        addr = self.R[self.rd] & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        val = self.R[self.rs] & 0xFF
        self.data_bus = val
        self.dmem.write_byte(addr, val)
        self.MDR = val
        self.internal_bus = val
        self.state = 'STR_INC'

    def _str_inc(self):
        self.R[self.rd] = (self.R[self.rd] + 1) & 0xFFFF
        self.internal_bus = self.R[self.rd]
        self.state = 'FETCH1'

    def _jc_check(self):
        cond = self.ext & 0x3
        take = False
        if cond == 0:
            take = (self.Z == 1)
        elif cond == 1:
            take = (self.Z == 0)
        elif cond == 2:
            take = (self.C == 1)
        elif cond == 3:
            take = (self.C == 0)
        self.state = 'JC_JUMP' if take else 'FETCH1'

    def _jc_jump(self):
        self.PC = self.R[self.rd] & 0xFFFF
        self.internal_bus = self.PC
        self.state = 'FETCH1'

    def _mul_exec(self):
        result = (self.R[self.rd] * self.R[self.rs]) & 0xFFFF
        self.R[self.rd] = result
        self.internal_bus = result
        self._update_flags_mul(result)
        self.state = 'FETCH1'

    def _dec_exec(self):
        a = self.R[self.rd]
        result = (a - 1) & 0xFFFF
        self.R[self.rd] = result
        self.internal_bus = result
        self._update_flags_sub(a, 1)
        self.state = 'FETCH1'

    def _jmp_exec(self):
        self.PC = self.R[self.rd] & 0xFFFF
        self.internal_bus = self.PC
        self.state = 'FETCH1'

    def _stm_fetch(self):
        self.MAR = self.PC
        self.address_bus = self.PC
        self.internal_bus = self.PC
        val = self.imem.read(self.PC)
        self.MDR = val
        self.data_bus = val
        self.PC = (self.PC + 1) & 0xFFFF
        self.temp_addr = val & 0xFFFF
        self.state = 'STM_WRITEL'

    def _stm_writel(self):
        addr = self.temp_addr & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        lo = self.R[self.rs] & 0xFF
        self.data_bus = lo
        self.dmem.write_byte(addr, lo)
        self.MDR = lo
        self.internal_bus = lo
        self.state = 'STM_WRITEH'

    def _stm_writeh(self):
        addr = (self.temp_addr + 1) & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        hi = (self.R[self.rs] >> 8) & 0xFF
        self.data_bus = hi
        self.dmem.write_byte(addr, hi)
        self.MDR = hi
        self.internal_bus = hi
        self.state = 'FETCH1'

    def _addm_read_ptr(self):
        addr = self.R[self.rs] & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        val = self.dmem.read_byte(addr)
        self.data_bus = val
        self.MDR = val
        self.internal_bus = val
        self.temp_addr = val & 0xFF
        self.state = 'ADDM_READ_DATA'

    def _addm_read_data(self):
        addr = self.temp_addr & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        val = self.dmem.read_byte(addr)
        self.data_bus = val
        self.MDR = val
        self.internal_bus = val
        self.temp_data = val & 0xFF
        self.state = 'ADDM_EXEC'

    def _addm_exec(self):
        a = self.R[self.rd]
        b = self.temp_data
        result = (a + b) & 0xFFFF
        self.R[self.rd] = result
        self.internal_bus = result
        self._update_flags_add(a, b)
        self.R[self.rs] = (self.R[self.rs] + 1) & 0xFFFF
        self.state = 'FETCH1'

    def _subm_read(self):
        addr = self.R[self.rs] & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        val = self.dmem.read_byte(addr)
        self.data_bus = val
        self.MDR = val
        self.internal_bus = val
        self.temp_data = val & 0xFF
        self.state = 'SUBM_EXEC'

    def _subm_exec(self):
        a = self.R[self.rd]
        b = self.temp_data
        result = (a - b) & 0xFFFF
        self.R[self.rd] = result
        self.internal_bus = result
        self._update_flags_sub(a, b)
        self.state = 'FETCH1'

    def _ldm_fetch(self):
        self.MAR = self.PC
        self.address_bus = self.PC
        self.internal_bus = self.PC
        val = self.imem.read(self.PC)
        self.MDR = val
        self.data_bus = val
        self.PC = (self.PC + 1) & 0xFFFF
        self.temp_addr = val & 0xFFFF
        self.state = 'LDM_READL'

    def _ldm_readl(self):
        addr = self.temp_addr & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        lo = self.dmem.read_byte(addr)
        self.data_bus = lo
        self.MDR = lo
        self.internal_bus = lo
        self.temp_data = lo
        self.state = 'LDM_READH'

    def _ldm_readh(self):
        addr = (self.temp_addr + 1) & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        hi = self.dmem.read_byte(addr)
        self.data_bus = hi
        self.MDR = hi
        self.internal_bus = hi
        val = ((hi & 0xFF) << 8) | (self.temp_data & 0xFF)
        self.R[self.rd] = val
        self.state = 'FETCH1'

    def _inc_exec(self):
        a = self.R[self.rd]
        result = (a + 1) & 0xFFFF
        self.R[self.rd] = result
        self.internal_bus = result
        self._update_flags_add(a, 1)
        self.state = 'FETCH1'

    def _ldr_read(self):
        addr = self.R[self.rs] & 0xFFFF
        self.MAR = addr
        self.address_bus = addr
        val = self.dmem.read_byte(addr)
        self.data_bus = val
        self.MDR = val
        self.internal_bus = val
        self.temp_data = val & 0xFF
        self.state = 'LDR_WB'

    def _ldr_wb(self):
        val = self.temp_data & 0xFF
        self.R[self.rd] = val
        self.state = 'FETCH1'

    def _hlt(self):
        self.halted = True
        self.state = 'HLT'

    def _update_flags_arith(self, result):
        r = result & 0xFFFF
        self.Z = 1 if r == 0 else 0
        self.N = 1 if (r & 0x8000) else 0

    def _update_flags_add(self, a, b):
        result = (a + b) & 0xFFFF
        self.Z = 1 if result == 0 else 0
        self.C = 1 if (a + b) > 0xFFFF else 0
        self.N = 1 if (result & 0x8000) else 0

    def _update_flags_sub(self, a, b):
        result = (a - b) & 0xFFFF
        self.Z = 1 if result == 0 else 0
        self.C = 1 if b > a else 0
        self.N = 1 if (result & 0x8000) else 0

    def _update_flags_mul(self, result):
        self.Z = 1 if result == 0 else 0
        self.C = 0
        self.N = 1 if (result & 0x8000) else 0

    def _log_cycle(self, exec_state=None):
        if exec_state is None:
            exec_state = self.state
        entry = (
            f"C{self.cycle:04d} [{exec_state:14s}] "
            f"PC={self.PC:04X} IR={self.IR:04X} "
            f"MAR={self.MAR:04X} MDR={self.MDR:02X} "
            f"AB={self.address_bus:04X} DB={self.data_bus:02X} "
            f"IDB={self.internal_bus:04X} "
            f"R0={self.R[0]:04X} R1={self.R[1]:04X} "
            f"R2={self.R[2]:04X} R3={self.R[3]:04X} "
            f"R4={self.R[4]:04X} R5={self.R[5]:04X} "
            f"R6={self.R[6]:04X} R7={self.R[7]:04X} "
            f"Z={self.Z} C={self.C} N={self.N}"
        )
        self.log.append(entry)

    def get_disasm(self, ir):
        op = (ir >> 12) & 0xF
        rd = (ir >> 8) & 0xF
        rs = (ir >> 4) & 0xF
        ext = ir & 0xF
        name = OPCODE_NAMES.get(op, '???')
        if op == OP_NOP:
            return 'NOP'
        if op == OP_HLT:
            return 'HLT'
        if op in (OP_MOV,):
            return f'MOV  R{rd},R{rs}'
        if op == OP_STR:
            return f'STR  (R{rd})+,R{rs}'
        if op == OP_JC:
            cname = COND_NAMES.get(ext & 0x3, '??')
            return f'JC   R{rd},{cname}'
        if op in (OP_MUL,):
            return f'MUL  R{rd},R{rs}'
        if op in (OP_DEC, OP_INC):
            return f'{name}  R{rd}'
        if op in (OP_JMP,):
            return f'JMP  R{rd}'
        if op == OP_ADDM:
            return f'ADDM R{rd},@(R{rs})+'
        if op == OP_SUBM:
            return f'SUBM (R{rs}),R{rd}'
        if op == OP_LDR:
            return f'LDR  R{rd},(R{rs})'
        if op == OP_LDI:
            return f'LDI  R{rd},?'
        if op == OP_STM:
            return f'STM  ?,R{rs}'
        if op == OP_LDM:
            return f'LDM  R{rd},?'
        return f'{name}  R{rd},R{rs}'

    def get_active_paths(self):
        edges = []
        buses = {}
        desc = ''

        rst = self.state
        p = self

        if rst == 'FETCH1':
            edges = ['PC_AB', 'AB_IMEM', 'IMEM_DB', 'DB_MDR', 'MDR_IDB']
            buses = {'AB': p.address_bus, 'DB': p.data_bus, 'IDB': p.MDR}
            desc = 'PC→MAR→AB→IMEM→MDR→IDB'

        elif rst == 'FETCH2':
            edges = ['MDR_IR', 'MDR_IDB']
            buses = {'IDB': p.MDR}
            desc = 'MDR→IR, PC++'

        elif rst == 'DECODE':
            desc = f'译码: {p.get_disasm(p.IR)}'

        elif rst == 'NOP_EXEC':
            desc = 'NOP'

        elif rst == 'LDI_FETCH':
            edges = ['PC_AB', 'AB_IMEM', 'IMEM_DB', 'DB_MDR', 'MDR_IDB']
            buses = {'AB': p.address_bus, 'DB': p.data_bus, 'IDB': p.MDR}
            desc = '取立即数: PC→AB→IMEM→MDR'

        elif rst == 'LDI_WB':
            edges = ['MDR_IDB', 'IDB_REGFILE']
            buses = {'IDB': p.MDR}
            desc = f'写回: R{p.rd}←{p.MDR:04X}'

        elif rst == 'MOV_EXEC':
            edges = ['REG_ALU', 'ALU_REG']
            buses = {'IDB': p.R[p.rs]}
            desc = f'MOV R{p.rd}←R{p.rs}({p.R[p.rs]:04X})'

        elif rst == 'STR_WRITE':
            edges = ['AB_DMEM', 'REG_DB']
            buses = {'AB': p.R[p.rd], 'DB': p.R[p.rs] & 0xFF}
            desc = f'存: [{p.R[p.rd]:04X}]←{p.R[p.rs] & 0xFF:02X}'

        elif rst == 'STR_INC':
            edges = ['IDB_REGFILE']
            buses = {'IDB': p.R[p.rd]}
            desc = f'R{p.rd}++ → {p.R[p.rd]:04X}'

        elif rst == 'JC_CHECK':
            cname = ['Z', 'NZ', 'C', 'NC'][p.ext & 3]
            take = False
            if p.ext == 0:
                take = (p.Z == 1)
            elif p.ext == 1:
                take = (p.Z == 0)
            elif p.ext == 2:
                take = (p.C == 1)
            else:
                take = (p.C == 0)
            desc = f'JC R{p.rd},{cname} → {["不跳","跳转"][take]}'

        elif rst == 'JC_JUMP':
            edges = ['REG_PC']
            buses = {'IDB': p.R[p.rd]}
            desc = f'跳转: PC←{p.R[p.rd]:04X}'

        elif rst == 'MUL_EXEC':
            edges = ['REG_ALU', 'ALU_REG']
            buses = {'IDB': p.R[p.rd]}
            desc = f'MUL R{p.rd}×R{p.rs}={p.R[p.rd]:04X}'

        elif rst == 'DEC_EXEC':
            edges = ['REG_ALU', 'ALU_REG']
            buses = {'IDB': p.R[p.rd]}
            desc = f'DEC R{p.rd}→{p.R[p.rd]:04X}'

        elif rst == 'JMP_EXEC':
            edges = ['REG_PC']
            buses = {'IDB': p.R[p.rd]}
            desc = f'JMP: PC←{p.R[p.rd]:04X}'

        elif rst == 'STM_FETCH':
            edges = ['PC_AB', 'AB_IMEM', 'IMEM_DB', 'DB_MDR', 'MDR_IDB']
            buses = {'AB': p.address_bus, 'DB': p.data_bus, 'IDB': p.MDR}
            desc = '取直接地址'

        elif rst == 'STM_WRITEL':
            edges = ['AB_DMEM', 'REG_DB']
            buses = {'AB': p.temp_addr, 'DB': p.R[p.rs] & 0xFF}
            desc = f'STM低字节: [{p.temp_addr:04X}]←{p.R[p.rs] & 0xFF:02X}'

        elif rst == 'STM_WRITEH':
            edges = ['AB_DMEM', 'REG_DB']
            buses = {'AB': (p.temp_addr + 1) & 0xFFFF, 'DB': (p.R[p.rs] >> 8) & 0xFF}
            desc = f'STM高字节: [{(p.temp_addr+1)&0xFFFF:04X}]←{(p.R[p.rs]>>8)&0xFF:02X}'

        elif rst == 'ADDM_READ_PTR':
            edges = ['AB_DMEM', 'DMEM_DB', 'DB_MDR']
            buses = {'AB': p.R[p.rs], 'DB': p.MDR & 0xFF}
            desc = f'读指针: [{p.R[p.rs]:04X}]={p.MDR:02X}'

        elif rst == 'ADDM_READ_DATA':
            edges = ['AB_DMEM', 'DMEM_DB', 'DB_MDR']
            buses = {'AB': p.temp_addr, 'DB': p.MDR & 0xFF}
            desc = f'双间址读: [{p.temp_addr:04X}]={p.MDR:02X}'

        elif rst == 'ADDM_EXEC':
            edges = ['REG_ALU', 'ALU_REG', 'REG_INC']
            buses = {'IDB': p.R[p.rd]}
            desc = f'ADD: R{p.rd}+={p.temp_data:02X}, R{p.rs}++'

        elif rst == 'SUBM_READ':
            edges = ['AB_DMEM', 'DMEM_DB', 'DB_MDR']
            buses = {'AB': p.R[p.rs], 'DB': p.MDR & 0xFF}
            desc = f'间接读: [{p.R[p.rs]:04X}]={p.MDR:02X}'

        elif rst == 'SUBM_EXEC':
            edges = ['REG_ALU', 'ALU_REG']
            buses = {'IDB': p.R[p.rd]}
            desc = f'SUB: R{p.rd}-={p.temp_data:02X}→{p.R[p.rd]:04X}'

        elif rst == 'LDM_FETCH':
            edges = ['PC_AB', 'AB_IMEM', 'IMEM_DB', 'DB_MDR', 'MDR_IDB']
            buses = {'AB': p.address_bus, 'DB': p.data_bus, 'IDB': p.MDR}
            desc = '取直接地址'

        elif rst == 'LDM_READL':
            edges = ['AB_DMEM', 'DMEM_DB', 'DB_MDR']
            buses = {'AB': p.temp_addr, 'DB': p.MDR & 0xFF}
            desc = f'LDM低字节: [{p.temp_addr:04X}]={p.MDR:02X}'

        elif rst == 'LDM_READH':
            edges = ['AB_DMEM', 'DMEM_DB', 'DB_MDR', 'IDB_REGFILE']
            buses = {'AB': (p.temp_addr + 1) & 0xFFFF, 'DB': p.MDR & 0xFF}
            desc = f'LDM高: R{p.rd}←{p.R[p.rd]:04X}'

        elif rst == 'INC_EXEC':
            edges = ['REG_ALU', 'ALU_REG']
            buses = {'IDB': p.R[p.rd]}
            desc = f'INC R{p.rd}→{p.R[p.rd]:04X}'

        elif rst == 'LDR_READ':
            edges = ['AB_DMEM', 'DMEM_DB', 'DB_MDR']
            buses = {'AB': p.R[p.rs], 'DB': p.MDR & 0xFF}
            desc = f'间接读: [{p.R[p.rs]:04X}]={p.MDR:02X}'

        elif rst == 'LDR_WB':
            edges = ['MDR_IDB', 'IDB_REGFILE']
            buses = {'IDB': p.MDR}
            desc = f'LDR写回: R{p.rd}←{p.R[p.rd]:04X}'

        elif rst == 'HLT':
            desc = 'HLT — 停机'

        return {'edges': edges, 'buses': buses, 'desc': desc, 'state': rst}
