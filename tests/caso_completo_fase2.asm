.data
.align 3
__flt_zero: .double 0.0
flt1: .double 0.5
g_t1: .double 0.0
g_tasa: .double 0.0
g_total: .double 0.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_factorial: .asciiz "[ERROR DE EJECUCION] La funcion 'factorial' termino sin retornar un valor"
__noret_sumaPares: .asciiz "[ERROR DE EJECUCION] La funcion 'sumaPares' termino sin retornar un valor"
str1: .asciiz "Resultado: "
g_limite: .word 0
g_mensaje: .word 0

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0
    move $fp, $sp
    # limite = 10
    li $t0, 10
    sw $t0, g_limite
    # tasa = 0.5
    l.d $f0, flt1
    s.d $f0, g_tasa
    # t1 = (float) 0
    li $t0, 0
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, g_t1
    # total = t1
    s.d $f0, g_total
    # mensaje = "Resultado: "
    la $t0, str1
    sw $t0, g_mensaje
    # call main, 0
    jal f_main
    addi $sp, $sp, 0
    # halt
    li $v0, 10
    syscall
    # func factorial(n):
f_factorial:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -40
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t2 = n <= 1
    lw $t0, 16($fp)
    li $t1, 1
    sle $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t2 goto L1
    beq $t0, $zero, L1
    # return 1
    li $v0, 1
    j f_factorial_ret
    # goto L2
    j L2
L1:
    # t3 = n - 1
    lw $t0, 16($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -16($fp)
    # param t3
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # t4 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8
    sw $v0, -24($fp)
    # t5 = n * t4
    lw $t0, 16($fp)
    lw $t1, -24($fp)
    mul $t0, $t0, $t1
    sw $t0, -40($fp)
    # return t5
    lw $v0, -40($fp)
    j f_factorial_ret
L2:
    # end_func
    la $a0, __noret_factorial
    j __error
f_factorial_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func sumaPares(max):
f_sumaPares:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -72
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # suma = 0
    li $t0, 0
    sw $t0, -8($fp)
    # i = 0
    li $t0, 0
    sw $t0, -16($fp)
    # i = 0
    li $t0, 0
    sw $t0, -16($fp)
L3:
    # t6 = i <= max
    lw $t0, -16($fp)
    lw $t1, 16($fp)
    sle $t0, $t0, $t1
    sw $t0, -24($fp)
    # if_false t6 goto L4
    beq $t0, $zero, L4
    # t7 = i / 2
    lw $t0, -16($fp)
    li $t1, 2
    beq $t1, $zero, __err_div
    div $t0, $t1
    mflo $t0
    sw $t0, -32($fp)
    # t8 = t7 * 2
    li $t1, 2
    mul $t0, $t0, $t1
    sw $t0, -40($fp)
    # t9 = i - t8
    lw $t0, -16($fp)
    lw $t1, -40($fp)
    sub $t0, $t0, $t1
    sw $t0, -48($fp)
    # t10 = t9 == 0
    li $t1, 0
    seq $t0, $t0, $t1
    sw $t0, -56($fp)
    # if_false t10 goto L5
    beq $t0, $zero, L5
    # t11 = suma + i
    lw $t0, -8($fp)
    lw $t1, -16($fp)
    add $t0, $t0, $t1
    sw $t0, -64($fp)
    # suma = t11
    sw $t0, -8($fp)
L5:
    # t12 = i + 1
    lw $t0, -16($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -72($fp)
    # i = t12
    sw $t0, -16($fp)
    # goto L3
    j L3
L4:
    # return suma
    lw $v0, -8($fp)
    j f_sumaPares_ret
    # end_func
    la $a0, __noret_sumaPares
    j __error
f_sumaPares_ret:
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
    addi $sp, $sp, -136
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # param 5
    addi $sp, $sp, -8
    li $t0, 5
    sw $t0, 0($sp)
    # t13 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8
    sw $v0, -8($fp)
    # x = t13
    lw $t0, -8($fp)
    sw $t0, -24($fp)
    # param limite
    addi $sp, $sp, -8
    lw $t0, g_limite
    sw $t0, 0($sp)
    # t14 = call sumaPares, 1
    jal f_sumaPares
    addi $sp, $sp, 8
    sw $v0, -32($fp)
    # y = t14
    lw $t0, -32($fp)
    sw $t0, -48($fp)
    # t15 = x + y
    lw $t0, -24($fp)
    lw $t1, -48($fp)
    add $t0, $t0, $t1
    sw $t0, -56($fp)
    # t16 = (float) t15
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -64($fp)
    # t17 = t16 * tasa
    l.d $f2, g_tasa
    mul.d $f0, $f0, $f2
    s.d $f0, -72($fp)
    # t18 = (float) -1
    li $t0, -1
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -80($fp)
    # t19 = t17 - t18
    l.d $f0, -72($fp)
    l.d $f2, -80($fp)
    sub.d $f0, $f0, $f2
    s.d $f0, -88($fp)
    # total = t19
    s.d $f0, g_total
L6:
    # t20 = x != 0
    lw $t0, -24($fp)
    li $t1, 0
    sne $t0, $t0, $t1
    sw $t0, -96($fp)
    # if_false t20 goto L7
    beq $t0, $zero, L7
    # t21 = x - 1
    lw $t0, -24($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -104($fp)
    # x = t21
    sw $t0, -24($fp)
    # goto L6
    j L6
L7:
    # k = 0
    li $t0, 0
    sw $t0, -112($fp)
L8:
    # t22 = k < 3
    lw $t0, -112($fp)
    li $t1, 3
    slt $t0, $t0, $t1
    sw $t0, -120($fp)
    # if_false t22 goto L9
    beq $t0, $zero, L9
    # t23 = k + 1
    lw $t0, -112($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -128($fp)
    # k = t23
    sw $t0, -112($fp)
    # goto L8
    j L8
L9:
    # param mensaje
    addi $sp, $sp, -8
    lw $t0, g_mensaje
    sw $t0, 0($sp)
    # param total
    addi $sp, $sp, -8
    l.d $f0, g_total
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
