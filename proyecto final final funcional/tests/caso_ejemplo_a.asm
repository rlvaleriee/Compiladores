.data
.align 3
__flt_zero: .double 0.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_area: .asciiz "[ERROR DE EJECUCION] La funcion 'area' termino sin retornar un valor"
str1: .asciiz "grande"
str2: .asciiz "pequena"
g_limite: .word 0

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0
    move $fp, $sp
    # limite = 4
    li $t0, 4
    sw $t0, g_limite
    # call main, 0
    jal f_main
    addi $sp, $sp, 0
    # halt
    li $v0, 10
    syscall
    # func area(base, altura):
f_area:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -32
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t1 = (float) altura
    lw $t0, 16($fp)
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -8($fp)
    # t2 = base * t1
    l.d $f0, 24($fp)
    l.d $f2, -8($fp)
    mul.d $f0, $f0, $f2
    s.d $f0, -16($fp)
    # t3 = (float) 2
    li $t0, 2
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -24($fp)
    # t4 = t2 / t3
    l.d $f0, -16($fp)
    l.d $f2, -24($fp)
    l.d $f4, __flt_zero
    c.eq.d $f2, $f4
    bc1t __err_div
    div.d $f0, $f0, $f2
    s.d $f0, -32($fp)
    # return t4
    j f_area_ret
    # end_func
    la $a0, __noret_area
    j __error
f_area_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -96
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # i = 0
    li $t0, 0
    sw $t0, -8($fp)
    # t5 = (float) 0
    li $t0, 0
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -16($fp)
    # suma = t5
    s.d $f0, -24($fp)
L1:
    # t6 = i < limite
    lw $t0, -8($fp)
    lw $t1, g_limite
    slt $t0, $t0, $t1
    sw $t0, -32($fp)
    # if_false t6 goto L2
    beq $t0, $zero, L2
    # t7 = (float) i
    lw $t0, -8($fp)
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -40($fp)
    # param t7
    addi $sp, $sp, -8
    l.d $f0, -40($fp)
    s.d $f0, 0($sp)
    # param 4
    addi $sp, $sp, -8
    li $t0, 4
    sw $t0, 0($sp)
    # t8 = call area, 2
    jal f_area
    addi $sp, $sp, 16
    s.d $f0, -48($fp)
    # t9 = suma + t8
    l.d $f0, -24($fp)
    l.d $f2, -48($fp)
    add.d $f0, $f0, $f2
    s.d $f0, -64($fp)
    # suma = t9
    s.d $f0, -24($fp)
    # t10 = i + 1
    lw $t0, -8($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -72($fp)
    # i = t10
    sw $t0, -8($fp)
    # goto L1
    j L1
L2:
    # t11 = (float) 10
    li $t0, 10
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -80($fp)
    # t12 = suma > t11
    l.d $f0, -24($fp)
    l.d $f2, -80($fp)
    c.lt.d $f2, $f0
    li $t0, 0
    bc1f __fcmp_1
    li $t0, 1
__fcmp_1:
    sw $t0, -88($fp)
    # if_false t12 goto L3
    beq $t0, $zero, L3
    # param "grande"
    addi $sp, $sp, -8
    la $t0, str1
    sw $t0, 0($sp)
    # param suma
    addi $sp, $sp, -8
    l.d $f0, -24($fp)
    s.d $f0, 0($sp)
    # call imprimir, 2
    lw $a0, 8($sp)
    li $v0, 4
    syscall
    li $a0, 32
    li $v0, 11
    syscall
    l.d $f12, 0($sp)
    li $v0, 3
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 16
    # goto L4
    j L4
L3:
    # param "pequena"
    addi $sp, $sp, -8
    la $t0, str2
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 8
L4:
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
