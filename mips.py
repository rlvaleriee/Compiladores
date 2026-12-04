"""
MODULO: mips.py
PROYECTO FINAL: COMPILADORES - FASE 4 (PARTE B)
Generador de Codigo Objeto Ensamblador MIPS32 ejecutable en MARS 4.5.
Traduce los cuadruplos de tres direcciones a instrucciones MIPS,
con soporte completo para int, float (double precision $f), string
(__concat, __strequal), deteccion de errores en ejecucion y optimizacion mirilla.
"""

import re


class MIPSGenerator:
    """
    Genera codigo ensamblador MIPS32 a partir de los cuadruplos de codigo intermedio.
    Soporta enteros, flotantes (double), cadenas, funciones con recursion,
    deteccion de errores de ejecucion y optimizacion mirilla (peephole).
    """

    def __init__(self, quads, function_info=None, global_vars=None):
        self.quads = quads
        self.function_info = function_info or {}
        self.global_vars = set(global_vars or [])

        # Strings literales y constantes float para la seccion .data
        self.strings = {}   # texto -> etiqueta (str1, str2, ...)
        self.string_count = 0
        self.floats = {}    # valor float -> etiqueta (flt1, flt2, ...)
        self.float_count = 0

        # Mapeo de variables/temporales a offsets respecto a $fp por funcion
        self.var_offsets = {}
        self.frame_sizes = {}

        # Tipos conocidos: globales y por funcion
        self.global_types = {}
        self.var_types = {}

        # Etiquetas internas para comparaciones float
        self.cmp_label_count = 0

        self.current_func = None

    # ------------------------------------------------------------------
    # Utilidades de constantes y tipos
    # ------------------------------------------------------------------

    @staticmethod
    def _is_int_const(op):
        return isinstance(op, int) and not isinstance(op, bool) or (
            isinstance(op, str) and op.lstrip('-').isdigit()
        )

    @staticmethod
    def _is_float_const(op):
        if isinstance(op, float):
            return True
        if isinstance(op, str):
            s = op.lstrip('-')
            parts = s.split('.')
            return len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit()
        return False

    @staticmethod
    def _is_string_const(op):
        return isinstance(op, str) and len(op) >= 2 and op.startswith('"') and op.endswith('"')

    def _get_or_create_string(self, text):
        """Retorna la etiqueta de una cadena en .data, creandola si no existe."""
        clean_text = text
        if clean_text.startswith('"') and clean_text.endswith('"'):
            clean_text = clean_text[1:-1]

        if clean_text not in self.strings:
            self.string_count += 1
            lbl = f"str{self.string_count}"
            self.strings[clean_text] = lbl
        return self.strings[clean_text]

    def _get_or_create_float(self, val):
        """Retorna la etiqueta de una constante double en .data, creandola si no existe."""
        fval = float(val)
        key = repr(fval)
        if key not in self.floats:
            self.float_count += 1
            lbl = f"flt{self.float_count}"
            self.floats[key] = lbl
        return self.floats[key]

    def _new_cmp_label(self):
        self.cmp_label_count += 1
        return f"__fcmp_{self.cmp_label_count}"

    def _get_operand_type(self, op):
        """Determina el tipo ('int', 'float', 'string') de un operando o variable."""
        if op is None:
            return 'int'
        if self._is_float_const(op):
            return 'float'
        if self._is_int_const(op):
            return 'int'
        if self._is_string_const(op):
            return 'string'
        if self.current_func and op in self.var_types.get(self.current_func, {}):
            return self.var_types[self.current_func][op]
        if op in self.global_types:
            return self.global_types[op]
        return 'int'

    # ------------------------------------------------------------------
    # Analisis de variables, tipos y offsets
    # ------------------------------------------------------------------

    def _analyze_variables(self):
        """
        Calcula los offsets de memoria para cada funcion:
        - Parametros: $fp + 16 + 8*(n - 1 - k)
        - Locales y temporales: $fp - 8*(i + 1)
        Tambien recolecta variables globales, constantes float/string y tipos.
        """
        curr_fn = None
        fn_params = {}
        fn_locals = {}

        # Inicializar tipos conocidos desde function_info
        for fn, info in self.function_info.items():
            self.var_types[fn] = dict(info.get('types', {}))

        for q in self.quads:
            if q.op == 'func':
                curr_fn = q.arg1
                params_str = q.arg2 or ""
                params_list = [p.strip() for p in params_str.split(',') if p.strip()]
                fn_params[curr_fn] = params_list
                fn_locals[curr_fn] = []
                if curr_fn not in self.var_types:
                    self.var_types[curr_fn] = {}
            elif q.op == 'end_func':
                curr_fn = None
            else:
                if curr_fn:
                    for name in (q.result, q.arg1, q.arg2):
                        if name is not None and isinstance(name, str):
                            is_label = name.startswith('L') and name[1:].isdigit()
                            if (not self._is_string_const(name)
                                    and not is_label
                                    and not self._is_int_const(name)
                                    and not self._is_float_const(name)):
                                if name not in fn_params[curr_fn] and name not in fn_locals[curr_fn]:
                                    if name not in self.global_vars:
                                        fn_locals[curr_fn].append(name)
                else:
                    # Variable global
                    if q.result and isinstance(q.result, str) and not self._is_string_const(q.result):
                        self.global_vars.add(q.result)
                        if q.op == 'itof':
                            self.global_types[q.result] = 'float'
                        elif q.op == '=':
                            if self._is_float_const(q.arg1):
                                self.global_types[q.result] = 'float'
                            elif self._is_string_const(q.arg1):
                                self.global_types[q.result] = 'string'
                            elif q.arg1 in self.global_types:
                                self.global_types[q.result] = self.global_types[q.arg1]

                # Inferir tipos de temporales/variables dentro de funcion si faltan
                if curr_fn:
                    types_map = self.var_types[curr_fn]
                    if q.op == 'itof' and q.result:
                        types_map.setdefault(q.result, 'float')
                    elif q.op == '=' and q.result and q.result not in types_map:
                        if self._is_float_const(q.arg1):
                            types_map[q.result] = 'float'
                        elif self._is_string_const(q.arg1):
                            types_map[q.result] = 'string'

            # Detectar cadenas y constantes flotantes para .data
            for val in (q.arg1, q.arg2, q.result):
                if self._is_string_const(val):
                    self._get_or_create_string(val)
                elif self._is_float_const(val):
                    self._get_or_create_float(val)

        # Asignar offsets (8 bytes por slot para soportar tanto int como double)
        for fn, params in fn_params.items():
            offsets = {}
            n_params = len(params)
            for k, p_name in enumerate(params):
                offsets[p_name] = 16 + 8 * (n_params - 1 - k)

            locals_list = fn_locals.get(fn, [])
            for i, loc_name in enumerate(locals_list):
                offsets[loc_name] = -8 * (i + 1)

            self.var_offsets[fn] = offsets
            self.frame_sizes[fn] = 8 * max(len(locals_list), 1)

    # ------------------------------------------------------------------
    # Carga y almacenamiento de operandos (int/string y float)
    # ------------------------------------------------------------------

    def _load_operand(self, op, reg="$t0"):
        """Carga un operando entero o puntero a string en un registro de proposito general."""
        lines = []
        if op is None:
            return lines

        if self._is_int_const(op):
            lines.append(f"    li {reg}, {op}")
        elif self._is_string_const(op):
            str_lbl = self._get_or_create_string(op)
            lines.append(f"    la {reg}, {str_lbl}")
        elif op in self.global_vars:
            safe_name = op.replace('.', '_')
            lines.append(f"    lw {reg}, g_{safe_name}")
        elif self.current_func and op in self.var_offsets.get(self.current_func, {}):
            offset = self.var_offsets[self.current_func][op]
            lines.append(f"    lw {reg}, {offset}($fp)")
        else:
            lines.append(f"    lw {reg}, {op}")

        return lines

    def _store_result(self, res, reg="$t0"):
        """Guarda un registro de proposito general en el destino."""
        lines = []
        if res is None:
            return lines

        if res in self.global_vars:
            safe_name = res.replace('.', '_')
            lines.append(f"    sw {reg}, g_{safe_name}")
        elif self.current_func and res in self.var_offsets.get(self.current_func, {}):
            offset = self.var_offsets[self.current_func][res]
            lines.append(f"    sw {reg}, {offset}($fp)")
        else:
            lines.append(f"    sw {reg}, {res}")

        return lines

    def _load_float(self, op, freg="$f0"):
        """Carga un operando double-precision en un registro de punto flotante ($fN)."""
        lines = []
        if op is None:
            return lines

        if self._is_float_const(op):
            flt_lbl = self._get_or_create_float(op)
            lines.append(f"    l.d {freg}, {flt_lbl}")
        elif self._is_int_const(op):
            flt_lbl = self._get_or_create_float(float(op))
            lines.append(f"    l.d {freg}, {flt_lbl}")
        elif op in self.global_vars:
            safe_name = op.replace('.', '_')
            lines.append(f"    l.d {freg}, g_{safe_name}")
        elif self.current_func and op in self.var_offsets.get(self.current_func, {}):
            offset = self.var_offsets[self.current_func][op]
            lines.append(f"    l.d {freg}, {offset}($fp)")
        else:
            lines.append(f"    l.d {freg}, {op}")

        return lines

    def _store_float(self, res, freg="$f0"):
        """Guarda un registro de punto flotante ($fN) en el destino."""
        lines = []
        if res is None:
            return lines

        if res in self.global_vars:
            safe_name = res.replace('.', '_')
            lines.append(f"    s.d {freg}, g_{safe_name}")
        elif self.current_func and res in self.var_offsets.get(self.current_func, {}):
            offset = self.var_offsets[self.current_func][res]
            lines.append(f"    s.d {freg}, {offset}($fp)")
        else:
            lines.append(f"    s.d {freg}, {res}")

        return lines

    # ------------------------------------------------------------------
    # Optimizacion mirilla (Peephole)
    # ------------------------------------------------------------------

    @staticmethod
    def _peephole_optimize(lines):
        """
        Elimina pares redundantes sw/lw (y s.d/l.d) consecutivos sobre el mismo
        registro y la misma direccion de memoria sin etiquetas o saltos intermedios.
        """
        store_re = re.compile(r'^\s+(sw|s\.d)\s+(\$[a-z0-9]+),\s+(.+)$')
        load_re = re.compile(r'^\s+(lw|l\.d)\s+(\$[a-z0-9]+),\s+(.+)$')

        optimized = []
        i = 0
        while i < len(lines):
            line = lines[i]
            optimized.append(line)

            m_store = store_re.match(line)
            if m_store:
                s_op, s_reg, s_addr = m_store.groups()
                # Buscar la siguiente linea que no sea comentario (#) ni vacia
                j = i + 1
                skipped = []
                while j < len(lines) and (lines[j].strip() == "" or lines[j].lstrip().startswith("#")):
                    skipped.append(lines[j])
                    j += 1

                if j < len(lines):
                    m_load = load_re.match(lines[j])
                    expected_load = 'lw' if s_op == 'sw' else 'l.d'
                    if m_load and m_load.groups() == (expected_load, s_reg, s_addr):
                        # Mantener comentarios intermedios y omitir el lw/l.d redundante
                        optimized.extend(skipped)
                        i = j + 1
                        continue
            i += 1

        return optimized

    # ------------------------------------------------------------------
    # Generacion de codigo MIPS
    # ------------------------------------------------------------------

    def generate(self):
        """
        Genera el programa MIPS32 completo.
        Retorna la cadena de texto del archivo ensamblador .asm.
        """
        self._analyze_variables()

        # Construir seccion .data
        data = [
            ".data",
            ".align 3",
            "__flt_zero: .double 0.0"
        ]

        # Constantes double (alineadas a 8 bytes)
        for val_str, lbl in self.floats.items():
            data.append(f"{lbl}: .double {val_str}")

        # Variables globales float (alineadas a 8 bytes)
        for gvar in sorted(self.global_vars):
            if self.global_types.get(gvar) == 'float':
                safe_name = gvar.replace('.', '_')
                data.append(f"g_{safe_name}: .double 0.0")

        data.extend([
            ".align 2",
            "__depth: .word 0",
            '__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"',
            '__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"'
        ])

        # Mensajes de no-return para funciones que no son void
        for fn_name, info in self.function_info.items():
            if info.get('return_type', 'void') != 'void':
                msg = f'"[ERROR DE EJECUCION] La funcion \'{fn_name}\' termino sin retornar un valor"'
                data.append(f"__noret_{fn_name}: .asciiz {msg}")

        # Cadenas de texto
        for text_val, lbl in self.strings.items():
            data.append(f'{lbl}: .asciiz "{text_val}"')

        # Variables globales int / string
        for gvar in sorted(self.global_vars):
            if self.global_types.get(gvar) != 'float':
                safe_name = gvar.replace('.', '_')
                data.append(f"g_{safe_name}: .word 0")

        # Construir seccion .text
        text = [
            "",
            ".text",
            ".globl main",
            "main:",
            "    li $t0, -8",
            "    and $sp, $sp, $t0",
            "    move $fp, $sp"
        ]

        param_types = []  # Pila de tipos ('str', 'float', 'int') para imprimir

        for q in self.quads:
            comment = f"    # {q.to_instruction_string()}"

            # Saltos y etiquetas
            if q.op == 'label':
                text.append(f"{q.result}:")
                continue

            elif q.op == 'goto':
                text.append(comment)
                text.append(f"    j {q.result}")
                continue

            elif q.op == 'if_false':
                text.append(comment)
                if self._get_operand_type(q.arg1) == 'float':
                    text.extend(self._load_float(q.arg1, "$f0"))
                    text.append("    l.d $f2, __flt_zero")
                    text.append("    c.eq.d $f0, $f2")
                    text.append(f"    bc1t {q.result}")
                else:
                    text.extend(self._load_operand(q.arg1, "$t0"))
                    text.append(f"    beq $t0, $zero, {q.result}")
                continue

            # Definicion de funciones
            elif q.op == 'func':
                self.current_func = q.arg1
                text.append(comment)
                text.append(f"f_{self.current_func}:")
                frame_bytes = self.frame_sizes.get(self.current_func, 16)
                text.append("    addi $sp, $sp, -16")
                text.append("    sw $ra, 8($sp)")
                text.append("    sw $fp, 0($sp)")
                text.append("    move $fp, $sp")
                text.append(f"    addi $sp, $sp, -{frame_bytes}")
                text.append("    lw $t0, __depth")
                text.append("    addi $t0, $t0, 1")
                text.append("    sw $t0, __depth")
                text.append("    li $t1, 1000")
                text.append("    bgt $t0, $t1, __err_stack")
                continue

            elif q.op == 'end_func':
                fn_name = self.current_func
                text.append(comment)
                is_void = True
                if fn_name in self.function_info:
                    is_void = (self.function_info[fn_name].get('return_type', 'void') == 'void')

                if not is_void:
                    text.append(f"    la $a0, __noret_{fn_name}")
                    text.append("    j __error")

                text.append(f"f_{fn_name}_ret:")
                text.append("    lw $t0, __depth")
                text.append("    addi $t0, $t0, -1")
                text.append("    sw $t0, __depth")
                text.append("    move $sp, $fp")
                text.append("    lw $fp, 0($sp)")
                text.append("    lw $ra, 8($sp)")
                text.append("    addi $sp, $sp, 16")
                text.append("    jr $ra")
                self.current_func = None
                continue

            elif q.op == 'halt':
                text.append(comment)
                text.append("    li $v0, 10")
                text.append("    syscall")
                continue

            elif q.op == 'return':
                text.append(comment)
                if q.arg1 is not None:
                    ret_type = 'int'
                    if self.current_func in self.function_info:
                        ret_type = self.function_info[self.current_func].get('return_type', 'int')
                    if ret_type == 'float' or self._get_operand_type(q.arg1) == 'float':
                        text.extend(self._load_float(q.arg1, "$f0"))
                    else:
                        text.extend(self._load_operand(q.arg1, "$v0"))
                if self.current_func:
                    text.append(f"    j f_{self.current_func}_ret")
                continue

            # Paso de parametros
            elif q.op == 'param':
                text.append(comment)
                arg_t = self._get_operand_type(q.arg1)
                if arg_t == 'string':
                    param_types.append('str')
                    text.append("    addi $sp, $sp, -8")
                    text.extend(self._load_operand(q.arg1, "$t0"))
                    text.append("    sw $t0, 0($sp)")
                elif arg_t == 'float':
                    param_types.append('float')
                    text.append("    addi $sp, $sp, -8")
                    text.extend(self._load_float(q.arg1, "$f0"))
                    text.append("    s.d $f0, 0($sp)")
                else:
                    param_types.append('int')
                    text.append("    addi $sp, $sp, -8")
                    text.extend(self._load_operand(q.arg1, "$t0"))
                    text.append("    sw $t0, 0($sp)")
                continue

            # Llamadas a funciones
            elif q.op == 'call':
                func_name = q.arg1
                n_args = int(q.arg2)
                text.append(comment)

                if func_name == 'imprimir':
                    call_types = []
                    for _ in range(n_args):
                        call_types.insert(0, param_types.pop() if param_types else 'int')

                    for k in range(n_args):
                        offset = 8 * (n_args - 1 - k)
                        arg_t = call_types[k]
                        if arg_t == 'str':
                            text.append(f"    lw $a0, {offset}($sp)")
                            text.append("    li $v0, 4")
                        elif arg_t == 'float':
                            text.append(f"    l.d $f12, {offset}($sp)")
                            text.append("    li $v0, 3")
                        else:
                            text.append(f"    lw $a0, {offset}($sp)")
                            text.append("    li $v0, 1")
                        text.append("    syscall")

                        if k < n_args - 1:
                            text.append("    li $a0, 32")
                            text.append("    li $v0, 11")
                            text.append("    syscall")

                    text.append("    li $a0, 10")
                    text.append("    li $v0, 11")
                    text.append("    syscall")
                    text.append(f"    addi $sp, $sp, {8 * n_args}")

                else:
                    for _ in range(n_args):
                        if param_types:
                            param_types.pop()

                    text.append(f"    jal f_{func_name}")
                    text.append(f"    addi $sp, $sp, {8 * n_args}")

                    if q.result:
                        ret_type = self.function_info.get(func_name, {}).get('return_type', 'int')
                        if ret_type == 'float' or self._get_operand_type(q.result) == 'float':
                            text.extend(self._store_float(q.result, "$f0"))
                        else:
                            text.extend(self._store_result(q.result, "$v0"))

                continue

            # Copia / Asignacion (=)
            elif q.op == '=':
                text.append(comment)
                if self._get_operand_type(q.result) == 'float':
                    text.extend(self._load_float(q.arg1, "$f0"))
                    text.extend(self._store_float(q.result, "$f0"))
                else:
                    text.extend(self._load_operand(q.arg1, "$t0"))
                    text.extend(self._store_result(q.result, "$t0"))
                continue

            # Menos unario (neg)
            elif q.op == 'neg':
                text.append(comment)
                if self._get_operand_type(q.result) == 'float' or self._get_operand_type(q.arg1) == 'float':
                    text.extend(self._load_float(q.arg1, "$f0"))
                    text.append("    neg.d $f0, $f0")
                    text.extend(self._store_float(q.result, "$f0"))
                else:
                    text.extend(self._load_operand(q.arg1, "$t0"))
                    text.append("    neg $t0, $t0")
                    text.extend(self._store_result(q.result, "$t0"))
                continue

            # Conversion itof (int -> double)
            elif q.op == 'itof':
                text.append(comment)
                text.extend(self._load_operand(q.arg1, "$t0"))
                text.append("    mtc1 $t0, $f0")
                text.append("    cvt.d.w $f0, $f0")
                text.extend(self._store_float(q.result, "$f0"))
                continue

            # Operaciones Aritmeticas (+, -, *, /)
            elif q.op in ('+', '-', '*', '/'):
                text.append(comment)
                t1 = self._get_operand_type(q.arg1)
                t2 = self._get_operand_type(q.arg2)

                if q.op == '+' and (t1 == 'string' or t2 == 'string'):
                    text.extend(self._load_operand(q.arg1, "$a0"))
                    text.extend(self._load_operand(q.arg2, "$a1"))
                    text.append("    jal __concat")
                    text.extend(self._store_result(q.result, "$v0"))
                elif t1 == 'float' or t2 == 'float' or self._get_operand_type(q.result) == 'float':
                    text.extend(self._load_float(q.arg1, "$f0"))
                    text.extend(self._load_float(q.arg2, "$f2"))
                    if q.op == '+':
                        text.append("    add.d $f0, $f0, $f2")
                    elif q.op == '-':
                        text.append("    sub.d $f0, $f0, $f2")
                    elif q.op == '*':
                        text.append("    mul.d $f0, $f0, $f2")
                    elif q.op == '/':
                        text.append("    l.d $f4, __flt_zero")
                        text.append("    c.eq.d $f2, $f4")
                        text.append("    bc1t __err_div")
                        text.append("    div.d $f0, $f0, $f2")
                    text.extend(self._store_float(q.result, "$f0"))
                else:
                    text.extend(self._load_operand(q.arg1, "$t0"))
                    text.extend(self._load_operand(q.arg2, "$t1"))
                    if q.op == '+':
                        text.append("    add $t0, $t0, $t1")
                    elif q.op == '-':
                        text.append("    sub $t0, $t0, $t1")
                    elif q.op == '*':
                        text.append("    mul $t0, $t0, $t1")
                    elif q.op == '/':
                        text.append("    beq $t1, $zero, __err_div")
                        text.append("    div $t0, $t1")
                        text.append("    mflo $t0")
                    text.extend(self._store_result(q.result, "$t0"))
                continue

            # Operaciones Relacionales y de Igualdad (<, >, <=, >=, ==, !=)
            elif q.op in ('<', '>', '<=', '>=', '==', '!='):
                text.append(comment)
                t1 = self._get_operand_type(q.arg1)
                t2 = self._get_operand_type(q.arg2)

                if q.op in ('==', '!=') and (t1 == 'string' or t2 == 'string'):
                    text.extend(self._load_operand(q.arg1, "$a0"))
                    text.extend(self._load_operand(q.arg2, "$a1"))
                    text.append("    jal __strequal")
                    if q.op == '!=':
                        text.append("    xori $v0, $v0, 1")
                    text.extend(self._store_result(q.result, "$v0"))
                elif t1 == 'float' or t2 == 'float':
                    text.extend(self._load_float(q.arg1, "$f0"))
                    text.extend(self._load_float(q.arg2, "$f2"))
                    lbl_end = self._new_cmp_label()
                    if q.op == '<':
                        text.append("    c.lt.d $f0, $f2")
                    elif q.op == '<=':
                        text.append("    c.le.d $f0, $f2")
                    elif q.op == '>':
                        text.append("    c.lt.d $f2, $f0")
                    elif q.op == '>=':
                        text.append("    c.le.d $f2, $f0")
                    elif q.op in ('==', '!='):
                        text.append("    c.eq.d $f0, $f2")

                    if q.op == '!=':
                        text.append("    li $t0, 1")
                        text.append(f"    bc1f {lbl_end}")
                        text.append("    li $t0, 0")
                    else:
                        text.append("    li $t0, 0")
                        text.append(f"    bc1f {lbl_end}")
                        text.append("    li $t0, 1")
                    text.append(f"{lbl_end}:")
                    text.extend(self._store_result(q.result, "$t0"))
                else:
                    text.extend(self._load_operand(q.arg1, "$t0"))
                    text.extend(self._load_operand(q.arg2, "$t1"))
                    if q.op == '<':
                        text.append("    slt $t0, $t0, $t1")
                    elif q.op == '>':
                        text.append("    sgt $t0, $t0, $t1")
                    elif q.op == '<=':
                        text.append("    sle $t0, $t0, $t1")
                    elif q.op == '>=':
                        text.append("    sge $t0, $t0, $t1")
                    elif q.op == '==':
                        text.append("    seq $t0, $t0, $t1")
                    elif q.op == '!=':
                        text.append("    sne $t0, $t0, $t1")
                    text.extend(self._store_result(q.result, "$t0"))
                continue

        # Rutinas de soporte para strings y errores de ejecucion al final
        text.extend([
            "",
            "# -------------------------------------------------------------",
            "# Rutinas de soporte (strings y errores de ejecucion)",
            "# -------------------------------------------------------------",
            "__concat:",
            "    move $t0, $a0",
            "    li $t2, 0",
            "__concat_len1:",
            "    lb $t3, 0($t0)",
            "    beq $t3, $zero, __concat_len2_init",
            "    addi $t0, $t0, 1",
            "    addi $t2, $t2, 1",
            "    j __concat_len1",
            "__concat_len2_init:",
            "    move $t1, $a1",
            "__concat_len2:",
            "    lb $t3, 0($t1)",
            "    beq $t3, $zero, __concat_alloc",
            "    addi $t1, $t1, 1",
            "    addi $t2, $t2, 1",
            "    j __concat_len2",
            "__concat_alloc:",
            "    addi $t2, $t2, 1",
            "    move $t5, $a0",
            "    move $a0, $t2",
            "    li $v0, 9",
            "    syscall",
            "    move $t4, $v0",
            "    move $t0, $t5",
            "__concat_cp1:",
            "    lb $t3, 0($t0)",
            "    beq $t3, $zero, __concat_cp2",
            "    sb $t3, 0($t4)",
            "    addi $t0, $t0, 1",
            "    addi $t4, $t4, 1",
            "    j __concat_cp1",
            "__concat_cp2:",
            "    lb $t3, 0($a1)",
            "    sb $t3, 0($t4)",
            "    beq $t3, $zero, __concat_done",
            "    addi $a1, $a1, 1",
            "    addi $t4, $t4, 1",
            "    j __concat_cp2",
            "__concat_done:",
            "    jr $ra",
            "",
            "__strequal:",
            "    lb $t0, 0($a0)",
            "    lb $t1, 0($a1)",
            "    bne $t0, $t1, __strequal_false",
            "    beq $t0, $zero, __strequal_true",
            "    addi $a0, $a0, 1",
            "    addi $a1, $a1, 1",
            "    j __strequal",
            "__strequal_true:",
            "    li $v0, 1",
            "    jr $ra",
            "__strequal_false:",
            "    li $v0, 0",
            "    jr $ra",
            "",
            "__err_div:",
            "    la $a0, __err_div_msg",
            "    j __error",
            "",
            "__err_stack:",
            "    la $a0, __err_stack_msg",
            "    j __error",
            "",
            "__error:",
            "    li $v0, 4",
            "    syscall",
            "    li $a0, 10",
            "    li $v0, 11",
            "    syscall",
            "    li $v0, 10",
            "    syscall"
        ])

        text = self._peephole_optimize(text)
        return "\n".join(data + text) + "\n"
