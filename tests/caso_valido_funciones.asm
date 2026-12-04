.data
.align 3
__flt_zero: .double 0.0
flt1: .double 3.0
flt2: .double 1.5
flt3: .double 2.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_max: .asciiz "[ERROR DE EJECUCION] La funcion 'max' termino sin retornar un valor"
__noret_promedio: .asciiz "[ERROR DE EJECUCION] La funcion 'promedio' termino sin retornar un valor"
__noret_fib: .asciiz "[ERROR DE EJECUCION] La funcion 'fib' termino sin retornar un valor"
str1: .asciiz "Hola mundo"
g_saludo: .word 0

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0
    move $fp, $sp
    # saludo = "Hola mundo"
    la $t0, str1
    sw $t0, g_saludo
    # func max(a, b):
f_max:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -8
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t1 = a > b
    lw $t0, 24($fp)
    lw $t1, 16($fp)
    sgt $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t1 goto L1
    beq $t0, $zero, L1
    # return a
    lw $v0, 24($fp)
    j f_max_ret
L1:
    # return b
    lw $v0, 16($fp)
    j f_max_ret
    # end_func
    la $a0, __noret_max
    j __error
f_max_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func promedio(x, y, z):
f_promedio:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -24
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t2 = x + y
    l.d $f0, 32($fp)
    l.d $f2, 24($fp)
    add.d $f0, $f0, $f2
    s.d $f0, -8($fp)
    # t3 = t2 + z
    l.d $f2, 16($fp)
    add.d $f0, $f0, $f2
    s.d $f0, -16($fp)
    # t4 = t3 / 3.0
    l.d $f2, flt1
    l.d $f4, __flt_zero
    c.eq.d $f2, $f4
    bc1t __err_div
    div.d $f0, $f0, $f2
    s.d $f0, -24($fp)
    # return t4
    j f_promedio_ret
    # end_func
    la $a0, __noret_promedio
    j __error
f_promedio_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func fib(n):
f_fib:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -56
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t5 = n <= 1
    lw $t0, 16($fp)
    li $t1, 1
    sle $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t5 goto L2
    beq $t0, $zero, L2
    # return n
    lw $v0, 16($fp)
    j f_fib_ret
L2:
    # t6 = n - 1
    lw $t0, 16($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -16($fp)
    # param t6
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # t7 = call fib, 1
    jal f_fib
    addi $sp, $sp, 8
    sw $v0, -24($fp)
    # t8 = n - 2
    lw $t0, 16($fp)
    li $t1, 2
    sub $t0, $t0, $t1
    sw $t0, -40($fp)
    # param t8
    addi $sp, $sp, -8
    lw $t0, -40($fp)
    sw $t0, 0($sp)
    # t9 = call fib, 1
    jal f_fib
    addi $sp, $sp, 8
    sw $v0, -48($fp)
    # t10 = t7 + t9
    lw $t0, -24($fp)
    lw $t1, -48($fp)
    add $t0, $t0, $t1
    sw $t0, -56($fp)
    # return t10
    lw $v0, -56($fp)
    j f_fib_ret
    # end_func
    la $a0, __noret_fib
    j __error
f_fib_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func imprimirTodo():
f_imprimirTodo:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -80
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # param saludo
    addi $sp, $sp, -8
    lw $t0, g_saludo
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 8
    # param 5
    addi $sp, $sp, -8
    li $t0, 5
    sw $t0, 0($sp)
    # t11 = call fib, 1
    jal f_fib
    addi $sp, $sp, 8
    sw $v0, -16($fp)
    # param 3
    addi $sp, $sp, -8
    li $t0, 3
    sw $t0, 0($sp)
    # param 4
    addi $sp, $sp, -8
    li $t0, 4
    sw $t0, 0($sp)
    # t12 = call max, 2
    jal f_max
    addi $sp, $sp, 16
    sw $v0, -32($fp)
    # param t11
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # param t12
    addi $sp, $sp, -8
    lw $t0, -32($fp)
    sw $t0, 0($sp)
    # t13 = call max, 2
    jal f_max
    addi $sp, $sp, 16
    sw $v0, -48($fp)
    # param t13
    addi $sp, $sp, -8
    lw $t0, -48($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 8
    # param 1
    addi $sp, $sp, -8
    li $t0, 1
    sw $t0, 0($sp)
    # param 2
    addi $sp, $sp, -8
    li $t0, 2
    sw $t0, 0($sp)
    # t14 = call max, 2
    jal f_max
    addi $sp, $sp, 16
    sw $v0, -56($fp)
    # t15 = (float) t14
    lw $t0, -56($fp)
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -64($fp)
    # param 1.5
    addi $sp, $sp, -8
    l.d $f0, flt2
    s.d $f0, 0($sp)
    # param 2.0
    addi $sp, $sp, -8
    l.d $f0, flt3
    s.d $f0, 0($sp)
    # param t15
    addi $sp, $sp, -8
    l.d $f0, -64($fp)
    s.d $f0, 0($sp)
    # t16 = call promedio, 3
    jal f_promedio
    addi $sp, $sp, 24
    s.d $f0, -72($fp)
    # param t16
    addi $sp, $sp, -8
    l.d $f0, -72($fp)
    s.d $f0, 0($sp)
    # call imprimir, 1
    l.d $f12, 0($sp)
    li $v0, 3
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 8
    # end_func
f_imprimirTodo_ret:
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
