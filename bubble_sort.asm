; 冒泡排序 (Bubble Sort) — 最终版
; 标志位规则: 只有算术指令(SUB/ADD/MUL/INC/DEC)修改 Z/C/N
;            LDI/LDM/LDR/MOV/STR/STM/JC/JMP 不修改标志位
; 寄存器分配:
;   R0 = 临时/比较
;   R1 = 数组指针
;   R2 = 内循环计数器
;   R3 = 外循环计数器
;   R4 = a[j]
;   R5 = a[j+1] / SKIP跳转目标(共享)
;   R6 = INNER 跳转目标
;   R7 = OUTER 跳转目标 / SUB间接指针

.data
.org 0x0100
ARRAY: .DB 05, 03, 08, 01, 09, 02, 07, 04, 06
N:     .DB 09
; 存储跳转地址 (LDM加载到寄存器, 不修改标志位)
DONE_ADDR: .DW DONE

.text
.org 0x0000

    LDI R6, INNER      ; R6 = 内循环入口地址

    LDI R0, N           ; R0 = &N
    LDR R3, (R0)        ; R3 = n = 9

OUTER:
    DEC R3              ; R3 = n-1, n-2, ..., 1 (修改Z/C/N)
    LDM R0, DONE_ADDR   ; R0 = DONE 地址 (不修改标志)
    JC R0, Z            ; R3==0 则排序完成

    MOV R2, R3          ; 内循环次数 = R3
    LDI R1, ARRAY       ; R1 = &array[0]

INNER:
    LDR R4, (R1)        ; R4 = a[j]
    MOV R0, R1          ; R0 = &a[j]
    INC R0              ; R0 = &a[j+1]
    LDR R5, (R0)        ; R5 = a[j+1]

    ; 比较 a[j] 与 a[j+1]
    MOV R7, R0          ; R7 = &a[j+1] (SUB间接指针)
    MOV R0, R4          ; R0 = a[j]
    SUB (R7), R0        ; R0 = a[j]-a[j+1], 设置 Z/C/N 标志

    ; LDI不修改标志, JC可检查SUB设置的标志
    LDI R5, SKIP        ; R5 = SKIP 地址
    JC R5, Z            ; a[j]==a[j+1] → 跳过交换
    JC R5, C            ; a[j]< a[j+1] → 跳过交换

    ; --- 交换 a[j] 和 a[j+1] ---
    ; R5被LDI覆盖, 从内存重新加载 a[j+1]
    MOV R0, R1
    INC R0
    LDR R5, (R0)        ; R5 = a[j+1]

    MOV R7, R1          ; R7 = &a[j]
    MOV (R7)+, R5       ; [R7]=a[j+1], R7++ → &a[j+1]
    MOV (R7)+, R4       ; [R7]=a[j], R7++

SKIP:
    INC R1              ; 移动到下一对元素 (修改标志)
    DEC R2              ; 内循环计数-- (修改标志,Z=1 if R2==0)
    LDI R7, OUTER       ; 重新加载外循环地址 (不修改标志)
    JC R6, NZ           ; R2!=0 → 继续内循环 (检查DEC设置的Z)
    JMP R7              ; 内循环结束 → 回到外循环

DONE:
    HLT
