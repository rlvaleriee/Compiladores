.data
.align 3
__flt_zero: .double 0.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_promedio: .asciiz "[ERROR DE EJECUCION] La funcion 'promedio' termino sin retornar un valor"
__noret_aprobado: .asciiz "[ERROR DE EJECUCION] La funcion 'aprobado' termino sin retornar un valor"
str1: .asciiz "Nota 1:"
str2: .asciiz "Nota 2:"
str3: .asciiz "Nota 3:"
str4: .asciiz "Promedio:"
str5: .asciiz "Estado: Aprobado"
str6: .asciiz "Estado: Reprobado"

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
    # func promedio(n1, n2, n3):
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
    # t1 = n1 + n2
    lw $t0, 32($fp)
    lw $t1, 24($fp)
    add $t0, $t0, $t1
    sw $t0, -8($fp)
    # t2 = t1 + n3
    lw $t1, 16($fp)
    add $t0, $t0, $t1
    sw $t0, -16($fp)
    # t3 = t2 / 3
    li $t1, 3
    beq $t1, $zero, __err_div
    div $t0, $t1
    mflo $t0
    sw $t0, -24($fp)
    # return t3
    lw $v0, -24($fp)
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
    # func aprobado(nota):
f_aprobado:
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
    # t4 = nota >= 6
    lw $t0, 16($fp)
    li $t1, 6
    sge $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t4 goto L1
    beq $t0, $zero, L1
    # return 1
    li $v0, 1
    j f_aprobado_ret
L1:
    # return 0
    li $v0, 0
    j f_aprobado_ret
    # end_func
    la $a0, __noret_aprobado
    j __error
f_aprobado_ret:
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
    addi $sp, $sp, -72
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # nota1 = 8
    li $t0, 8
    sw $t0, -8($fp)
    # nota2 = 9
    li $t0, 9
    sw $t0, -16($fp)
    # nota3 = 7
    li $t0, 7
    sw $t0, -24($fp)
    # param nota1
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # param nota2
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # param nota3
    addi $sp, $sp, -8
    lw $t0, -24($fp)
    sw $t0, 0($sp)
    # t5 = call promedio, 3
    jal f_promedio
    addi $sp, $sp, 24
    sw $v0, -32($fp)
    # prom = t5
    lw $t0, -32($fp)
    sw $t0, -48($fp)
    # param "Nota 1:"
    addi $sp, $sp, -8
    la $t0, str1
    sw $t0, 0($sp)
    # param nota1
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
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
    addi $sp, $sp, 16
    # param "Nota 2:"
    addi $sp, $sp, -8
    la $t0, str2
    sw $t0, 0($sp)
    # param nota2
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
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
    addi $sp, $sp, 16
    # param "Nota 3:"
    addi $sp, $sp, -8
    la $t0, str3
    sw $t0, 0($sp)
    # param nota3
    addi $sp, $sp, -8
    lw $t0, -24($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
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
    addi $sp, $sp, 16
    # param "Promedio:"
    addi $sp, $sp, -8
    la $t0, str4
    sw $t0, 0($sp)
    # param prom
    addi $sp, $sp, -8
    lw $t0, -48($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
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
    addi $sp, $sp, 16
    # param prom
    addi $sp, $sp, -8
    lw $t0, -48($fp)
    sw $t0, 0($sp)
    # t6 = call aprobado, 1
    jal f_aprobado
    addi $sp, $sp, 8
    sw $v0, -64($fp)
    # if_false t6 goto L2
    lw $t0, -64($fp)
    beq $t0, $zero, L2
    # param "Estado: Aprobado"
    addi $sp, $sp, -8
    la $t0, str5
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 8
    # goto L3
    j L3
L2:
    # param "Estado: Reprobado"
    addi $sp, $sp, -8
    la $t0, str6
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    addi $sp, $sp, 8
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
