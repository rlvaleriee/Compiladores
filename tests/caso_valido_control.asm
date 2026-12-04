.data
.align 3
__flt_zero: .double 0.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0
    move $fp, $sp
    # call main, 0
    jal f_main
    addi $sp, $sp, 0
    # halt
    li $v0, 10
    syscall
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -104
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # i = 0
    li $t0, 0
    sw $t0, -8($fp)
    # total = 0
    li $t0, 0
    sw $t0, -16($fp)
L1:
    # t1 = i < 10
    lw $t0, -8($fp)
    li $t1, 10
    slt $t0, $t0, $t1
    sw $t0, -24($fp)
    # if_false t1 goto L2
    beq $t0, $zero, L2
    # t2 = i == 5
    lw $t0, -8($fp)
    li $t1, 5
    seq $t0, $t0, $t1
    sw $t0, -32($fp)
    # if_false t2 goto L3
    beq $t0, $zero, L3
    # t3 = total + 100
    lw $t0, -16($fp)
    li $t1, 100
    add $t0, $t0, $t1
    sw $t0, -40($fp)
    # total = t3
    sw $t0, -16($fp)
    # goto L4
    j L4
L3:
    # t4 = i > 5
    lw $t0, -8($fp)
    li $t1, 5
    sgt $t0, $t0, $t1
    sw $t0, -48($fp)
    # if_false t4 goto L5
    beq $t0, $zero, L5
    # t5 = total - 1
    lw $t0, -16($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -56($fp)
    # total = t5
    sw $t0, -16($fp)
    # goto L6
    j L6
L5:
    # t6 = total + i
    lw $t0, -16($fp)
    lw $t1, -8($fp)
    add $t0, $t0, $t1
    sw $t0, -64($fp)
    # total = t6
    sw $t0, -16($fp)
L6:
L4:
    # t7 = i + 1
    lw $t0, -8($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -72($fp)
    # i = t7
    sw $t0, -8($fp)
    # goto L1
    j L1
L2:
    # j = 10
    li $t0, 10
    sw $t0, -80($fp)
L7:
    # t8 = j >= 0
    lw $t0, -80($fp)
    li $t1, 0
    sge $t0, $t0, $t1
    sw $t0, -88($fp)
    # if_false t8 goto L8
    beq $t0, $zero, L8
L9:
    # goto L9
    j L9
L10:
    # t9 = j - 2
    lw $t0, -80($fp)
    li $t1, 2
    sub $t0, $t0, $t1
    sw $t0, -96($fp)
    # j = t9
    sw $t0, -80($fp)
    # goto L7
    j L7
L8:
    # bloqueInterno = 0
    li $t0, 0
    sw $t0, -104($fp)
    # return
    j f_main_ret
    # end_func
f_main_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra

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
