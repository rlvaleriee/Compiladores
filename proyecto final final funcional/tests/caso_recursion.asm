.data
.align 3
__flt_zero: .double 0.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_factorial: .asciiz "[ERROR DE EJECUCION] La funcion 'factorial' termino sin retornar un valor"
str1: .asciiz "Factorial de"
str2: .asciiz "es"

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
    # t1 = n <= 1
    lw $t0, 16($fp)
    li $t1, 1
    sle $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t1 goto L1
    beq $t0, $zero, L1
    # return 1
    li $v0, 1
    j f_factorial_ret
L1:
    # t2 = n - 1
    lw $t0, 16($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -16($fp)
    # param t2
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # t3 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8
    sw $v0, -24($fp)
    # t4 = n * t3
    lw $t0, 16($fp)
    lw $t1, -24($fp)
    mul $t0, $t0, $t1
    sw $t0, -40($fp)
    # return t4
    lw $v0, -40($fp)
    j f_factorial_ret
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
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -48
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # i = 1
    li $t0, 1
    sw $t0, -8($fp)
L2:
    # t5 = i <= 5
    lw $t0, -8($fp)
    li $t1, 5
    sle $t0, $t0, $t1
    sw $t0, -16($fp)
    # if_false t5 goto L3
    beq $t0, $zero, L3
    # param i
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # t6 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8
    sw $v0, -24($fp)
    # param "Factorial de"
    addi $sp, $sp, -8
    la $t0, str1
    sw $t0, 0($sp)
    # param i
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # param "es"
    addi $sp, $sp, -8
    la $t0, str2
    sw $t0, 0($sp)
    # param t6
    addi $sp, $sp, -8
    lw $t0, -24($fp)
    sw $t0, 0($sp)
    # call imprimir, 4
    lw $a0, 24($sp)
    li $v0, 4
    syscall
    li $a0, 32
    li $v0, 11
    syscall
    lw $a0, 16($sp)
    li $v0, 1
    syscall
    li $a0, 32
    li $v0, 11
    syscall
    lw $a0, 8($sp)
    li $v0, 4
    syscall
    li $a0, 32
    li $v0, 11
    syscall
    lw $a0, 0($sp)
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 32
    # t7 = i + 1
    lw $t0, -8($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -48($fp)
    # i = t7
    sw $t0, -8($fp)
    # goto L2
    j L2
L3:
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
