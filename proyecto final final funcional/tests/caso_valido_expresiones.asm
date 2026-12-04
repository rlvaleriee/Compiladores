.data
.align 3
__flt_zero: .double 0.0
flt1: .double 2.5
flt2: .double 1.0
g_r: .double 0.0
g_t1: .double 0.0
g_t13: .double 0.0
g_t15: .double 0.0
g_t9: .double 0.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
g_a: .word 0
g_b: .word 0
g_c: .word 0
g_t10: .word 0
g_t11: .word 0
g_t12: .word 0
g_t14: .word 0
g_t16: .word 0
g_t17: .word 0
g_t18: .word 0
g_t2: .word 0
g_t3: .word 0
g_t4: .word 0
g_t5: .word 0
g_t6: .word 0
g_t7: .word 0
g_t8: .word 0

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0
    move $fp, $sp
    # a = 2
    li $t0, 2
    sw $t0, g_a
    # b = 3
    li $t0, 3
    sw $t0, g_b
    # c = 0
    li $t0, 0
    sw $t0, g_c
    # t1 = (float) 0
    li $t0, 0
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, g_t1
    # r = t1
    s.d $f0, g_r
    # t2 = b * 4
    lw $t0, g_b
    li $t1, 4
    mul $t0, $t0, $t1
    sw $t0, g_t2
    # t3 = a + t2
    lw $t0, g_a
    lw $t1, g_t2
    add $t0, $t0, $t1
    sw $t0, g_t3
    # c = t3
    sw $t0, g_c
    # t4 = a + b
    lw $t0, g_a
    lw $t1, g_b
    add $t0, $t0, $t1
    sw $t0, g_t4
    # t5 = t4 * 4
    li $t1, 4
    mul $t0, $t0, $t1
    sw $t0, g_t5
    # c = t5
    sw $t0, g_c
    # t6 = a - b
    lw $t0, g_a
    lw $t1, g_b
    sub $t0, $t0, $t1
    sw $t0, g_t6
    # t7 = t6 - 1
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, g_t7
    # c = t7
    sw $t0, g_c
    # c = 0
    li $t0, 0
    sw $t0, g_c
    # b = c
    sw $t0, g_b
    # a = b
    sw $t0, g_a
    # t8 = -a
    neg $t0, $t0
    sw $t0, g_t8
    # t9 = (float) b
    lw $t0, g_b
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, g_t9
    # t10 = t9 * 2.5
    l.d $f2, flt1
    mul.d $f0, $f0, $f2
    s.d $f0, g_t10
    # t11 = -t10
    lw $t0, g_t10
    neg $t0, $t0
    sw $t0, g_t11
    # t12 = t11 / 1.0
    l.d $f0, g_t11
    l.d $f2, flt2
    l.d $f4, __flt_zero
    c.eq.d $f2, $f4
    bc1t __err_div
    div.d $f0, $f0, $f2
    s.d $f0, g_t12
    # t13 = (float) t8
    lw $t0, g_t8
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, g_t13
    # t14 = t13 + t12
    l.d $f2, g_t12
    add.d $f0, $f0, $f2
    s.d $f0, g_t14
    # t15 = (float) t14
    lw $t0, g_t14
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, g_t15
    # r = t15
    s.d $f0, g_r
    # t16 = a < b
    lw $t0, g_a
    lw $t1, g_b
    slt $t0, $t0, $t1
    sw $t0, g_t16
    # t17 = b > a
    lw $t0, g_b
    lw $t1, g_a
    sgt $t0, $t0, $t1
    sw $t0, g_t17
    # t18 = t16 == t17
    lw $t0, g_t16
    lw $t1, g_t17
    seq $t0, $t0, $t1
    sw $t0, g_t18
    # c = t18
    sw $t0, g_c
    # halt
    li $v0, 10
    syscall

# -------------------------------------------------------------
# Rutinas de soporte (strings y errores de ejecucion)
# -------------------------------------------------------------
__concat:
    move $t0, $a0
    li $t2, 0
__concat_len1:
    lb $t3, 0($t0)
    beq $t3, $zero, __concat_len2_init
    addi $t0, $t0, 1
    addi $t2, $t2, 1
    j __concat_len1
__concat_len2_init:
    move $t1, $a1
__concat_len2:
    lb $t3, 0($t1)
    beq $t3, $zero, __concat_alloc
    addi $t1, $t1, 1
    addi $t2, $t2, 1
    j __concat_len2
__concat_alloc:
    addi $t2, $t2, 1
    move $t5, $a0
    move $a0, $t2
    li $v0, 9
    syscall
    move $t4, $v0
    move $t0, $t5
__concat_cp1:
    lb $t3, 0($t0)
    beq $t3, $zero, __concat_cp2
    sb $t3, 0($t4)
    addi $t0, $t0, 1
    addi $t4, $t4, 1
    j __concat_cp1
__concat_cp2:
    lb $t3, 0($a1)
    sb $t3, 0($t4)
    beq $t3, $zero, __concat_done
    addi $a1, $a1, 1
    addi $t4, $t4, 1
    j __concat_cp2
__concat_done:
    jr $ra

__strequal:
    lb $t0, 0($a0)
    lb $t1, 0($a1)
    bne $t0, $t1, __strequal_false
    beq $t0, $zero, __strequal_true
    addi $a0, $a0, 1
    addi $a1, $a1, 1
    j __strequal
__strequal_true:
    li $v0, 1
    jr $ra
__strequal_false:
    li $v0, 0
    jr $ra

__err_div:
    la $a0, __err_div_msg
    j __error

__err_stack:
    la $a0, __err_stack_msg
    j __error

__error:
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall
