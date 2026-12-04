.data
.align 3
__flt_zero: .double 0.0
flt1: .double 0.15
flt2: .double 0.1
g_tasa: .double 0.0
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_calcularImpuesto: .asciiz "[ERROR DE EJECUCION] La funcion 'calcularImpuesto' termino sin retornar un valor"
__noret_main: .asciiz "[ERROR DE EJECUCION] La funcion 'main' termino sin retornar un valor"
str1: .asciiz "Total: con impuesto"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0
    move $fp, $sp
    # tasa = 0.15
    l.d $f0, flt1
    s.d $f0, g_tasa
    # call main, 0
    jal f_main
    addi $sp, $sp, 0
    # halt
    li $v0, 10
    syscall
    # func calcularImpuesto(monto):
f_calcularImpuesto:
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
    # t1 = monto * tasa
    l.d $f0, 16($fp)
    l.d $f2, g_tasa
    mul.d $f0, $f0, $f2
    s.d $f0, -8($fp)
    # return t1
    j f_calcularImpuesto_ret
    # end_func
    la $a0, __noret_calcularImpuesto
    j __error
f_calcularImpuesto_ret:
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
    addi $sp, $sp, -128
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # cantidad = 3
    li $t0, 3
    sw $t0, -8($fp)
    # t2 = (float) 25
    li $t0, 25
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -16($fp)
    # precio = t2
    s.d $f0, -24($fp)
    # t3 = (float) cantidad
    lw $t0, -8($fp)
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -32($fp)
    # t4 = precio * t3
    l.d $f0, -24($fp)
    l.d $f2, -32($fp)
    mul.d $f0, $f0, $f2
    s.d $f0, -40($fp)
    # total = t4
    s.d $f0, -48($fp)
    # mensaje = "Total: con impuesto"
    la $t0, str1
    sw $t0, -56($fp)
    # t5 = (float) 50
    li $t0, 50
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -64($fp)
    # t6 = total > t5
    l.d $f0, -48($fp)
    l.d $f2, -64($fp)
    c.lt.d $f2, $f0
    li $t0, 0
    bc1f __fcmp_1
    li $t0, 1
__fcmp_1:
    sw $t0, -72($fp)
    # if_false t6 goto L1
    beq $t0, $zero, L1
    # t7 = total * 0.1
    l.d $f0, -48($fp)
    l.d $f2, flt2
    mul.d $f0, $f0, $f2
    s.d $f0, -80($fp)
    # descuento = t7
    s.d $f0, -88($fp)
    # t8 = total - descuento
    l.d $f0, -48($fp)
    l.d $f2, -88($fp)
    sub.d $f0, $f0, $f2
    s.d $f0, -96($fp)
    # total = t8
    s.d $f0, -48($fp)
L1:
    # param total
    addi $sp, $sp, -8
    l.d $f0, -48($fp)
    s.d $f0, 0($sp)
    # t9 = call calcularImpuesto, 1
    jal f_calcularImpuesto
    addi $sp, $sp, 8
    s.d $f0, -104($fp)
    # t10 = total + t9
    l.d $f0, -48($fp)
    l.d $f2, -104($fp)
    add.d $f0, $f0, $f2
    s.d $f0, -120($fp)
    # total = t10
    s.d $f0, -48($fp)
    # param mensaje
    addi $sp, $sp, -8
    lw $t0, -56($fp)
    sw $t0, 0($sp)
    # param total
    addi $sp, $sp, -8
    l.d $f0, -48($fp)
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
    # return 0
    li $v0, 0
    j f_main_ret
    # end_func
    la $a0, __noret_main
    j __error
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
