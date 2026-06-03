import re

OP_NOP  = 0x0
OP_LDI  = 0x1
OP_MOV  = 0x2
OP_STR  = 0x3
OP_JC   = 0x4
OP_MUL  = 0x5
OP_DEC  = 0x6
OP_JMP  = 0x7
OP_STM  = 0x8
OP_ADDM = 0x9
OP_SUBM = 0xA
OP_LDM  = 0xB
OP_INC  = 0xC
OP_LDR  = 0xD
OP_HLT  = 0xE

COND_MAP = {'Z': 0, 'NZ': 1, 'C': 2, 'NC': 3}

MNEMONIC_GROUPS = {
    'nop':  'NOP',  'NOP':  'NOP',
    'hlt':  'HLT',  'HLT':  'HLT',
    'ldi':  'LDI',  'LDI':  'LDI',
    'mov':  'MOV',  'MOV':  'MOV',
    'jc':   'JC',   'JC':   'JC',
    'mul':  'MUL',  'MUL':  'MUL',
    'dec':  'DEC',  'DEC':  'DEC',
    'jmp':  'JMP',  'JMP':  'JMP',
    'st':   'STM',  'ST':   'STM',  'STM':  'STM',
    'add':  'ADDM', 'ADD':  'ADDM', 'ADDM': 'ADDM',
    'sub':  'SUBM', 'SUB':  'SUBM', 'SUBM': 'SUBM',
    'ld':   'LDM',  'LD':   'LDM',  'LDM':  'LDM',
    'inc':  'INC',  'INC':  'INC',
    'ldr':  'LDR',  'LDR':  'LDR',
}

def _parse_reg(s):
    s = s.strip().upper()
    m = re.match(r'^[Rr](\d)$', s)
    return int(m.group(1)) if m else None

def _parse_hex(s):
    s = s.strip()
    m = re.match(r'^0[Xx]([0-9A-Fa-f]+)$', s)
    if m:
        return int(m.group(1), 16) & 0xFFFF
    m = re.match(r'^[0-9A-Fa-f]+$', s)
    if m:
        return int(s, 16) & 0xFFFF
    return None

def _is_label_name(s):
    return bool(re.match(r'^[A-Za-z_]\w*$', s.strip()))

def _split_operands(ops_str):
    if not ops_str or not ops_str.strip():
        return []
    result = []
    i = 0
    s = ops_str
    depth = 0
    token = ''
    while i < len(s):
        ch = s[i]
        if ch == '(':
            depth += 1
            token += ch
        elif ch == ')':
            depth -= 1
            token += ch
        elif ch == ',' and depth == 0:
            result.append(token.strip())
            token = ''
        else:
            token += ch
        i += 1
    if token.strip():
        result.append(token.strip())
    return result

