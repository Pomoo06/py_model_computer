import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from cpu_model import CPU
from memory import InstructionMemory, DataMemory
from assembler import Assembler

class CPU_GUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("计算机组成原理模型机 - CPU Simulator")
        self.root.geometry("1280x900")
        self.root.minsize(1100, 750)

        self.imem = InstructionMemory()
        self.dmem = DataMemory()
        self.cpu = CPU(self.imem, self.dmem)
        self.assembler = Assembler()
        self.running = False
        self.run_speed = tk.IntVar(value=20)
        self.assembled_imem = {}
        self.assembled_dmem = {}
        self.struct_win = None

        self._build_ui()
        self._update_all_displays()

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=5)
        main_frame.pack(fill=tk.BOTH, expand=True)

        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0,3))
        ttk.Button(toolbar, text="打开文件", command=self._open_file).pack(side=tk.LEFT, padx=2)
        self.btn_struct = ttk.Button(toolbar, text="显示结构图", command=self._toggle_structure_window)
        self.btn_struct.pack(side=tk.LEFT, padx=2)
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=4)

        code_frame = ttk.LabelFrame(main_frame, text="汇编代码输入", padding=3)
        code_frame.pack(fill=tk.X, pady=(0,3))
        self.code_input = tk.Text(code_frame, height=10, font=("Consolas", 10),
                                  wrap=tk.NONE, undo=True)
        self.code_input.pack(fill=tk.BOTH, expand=True)

        ctrl_frame = ttk.Frame(main_frame)
        ctrl_frame.pack(fill=tk.X, pady=(0,5))
        self.btn_load = ttk.Button(ctrl_frame, text="汇编/加载", command=self._load)
        self.btn_load.pack(side=tk.LEFT, padx=2)
        self.btn_step = ttk.Button(ctrl_frame, text="单步", command=self._step)
        self.btn_step.pack(side=tk.LEFT, padx=2)
        self.btn_run = ttk.Button(ctrl_frame, text="▶ 运行", command=self._start_run)
        self.btn_run.pack(side=tk.LEFT, padx=2)
        self.btn_pause = ttk.Button(ctrl_frame, text="⏸ 暂停", command=self._pause)
        self.btn_pause.pack(side=tk.LEFT, padx=2)
        self.btn_reset = ttk.Button(ctrl_frame, text="↺ 复位", command=self._reset)
        self.btn_reset.pack(side=tk.LEFT, padx=2)
        ttk.Separator(ctrl_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Label(ctrl_frame, text="速度:").pack(side=tk.LEFT)
        self.speed_scale = ttk.Scale(ctrl_frame, from_=1, to=100, variable=self.run_speed,
                                     orient=tk.HORIZONTAL, length=140)
        self.speed_scale.pack(side=tk.LEFT, padx=2)
        self.lbl_speed = ttk.Label(ctrl_frame, text="20", width=3)
        self.lbl_speed.pack(side=tk.LEFT)
        self.run_speed.trace_add('write', lambda *a: self.lbl_speed.configure(
            text=str(self.run_speed.get())))
        self.lbl_status = ttk.Label(ctrl_frame, text="就绪", foreground="gray")
        self.lbl_status.pack(side=tk.RIGHT, padx=4)

        panels = ttk.Frame(main_frame)
        panels.pack(fill=tk.X, pady=(0,3))

        reg_frame = ttk.LabelFrame(panels, text="寄存器 (16-bit)", padding=2)
        reg_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2)
        self.reg_labels = {}
        for i, name in enumerate(['R0','R1','R2','R3','R4','R5','R6','R7','PC','IR','MAR','MDR']):
            ttk.Label(reg_frame, text=f"{name}:", font=("Consolas", 9, "bold"),
                      width=4, anchor='e').grid(row=i, column=0, sticky='e', padx=(4,1))
            lbl = ttk.Label(reg_frame, text="0000", font=("Consolas", 9),
                           width=5, anchor='w', foreground="#0066CC")
            lbl.grid(row=i, column=1, sticky='w', padx=(0,4))
            self.reg_labels[name] = lbl

        alu_frame = ttk.LabelFrame(panels, text="ALU / 标志", padding=2)
        alu_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=2)
        ttk.Label(alu_frame, text="操作:", font=("Consolas", 9)).grid(row=0, column=0, sticky='e')
        self.lbl_alu_op = ttk.Label(alu_frame, text="---", font=("Consolas", 9, "bold"),
                                    foreground="#CC6600", width=6)
        self.lbl_alu_op.grid(row=0, column=1, sticky='w')
        ttk.Label(alu_frame, text="A:", font=("Consolas", 9)).grid(row=1, column=0, sticky='e')
        self.lbl_alu_a = ttk.Label(alu_frame, text="0000", font=("Consolas", 9), width=6)
        self.lbl_alu_a.grid(row=1, column=1, sticky='w')
        ttk.Label(alu_frame, text="B:", font=("Consolas", 9)).grid(row=2, column=0, sticky='e')
        self.lbl_alu_b = ttk.Label(alu_frame, text="0000", font=("Consolas", 9), width=6)
        self.lbl_alu_b.grid(row=2, column=1, sticky='w')
        ttk.Label(alu_frame, text="结果:", font=("Consolas", 9)).grid(row=3, column=0, sticky='e')
        self.lbl_alu_res = ttk.Label(alu_frame, text="0000", font=("Consolas", 9, "bold"),
                                     foreground="#CC0000", width=6)
        self.lbl_alu_res.grid(row=3, column=1, sticky='w')
        ttk.Separator(alu_frame, orient=tk.HORIZONTAL).grid(row=4, column=0, columnspan=2,
                                                            sticky='ew', pady=2)
        self.lbl_z = ttk.Label(alu_frame, text="Z:0", font=("Consolas", 10, "bold"))
        self.lbl_z.grid(row=5, column=0, sticky='e')
        self.lbl_c = ttk.Label(alu_frame, text="C:0", font=("Consolas", 10, "bold"))
        self.lbl_c.grid(row=5, column=1, sticky='w', padx=(10,0))
        self.lbl_n = ttk.Label(alu_frame, text="N:0", font=("Consolas", 10, "bold"))
        self.lbl_n.grid(row=6, column=0, sticky='e')

        bus_frame = ttk.LabelFrame(panels, text="总线", padding=2)
        bus_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=2)
        ttk.Label(bus_frame, text="AB (16-bit):", font=("Consolas", 9)).grid(row=0, column=0, sticky='e')
        self.lbl_ab = ttk.Label(bus_frame, text="0000", font=("Consolas", 9, "bold"),
                                foreground="#006600", width=5)
        self.lbl_ab.grid(row=0, column=1, sticky='w')
        ttk.Label(bus_frame, text="DB (8-bit):", font=("Consolas", 9)).grid(row=1, column=0, sticky='e')
        self.lbl_db = ttk.Label(bus_frame, text="00", font=("Consolas", 9, "bold"),
                                foreground="#006600", width=5)
        self.lbl_db.grid(row=1, column=1, sticky='w')
        ttk.Label(bus_frame, text="IDB (16-bit):", font=("Consolas", 9)).grid(row=2, column=0, sticky='e')
        self.lbl_idb = ttk.Label(bus_frame, text="0000", font=("Consolas", 9, "bold"),
                                 foreground="#006600", width=5)
        self.lbl_idb.grid(row=2, column=1, sticky='w')

        cu_frame = ttk.LabelFrame(panels, text="控制单元", padding=2)
        cu_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2)
        ttk.Label(cu_frame, text="状态:", font=("Consolas", 9)).grid(row=0, column=0, sticky='e')
        self.lbl_state = ttk.Label(cu_frame, text="FETCH1", font=("Consolas", 9, "bold"),
                                   foreground="#993399", width=14)
        self.lbl_state.grid(row=0, column=1, sticky='w')
        ttk.Label(cu_frame, text="指令:", font=("Consolas", 9)).grid(row=1, column=0, sticky='e')
        self.lbl_instr = ttk.Label(cu_frame, text="---", font=("Consolas", 9), width=20)
        self.lbl_instr.grid(row=1, column=1, sticky='w')
        ttk.Label(cu_frame, text="周期:", font=("Consolas", 9)).grid(row=2, column=0, sticky='e')
        self.lbl_cycle = ttk.Label(cu_frame, text="0", font=("Consolas", 9), width=6)
        self.lbl_cycle.grid(row=2, column=1, sticky='w')

        mem_frame = ttk.Frame(main_frame)
        mem_frame.pack(fill=tk.BOTH, expand=True, pady=(0,3))

        imem_box = ttk.LabelFrame(mem_frame, text="指令存储器 IMEM (16-bit)", padding=2)
        imem_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2)
        self.imem_text = tk.Text(imem_box, height=12, font=("Consolas", 9),
                                 wrap=tk.NONE, state=tk.DISABLED, bg="#F8F8F8")
        self.imem_text.pack(fill=tk.BOTH, expand=True)

        dmem_box = ttk.LabelFrame(mem_frame, text="数据存储器 DMEM (8-bit)", padding=2)
        dmem_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2)
        self.dmem_text = tk.Text(dmem_box, height=12, font=("Consolas", 9),
                                 wrap=tk.NONE, state=tk.DISABLED, bg="#F8F8F8")
        self.dmem_text.pack(fill=tk.BOTH, expand=True)

        log_frame = ttk.LabelFrame(main_frame, text="周期日志", padding=2)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0,3))
        self.log_text = tk.Text(log_frame, height=6, font=("Consolas", 9),
                                wrap=tk.NONE, state=tk.DISABLED, bg="#1E1E1E",
                                fg="#D4D4D4")
        self.log_text.pack(fill=tk.BOTH, expand=True)

        bottom_bar = ttk.Frame(main_frame)
        bottom_bar.pack(fill=tk.X)
        ttk.Button(bottom_bar, text="保存日志", command=self._save_log).pack(side=tk.LEFT, padx=2)
        ttk.Button(bottom_bar, text="保存DMEM", command=self._save_dmem).pack(side=tk.LEFT, padx=2)

    def _toggle_structure_window(self):
        if self.struct_win and self.struct_win.win.winfo_exists():
            self.struct_win.stop_anim()
            self.struct_win.win.destroy()
            self.struct_win = None
            self.btn_struct.configure(text="显示结构图")
        else:
            self.struct_win = CPUStructureWindow(self.root, self.cpu, self.dmem)
            self.struct_win.set_close_callback(self._on_struct_close)
            self.btn_struct.configure(text="隐藏结构图")
            self._update_structure_win()

    def _on_struct_close(self):
        self.struct_win = None
        self.btn_struct.configure(text="显示结构图")

    def _update_structure_win(self):
        if self.struct_win and self.struct_win.win.winfo_exists():
            info = self.cpu.get_active_paths()
            self.struct_win.update(info)

    def _open_file(self):
        filename = filedialog.askopenfilename(
            title="打开汇编文件",
            filetypes=[("汇编文件", "*.asm *.txt"), ("所有文件", "*.*")])
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.code_input.delete("1.0", tk.END)
                self.code_input.insert("1.0", content)
            except Exception as e:
                messagebox.showerror("错误", f"读取文件失败: {e}")

    def _load(self):
        self._pause()
        code = self.code_input.get("1.0", tk.END)
        imem_init, dmem_init, labels, errors = self.assembler.assemble(code)
        if errors:
            messagebox.showerror("汇编错误", "\n".join(errors))
            self.lbl_status.configure(text="汇编失败", foreground="red")
            return
        self.assembled_imem = imem_init
        self.assembled_dmem = dmem_init
        self.imem.clear()
        self.dmem.clear()
        self.imem.load(imem_init)
        self.dmem.load(dmem_init)
        self.cpu.reset()
        self.cpu.log.clear()
        self.lbl_status.configure(
            text=f"汇编成功 | {len(imem_init)} 字指令 | {len(dmem_init)} 字节数据",
            foreground="green")
        self._update_all_displays()

    def _step(self):
        self._pause()
        if self.cpu.halted:
            return
        self.cpu.step_cycle()
        self._update_all_displays()
        if self.cpu.halted:
            self.lbl_status.configure(text="已停机 (HLT)", foreground="red")
            self._update_structure_win()

    def _start_run(self):
        if self.cpu.halted:
            return
        self.running = True
        self.lbl_status.configure(text="运行中...", foreground="blue")
        self.btn_run.configure(state=tk.DISABLED)
        self._run_tick()

    def _run_tick(self):
        if not self.running or self.cpu.halted:
            self._on_run_done()
            return
        self.cpu.step_cycle()
        self._update_all_displays()
        if self.cpu.halted:
            self._on_run_done()
            return
        delay = max(1, int(1000 / self.run_speed.get()))
        self.root.after(delay, self._run_tick)

    def _on_run_done(self):
        self.running = False
        self.btn_run.configure(state=tk.NORMAL)
        if self.cpu.halted:
            self.lbl_status.configure(text="已停机 (HLT)", foreground="red")
            self._update_all_displays()
        else:
            self.lbl_status.configure(text="已暂停", foreground="gray")

    def _pause(self):
        self.running = False
        self.btn_run.configure(state=tk.NORMAL)
        if not self.cpu.halted:
            self.lbl_status.configure(text="已暂停", foreground="gray")

    def _reset(self):
        self._pause()
        self.imem.clear()
        self.dmem.clear()
        self.imem.load(self.assembled_imem)
        self.dmem.load(self.assembled_dmem)
        self.cpu.reset()
        self.lbl_status.configure(text="已复位", foreground="gray")
        self._update_all_displays()

    def _save_log(self):
        filename = filedialog.asksaveasfilename(
            title="保存周期日志", defaultextension=".txt",
            filetypes=[("文本文件", "*.txt")])
        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("CPU Cycle Log\n" + "=" * 120 + "\n\n")
                for entry in self.cpu.log:
                    f.write(entry + '\n')
            self.lbl_status.configure(text=f"日志已保存: {filename}", foreground="green")

    def _save_dmem(self):
        filename = filedialog.asksaveasfilename(
            title="保存数据存储器", defaultextension=".txt",
            filetypes=[("文本文件", "*.txt")])
        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("Data Memory Dump (hex)\n" + "=" * 78 + "\n")
                f.write("Addr    00 01 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F\n")
                f.write("-" * 78 + "\n")
                for base in range(0, 65536, 16):
                    row = [self.dmem.read_byte(base + i) for i in range(16)]
                    if all(b == 0 for b in row):
                        continue
                    line = f'{base:04X}   '
                    for b in row:
                        line += f'{b:02X} '
                    f.write(line.rstrip() + "\n")
            self.lbl_status.configure(text=f"DMEM已保存: {filename}", foreground="green")

    def _update_all_displays(self):
        self._update_registers()
        self._update_alu_flags()
        self._update_buses()
        self._update_control()
        self._update_imem()
        self._update_dmem()
        self._update_log()
        self._update_structure_win()

    def _update_registers(self):
        cpu = self.cpu
        for i in range(8):
            self.reg_labels[f'R{i}'].configure(text=f"{cpu.R[i]:04X}")
        self.reg_labels['PC'].configure(text=f"{cpu.PC:04X}")
        self.reg_labels['IR'].configure(text=f"{cpu.IR:04X}")
        self.reg_labels['MAR'].configure(text=f"{cpu.MAR:04X}")
        self.reg_labels['MDR'].configure(text=f"{cpu.MDR:04X}")

    def _update_alu_flags(self):
        cpu = self.cpu
        if cpu.state.startswith('FETCH'):
            op = 'FETCH'
        elif cpu.state == 'DECODE':
            op = 'DECODE'
        elif cpu.opcode == 0x5:
            op = 'MUL'
        elif cpu.opcode == 0x6:
            op = 'DEC'
        elif cpu.opcode == 0xC:
            op = 'INC'
        elif cpu.opcode == 0x9:
            op = 'ADD'
        elif cpu.opcode == 0xA:
            op = 'SUB'
        elif cpu.opcode == 0x2:
            op = 'MOV'
        else:
            op = '---'
        self.lbl_alu_op.configure(text=op)
        self.lbl_alu_a.configure(text=f"{cpu.internal_bus:04X}")
        self.lbl_alu_b.configure(text=f"{cpu.temp_data:04X}")
        self.lbl_alu_res.configure(text=f"{cpu.R[cpu.rd]:04X}" if cpu.rd < 8 else "0000")
        zc = "#CC0000" if cpu.Z else "#888888"
        cc = "#CC0000" if cpu.C else "#888888"
        nc = "#CC0000" if cpu.N else "#888888"
        self.lbl_z.configure(text=f"Z:{cpu.Z}", foreground=zc)
        self.lbl_c.configure(text=f"C:{cpu.C}", foreground=cc)
        self.lbl_n.configure(text=f"N:{cpu.N}", foreground=nc)

    def _update_buses(self):
        cpu = self.cpu
        self.lbl_ab.configure(text=f"{cpu.address_bus:04X}")
        self.lbl_db.configure(text=f"{cpu.data_bus:02X}")
        self.lbl_idb.configure(text=f"{cpu.internal_bus:04X}")

    def _update_control(self):
        cpu = self.cpu
        self.lbl_state.configure(text=cpu.state)
        self.lbl_cycle.configure(text=str(cpu.cycle))
        disasm = self.cpu.get_disasm(cpu.IR)
        self.lbl_instr.configure(text=disasm)

    def _update_imem(self):
        self.imem_text.configure(state=tk.NORMAL)
        self.imem_text.delete("1.0", tk.END)
        max_addr = max(self.assembled_imem.keys()) if self.assembled_imem else 0x3F
        max_addr = ((max_addr // 16) + 2) * 16
        for addr in range(0, min(max_addr, 256)):
            w = self.imem.read(addr)
            asm = self.cpu.get_disasm(w)
            marker = ">" if addr == self.cpu.PC else " "
            if addr in self.assembled_imem:
                line = f" {marker}{addr:04X}: {w:04X}  {asm}\n"
            elif w == 0xE000:
                line = f" {marker}{addr:04X}: (empty)\n"
            else:
                line = f" {marker}{addr:04X}: {w:04X}  {asm}\n"
            self.imem_text.insert(tk.END, line)
        self.imem_text.configure(state=tk.DISABLED)
        if self.cpu.PC < 256:
            self.imem_text.see(f"{self.cpu.PC + 1}.0")

    def _update_dmem(self):
        self.dmem_text.configure(state=tk.NORMAL)
        self.dmem_text.delete("1.0", tk.END)
        used = set(self.assembled_dmem.keys())
        if self.cpu.state not in ('FETCH1', 'FETCH2', 'DECODE'):
            if self.cpu.state in ('STR_WRITE', 'STR_INC', 'STM_WRITEL', 'STM_WRITEH',
                                   'ADDM_READ_PTR', 'ADDM_READ_DATA', 'SUBM_READ',
                                   'LDM_READL', 'LDM_READH', 'LDR_READ'):
                used.add(self.cpu.MAR & 0xFFFF)
        max_used = max(used) if used else 0xFF
        end = ((max_used // 16) + 3) * 16
        end = max(end, 0x40)
        for base in range(0, min(end, 65536), 16):
            line = f" {base:04X}: "
            for i in range(16):
                b = self.dmem.read_byte(base + i)
                line += f"{b:02X} "
            ascii_chars = ''
            for i in range(16):
                b = self.dmem.read_byte(base + i)
                ascii_chars += chr(b) if 32 <= b < 127 else '.'
            line += ' ' + ascii_chars
            self.dmem_text.insert(tk.END, line + "\n")
        self.dmem_text.configure(state=tk.DISABLED)

    def _update_log(self):
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        for entry in self.cpu.log[-30:]:
            self.log_text.insert(tk.END, entry + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def run(self):
        self.root.mainloop()


class CPUStructureWindow:
    def __init__(self, master, cpu, dmem):
        self.master = master
        self.cpu = cpu
        self.dmem = dmem
        self.win = tk.Toplevel(master)
        self.win.title("CPU 逻辑结构仿真")
        self.win.geometry("940x600")
        self.win.protocol("WM_DELETE_WINDOW", self._on_close)

        self.active_edges = set()
        self.bus_vals = {}
        self.desc_text = ''
        self.anim_running = False
        self.anim_id = None
        self.particles = []
        self.edge_lines = {}
        self._anim_frame = 0

        self._build_canvas()
        self._draw_static()
        self._create_particle_pool()

    def _on_close(self):
        self._stop_animation()
        self.win.destroy()
        if hasattr(self, '_on_close_cb') and self._on_close_cb:
            self._on_close_cb()

    def set_close_callback(self, cb):
        self._on_close_cb = cb

    def _build_canvas(self):
        self.canvas = tk.Canvas(self.win, width=920, height=580, bg='#1a1a2e')
        self.canvas.pack(fill=tk.BOTH, expand=True)

    def _r(self, comp):
        return self.components[comp]

    def _cx(self, comp):
        r = self._r(comp)
        return (r[0] + r[2]) // 2

    def _cy(self, comp):
        r = self._r(comp)
        return (r[1] + r[3]) // 2

    def _draw_static(self):
        c = self.canvas

        self.components = {
            'PC': (25, 48, 110, 88),
            'MAR': (148, 48, 233, 88),
            'AB': (275, 48, 580, 88),
            'CU': (625, 48, 790, 88),
            'IMEM': (275, 132, 430, 228),
            'DMEM': (455, 132, 610, 228),
            'DB': (148, 274, 610, 316),
            'IR': (25, 360, 110, 400),
            'MDR': (148, 360, 233, 400),
            'IDB': (275, 360, 580, 400),
            'REGFILE': (25, 445, 610, 548),
            'ALU': (650, 360, 780, 450),
            'FLAGS': (810, 425, 890, 470),
        }

        c.create_text(465, 17, text='CPU 逻辑结构 — 数据通路仿真',
                      fill='#00FFFF', font=('Microsoft YaHei', 11, 'bold'))

        box_colors = {
            'PC': '#2A3A5A', 'MAR': '#2A3A5A', 'AB': '#3A4A2A',
            'CU': '#4A3A2A', 'IMEM': '#2A4A5A', 'DMEM': '#2A4A5A',
            'DB': '#3A3A2A', 'IR': '#2A3A5A', 'MDR': '#2A3A5A',
            'IDB': '#3A2A4A', 'REGFILE': '#1E2E4A',
            'ALU': '#4A2A3A', 'FLAGS': '#3A2A3A',
        }
        self.box_ids = {}
        labels_map = {
            'AB': 'Address Bus (16-bit)', 'DB': 'Data Bus (8/16-bit)',
            'IDB': 'Internal Data Bus (16-bit)', 'IMEM': '指令存储器\n(16-bit)',
            'DMEM': '数据存储器\n(8-bit)', 'CU': '控制单元\nControl Unit',
            'REGFILE': '寄存器组 (16-bit)',
            'ALU': 'ALU\n+ - × ++ --', 'FLAGS': '标志寄存器\nZ C N',
            'PC': 'PC', 'MAR': 'MAR', 'MDR': 'MDR', 'IR': 'IR',
        }
        for name, (x1, y1, x2, y2) in self.components.items():
            clr = box_colors.get(name, '#333355')
            rid = c.create_rectangle(x1, y1, x2, y2, fill=clr, outline='#5577AA', width=2, tags=('box', name))
            self.box_ids[name] = rid
            c.create_text(self._cx(name), self._cy(name), text=labels_map.get(name, name),
                          fill='#CCDDEE', font=('Consolas', 8, 'bold'), tags=('label', name))

        edge_defs = [
            ('PC', 'MAR', 'r'), ('MAR', 'AB', 'r'),
            ('AB', 'IMEM', 'd'), ('AB', 'DMEM', 'd'),
            ('IMEM', 'DB', 'd'), ('DMEM', 'DB', 'd'),
            ('DB', 'MDR', 'lu'), ('MDR', 'IR', 'l'),
            ('MDR', 'IDB', 'r'), ('IDB', 'REGFILE', 'd'),
            ('REGFILE', 'ALU', 'r'), ('ALU', 'REGFILE', 'l'),
            ('ALU', 'FLAGS', 'r'), ('REGFILE', 'DB', 'u'),
            ('REGFILE', 'PC', 'u'), ('AB', 'MAR', 'l'),
        ]
        for src, dst, style in edge_defs:
            tag = f'{src}_{dst}'
            p1, p2 = self._edge_endpoints(src, dst, style)
            if p1 and p2:
                lid = c.create_line(p1[0], p1[1], p2[0], p2[1],
                                    fill='#446688', width=1.5, tags=('edge', tag),
                                    arrow=tk.LAST, arrowshape=(8, 10, 4))
                self.edge_lines[tag] = lid

        # Register sub-boxes inside REGFILE
        reg_names = ['R0', 'R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'PC', 'IR', 'MAR', 'MDR']
        self.reg_value_ids = {}
        for i, rn in enumerate(reg_names):
            row = i // 8
            col = i % 8
            rx1 = 36 + col * 72
            ry1 = 463 + row * 42
            rx2 = rx1 + 64
            ry2 = ry1 + 37
            c.create_rectangle(rx1, ry1, rx2, ry2, fill='#1A2A4A',
                               outline='#335588', width=1, tags=('reg_box', rn))
            c.create_text(rx1 + 32, ry1 + 10, text=rn, fill='#8899BB',
                          font=('Consolas', 8), tags=('reg_label', rn))
            tid = c.create_text(rx1 + 32, ry1 + 25, text='0000',
                                fill='#00CC88', font=('Consolas', 9, 'bold'),
                                tags=('reg_val', rn))
            self.reg_value_ids[rn] = tid

        # Bus value labels
        self.bus_labels = {}
        for bn, bx, by in [('AB', 575, 68), ('DB', 620, 295), ('IDB', 575, 380)]:
            tid = c.create_text(bx, by, text='', fill='#FFAA00',
                                font=('Consolas', 10, 'bold'), anchor='w')
            self.bus_labels[bn] = tid

        # Description line
        self.desc_label = c.create_text(465, 565, text='就绪 — 点击显示结构图',
                                        fill='#AAAAAA', font=('Consolas', 9))

        # DMEM preview column
        self.dmem_text_ids = []
        for i in range(12):
            tid = c.create_text(850, 55 + i * 16, text='', fill='#88CC88',
                                font=('Consolas', 7), anchor='w')
            self.dmem_text_ids.append(tid)

        # Flags inside FLAGS box
        flx, fly1, flx2, fly2 = self.components['FLAGS']
        fc = (flx + flx2) // 2
        self.flag_z_id = c.create_text(fc - 25, fly1 + 14, text='Z=0',
                                       fill='#666666', font=('Consolas', 10, 'bold'), tags='zflag')
        self.flag_c_id = c.create_text(fc + 25, fly1 + 14, text='C=0',
                                       fill='#666666', font=('Consolas', 10, 'bold'), tags='cflag')
        self.flag_n_id = c.create_text(fc, fly1 + 32, text='N=0',
                                       fill='#666666', font=('Consolas', 10, 'bold'), tags='nflag')

    def _edge_endpoints(self, src, dst, style):
        r1, r2 = self._r(src), self._r(dst)
        cx1, cy1 = (r1[0] + r1[2]) // 2, (r1[1] + r1[3]) // 2
        cx2, cy2 = (r2[0] + r2[2]) // 2, (r2[1] + r2[3]) // 2
        if style == 'r':
            return ((r1[2], cy1), (r2[0], cy2))
        if style == 'l':
            return ((r1[0], cy1), (r2[2], cy2))
        if style == 'd':
            return ((cx1, r1[3]), (cx2, r2[1]))
        if style == 'u':
            return ((cx1, r1[1]), (cx2, r2[3]))
        if style == 'lu':
            return ((r1[0], r1[1] + 10), (r2[2], cy2))
        if style == 'ru':
            return ((r1[2], cy1), (cx2, r2[1]))
        return ((cx1, cy1), (cx2, cy2))

    def _create_particle_pool(self):
        for _ in range(80):
            pid = self.canvas.create_oval(0, 0, 0, 0, fill='#FF6600',
                                          outline='', state=tk.HIDDEN, tags='part')
            self.particles.append({'id': pid, 'edge': '', 'progress': 0, 'active': False})

    def _start_animation(self):
        if self.anim_running:
            return
        self.anim_running = True
        self._anim_tick()

    def _stop_animation(self):
        self.anim_running = False
        if self.anim_id:
            self.master.after_cancel(self.anim_id)
            self.anim_id = None
        for p in self.particles:
            self.canvas.coords(p['id'], 0, 0, 0, 0)
            self.canvas.itemconfigure(p['id'], state=tk.HIDDEN)
            p['active'] = False

    def _anim_tick(self):
        if not self.anim_running:
            return
        edges_list = list(self.active_edges)
        if edges_list:
            ppa = max(2, len(self.particles) // max(1, len(edges_list)))
            for ei, edge in enumerate(edges_list):
                for pi in range(ppa):
                    pidx = (ei * ppa + pi + int(self._anim_frame * 10)) % len(self.particles)
                    p = self.particles[pidx]
                    p['edge'] = edge
                    p['active'] = True
                    if not hasattr(p, 'init_set') or not p.get('init_set'):
                        p['progress'] = (pi / ppa) % 1.0
                        p['init_set'] = True
        else:
            for p in self.particles:
                p['active'] = False
                p['init_set'] = False
        self._anim_frame += 0.03
        for p in self.particles:
            if not p['active']:
                continue
            p['progress'] = (p['progress'] + 0.028) % 1.0
            edge = p['edge']
            if edge in self.edge_lines:
                coords = self.canvas.coords(self.edge_lines[edge])
                if len(coords) == 4:
                    x1, y1, x2, y2 = coords
                    t = p['progress']
                    cx = x1 + (x2 - x1) * t
                    cy = y1 + (y2 - y1) * t
                    self.canvas.coords(p['id'], cx - 3, cy - 3, cx + 3, cy + 3)
                    fill_c = '#FFAA00' if t > 0.85 else '#FF6600'
                    self.canvas.itemconfigure(p['id'], state=tk.NORMAL, fill=fill_c, outline='')
        for p in self.particles:
            if not p['active']:
                self.canvas.itemconfigure(p['id'], state=tk.HIDDEN)
        self.anim_id = self.master.after(35, self._anim_tick)

    def _highlight_edges(self):
        c = self.canvas
        for tag, lid in self.edge_lines.items():
            if tag in self.active_edges:
                c.itemconfigure(lid, fill='#FF6600', width=3)
                c.lift(lid)
            else:
                c.itemconfigure(lid, fill='#446688', width=1.5)
        active_boxes = set()
        for edge in self.active_edges:
            parts = edge.split('_', 1)
            if len(parts) == 2:
                active_boxes.add(parts[0])
                active_boxes.add(parts[1])
        for name, rid in self.box_ids.items():
            if name in active_boxes:
                c.itemconfigure(rid, outline='#FF6600', width=2.5)
            else:
                c.itemconfigure(rid, outline='#5577AA', width=2)

    def _update_bus_labels(self):
        for bn, tid in self.bus_labels.items():
            if bn in self.bus_vals:
                self.canvas.itemconfigure(tid, text=f'{bn}={self.bus_vals[bn]:04X}', fill='#FFAA00')
            else:
                self.canvas.itemconfigure(tid, text='')

    def _update_reg_values(self):
        cpu = self.cpu
        vals = {}
        for i in range(8):
            vals[f'R{i}'] = f'{cpu.R[i]:04X}'
        vals['PC'] = f'{cpu.PC:04X}'
        vals['IR'] = f'{cpu.IR:04X}'
        vals['MAR'] = f'{cpu.MAR:04X}'
        vals['MDR'] = f'{cpu.MDR:02X}'
        for rn, tid in self.reg_value_ids.items():
            if rn in vals:
                self.canvas.itemconfigure(tid, text=vals[rn])

    def _update_flags(self):
        cpu = self.cpu
        zc = '#FF4444' if cpu.Z else '#666666'
        cc = '#FF4444' if cpu.C else '#666666'
        nc = '#FF4444' if cpu.N else '#666666'
        for tid, val, clr in [(self.flag_z_id, f'Z={cpu.Z}', zc),
                               (self.flag_c_id, f'C={cpu.C}', cc),
                               (self.flag_n_id, f'N={cpu.N}', nc)]:
            self.canvas.itemconfigure(tid, text=val, fill=clr)

    def _update_dmem_preview(self):
        for i, tid in enumerate(self.dmem_text_ids):
            addr = i * 4
            vals = ' '.join(f'{self.dmem.read_byte(addr + j):02X}' for j in range(4))
            self.canvas.itemconfigure(tid, text=f'{addr:04X}: {vals}')

    def update(self, path_info):
        if path_info is None:
            return
        self.active_edges = set(path_info.get('edges', []))
        self.bus_vals = path_info.get('buses', {})
        self.desc_text = path_info.get('desc', '')
        self.canvas.itemconfigure(self.desc_label, text=self.desc_text)
        if self.active_edges:
            for p in self.particles:
                p['init_set'] = False
        self._highlight_edges()
        self._update_bus_labels()
        self._update_reg_values()
        self._update_flags()
        self._update_dmem_preview()
        self._start_animation()

    def stop_anim(self):
        self._stop_animation()
        self.active_edges = set()
        self._highlight_edges()