class Assembler:
    def __init__(self):
        self.reset()

    def reset(self):
        self.imem_init = {}
        self.dmem_init = {}
        self.labels = {}
        self.text_addr = 0
        self.data_addr = 0
        self.mode = 'text'
        self.errors = []

    def assemble(self, source_text):
        self.reset()
        lines = source_text.split('\n')

        # ---- Pass 1: collect labels and count sizes ----
        self.text_addr = 0
        self.data_addr = 0
        self.mode = 'text'
        for lineno, raw in enumerate(lines):
            line = self._strip_comment(raw).strip()
            if not line:
                continue
            label, rest = self._extract_label(line)
            if label:
                if self.mode == 'text':
                    self.labels[label] = ('text', self.text_addr)
                else:
                    self.labels[label] = ('data', self.data_addr)
            if not rest:
                continue
            if rest.startswith('.'):
                self._handle_directive_pass1(rest)
                continue
            mnemonic, ops_str = self._split_mnemonic(rest)
            mnemonic = MNEMONIC_GROUPS.get(mnemonic, mnemonic)
            instr_size = self._instr_size(mnemonic, ops_str)
            if instr_size is None:
                self.errors.append(f"Line {lineno+1}: unknown instruction '{rest}'")
                continue
            if self.mode == 'text':
                self.text_addr += instr_size

        # ---- Pass 2: generate machine code ----
        self.text_addr = 0
        self.data_addr = 0
        self.mode = 'text'
        for lineno, raw in enumerate(lines):
            line = self._strip_comment(raw).strip()
            if not line:
                continue
            _, rest = self._extract_label(line)
            if not rest:
                continue
            if rest.startswith('.'):
                self._handle_directive_pass2(rest)
                continue
            mnemonic, ops_str = self._split_mnemonic(rest)
            mnemonic = MNEMONIC_GROUPS.get(mnemonic, mnemonic)
            words = self._assemble_instr(mnemonic, ops_str)
            if words is None:
                self.errors.append(f"Line {lineno+1}: cannot assemble '{rest}'")
                continue
            if self.mode == 'text':
                for w in words:
                    self.imem_init[self.text_addr] = w & 0xFFFF
                    self.text_addr += 1

        return self.imem_init, self.dmem_init, self.labels, self.errors

    def _strip_comment(self, line):
        m = re.search(r'[;／／]', line)
        if m:
            line = line[:m.start()]
        m = re.search(r'//', line)
        if m:
            line = line[:m.start()]
        return line

    def _extract_label(self, line):
        m = re.match(r'^(\w+)\s*:\s*(.*)', line)
        if m:
            return m.group(1).upper(), m.group(2).strip()
        return None, line

    def _split_mnemonic(self, line):
        m = re.match(r'^(\S+)\s*(.*)', line)
        if m:
            return m.group(1).upper(), m.group(2).strip()
        return line.upper(), ''

    def _handle_directive_pass1(self, dline):
        m = re.match(r'^\.(\w+)\s*(.*)', dline, re.I)
        if not m:
            return
        d = m.group(1).upper()
        args = m.group(2).strip()
        if d in ('TEXT', 'CODE'):
            self.mode = 'text'
        elif d == 'DATA':
            self.mode = 'data'
        elif d == 'ORG':
            val = self._resolve_value(args)
            if self.mode == 'text':
                self.text_addr = val
            else:
                self.data_addr = val
        elif d == 'DB':
            vals = self._parse_data_list(args)
            if self.mode == 'data':
                self.data_addr += len(vals)
        elif d == 'DW':
            vals = self._parse_data_list(args)
            if self.mode == 'data':
                self.data_addr += len(vals) * 2

    def _handle_directive_pass2(self, dline):
        m = re.match(r'^\.(\w+)\s*(.*)', dline, re.I)
        if not m:
            return
        d = m.group(1).upper()
        args = m.group(2).strip()
        if d in ('TEXT', 'CODE'):
            self.mode = 'text'
        elif d == 'DATA':
            self.mode = 'data'
        elif d == 'ORG':
            val = self._resolve_value(args)
            if self.mode == 'text':
                self.text_addr = val
            else:
                self.data_addr = val
        elif d == 'DB':
            vals = self._parse_data_list(args)
            for v in vals:
                self.dmem_init[self.data_addr] = v & 0xFF
                self.data_addr += 1
        elif d == 'DW':
            vals = self._parse_data_list(args)
            for v in vals:
                self.dmem_init[self.data_addr] = v & 0xFF
                self.dmem_init[(self.data_addr + 1) & 0xFFFF] = (v >> 8) & 0xFF
                self.data_addr += 2

    def _parse_data_list(self, args):
        if not args:
            return []
        vals = []
        for part in args.split(','):
            part = part.strip()
            if not part:
                continue
            v = self._resolve_value(part)
            vals.append(v & 0xFFFF)
        return vals

    def _resolve_value(self, s):
        s = s.strip()
        v = _parse_hex(s)
        if v is not None:
            return v
        if s.upper() in self.labels:
            return self.labels[s.upper()][1]
        return 0

    def _instr_size(self, mnemonic, ops_str):
        mnemonic = mnemonic.upper()
        if mnemonic in ('NOP', 'HLT'):
            return 1
        if mnemonic == 'LDI':
            return 2
        if mnemonic == 'MOV':
            ops = _split_operands(ops_str)
            if ops and '(' in ops[0].upper():
                return 1
            return 1
        if mnemonic in ('JC', 'MUL', 'DEC', 'JMP', 'INC'):
            return 1
        if mnemonic in ('ADDM', 'SUBM', 'LDR'):
            return 1
        if mnemonic in ('STM', 'LDM'):
            return 2
        return None

    def _assemble_instr(self, mnemonic, ops_str):
        mnemonic = mnemonic.upper()
        ops = _split_operands(ops_str)

        if mnemonic == 'NOP':
            return [0x0000]
        if mnemonic == 'HLT':
            return [(OP_HLT << 12)]

        if mnemonic == 'MOV':
            return self._asm_mov(ops)
        if mnemonic == 'LDI':
            return self._asm_ldi(ops)
        if mnemonic == 'JC':
            return self._asm_jc(ops)
        if mnemonic == 'MUL':
            return self._asm_mul(ops)
        if mnemonic == 'DEC':
            return self._asm_dec(ops)
        if mnemonic == 'JMP':
            return self._asm_jmp(ops)
        if mnemonic == 'STM':
            return self._asm_stm(ops)
        if mnemonic == 'ADDM':
            return self._asm_addm(ops)
        if mnemonic == 'SUBM':
            return self._asm_subm(ops)
        if mnemonic == 'LDM':
            return self._asm_ldm(ops)
        if mnemonic == 'INC':
            return self._asm_inc(ops)
        if mnemonic == 'LDR':
            return self._asm_ldr(ops)
        return None

    def _asm_mov(self, ops):
        if len(ops) != 2:
            return None
        o0, o1 = ops[0].strip().upper(), ops[1].strip().upper()
        if '(' in o0 and ')+' in o0:
            m = re.match(r'^\(R(\d)\)\+$', o0)
            if not m:
                return None
            rd = int(m.group(1))
            rs = _parse_reg(o1)
            if rs is None:
                return None
            word = (OP_STR << 12) | (rd << 8) | (rs << 4)
            return [word]
        rd = _parse_reg(o0)
        rs = _parse_reg(o1)
        if rd is None or rs is None:
            return None
        word = (OP_MOV << 12) | (rd << 8) | (rs << 4)
        return [word]

    def _asm_ldi(self, ops):
        if len(ops) != 2:
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            return None
        imm = self._resolve_value(ops[1])
        word1 = (OP_LDI << 12) | (rd << 8)
        word2 = imm & 0xFFFF
        return [word1, word2]

    def _asm_jc(self, ops):
        if len(ops) != 2:
            self.errors.append(f"JC needs 2 operands, got {len(ops)}")
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            self.errors.append(f"JC first operand must be register, got '{ops[0]}'")
            return None
        cond = ops[1].strip().upper()
        if cond not in COND_MAP:
            self.errors.append(f"JC unknown condition '{cond}'")
            return None
        cc = COND_MAP[cond]
        word = (OP_JC << 12) | (rd << 8) | cc
        return [word]

    def _asm_mul(self, ops):
        if len(ops) != 2:
            return None
        rd = _parse_reg(ops[0])
        rs = _parse_reg(ops[1])
        if rd is None or rs is None:
            return None
        word = (OP_MUL << 12) | (rd << 8) | (rs << 4)
        return [word]

    def _asm_dec(self, ops):
        if len(ops) != 1:
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            return None
        word = (OP_DEC << 12) | (rd << 8)
        return [word]

    def _asm_jmp(self, ops):
        if len(ops) != 1:
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            return None
        word = (OP_JMP << 12) | (rd << 8)
        return [word]

    def _asm_stm(self, ops):
        if len(ops) != 2:
            return None
        addr_str = ops[0].strip()
        rs = _parse_reg(ops[1])
        if rs is None:
            return None
        addr = self._resolve_value(addr_str)
        word1 = (OP_STM << 12) | (rs << 4)
        word2 = addr & 0xFFFF
        return [word1, word2]

    def _asm_addm(self, ops):
        if len(ops) != 2:
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            return None
        o1 = ops[1].strip().upper()
        m = re.match(r'^@\(R(\d)\)\+$', o1)
        if not m:
            return None
        rs = int(m.group(1))
        word = (OP_ADDM << 12) | (rd << 8) | (rs << 4)
        return [word]

    def _asm_subm(self, ops):
        if len(ops) != 2:
            return None
        o0 = ops[0].strip().upper()
        m = re.match(r'^\(R(\d)\)$', o0)
        if not m:
            return None
        rs = int(m.group(1))
        rd = _parse_reg(ops[1])
        if rd is None:
            return None
        word = (OP_SUBM << 12) | (rd << 8) | (rs << 4)
        return [word]

    def _asm_ldm(self, ops):
        if len(ops) != 2:
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            return None
        addr = self._resolve_value(ops[1])
        word1 = (OP_LDM << 12) | (rd << 8)
        word2 = addr & 0xFFFF
        return [word1, word2]

    def _asm_inc(self, ops):
        if len(ops) != 1:
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            return None
        word = (OP_INC << 12) | (rd << 8)
        return [word]

    def _asm_ldr(self, ops):
        if len(ops) != 2:
            return None
        rd = _parse_reg(ops[0])
        if rd is None:
            return None
        o1 = ops[1].strip().upper()
        m = re.match(r'^\(R(\d)\)$', o1)
        if not m:
            return None
        rs = int(m.group(1))
        word = (OP_LDR << 12) | (rd << 8) | (rs << 4)
        return [word]
