"""
MODULO: intermedio.py
PROYECTO FINAL: COMPILADORES - FASE 4 (PARTE A)
Generador de Codigo Intermedio (Codigo de Tres Direcciones y Cuadruplos).
Traduce el AST decorado por el Analizador Semantico a instrucciones de tres direcciones.
"""


# ==============================================================================
# 1. ESTRUCTURA DE UN CUADRUPLO
# ==============================================================================

class Quadruple:
    """Representa una instruccion de codigo de tres direcciones (cuadruplo)."""

    def __init__(self, op, arg1=None, arg2=None, result=None):
        self.op = op          # Operacion: =, +, -, *, /, <, itof, if_false, goto, call, etc.
        self.arg1 = arg1      # Primer operando
        self.arg2 = arg2      # Segundo operando
        self.result = result  # Destino o etiqueta

    def __repr__(self):
        return f"Quad({self.op}, {self.arg1}, {self.arg2}, {self.result})"

    def to_instruction_string(self):
        """Convierte el cuadruplo a su formato textual de tres direcciones."""
        op = self.op
        a1 = "" if self.arg1 is None else str(self.arg1)
        a2 = "" if self.arg2 is None else str(self.arg2)
        res = "" if self.result is None else str(self.result)

        if op == '=':
            return f"{res} = {a1}"
        elif op in ('+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!='):
            return f"{res} = {a1} {op} {a2}"
        elif op == 'neg':
            return f"{res} = -{a1}"
        elif op == 'itof':
            return f"{res} = (float) {a1}"
        elif op == 'label':
            return f"{res}:"
        elif op == 'goto':
            return f"goto {res}"
        elif op == 'if_false':
            return f"if_false {a1} goto {res}"
        elif op == 'param':
            return f"param {a1}"
        elif op == 'call':
            if res:
                return f"{res} = call {a1}, {a2}"
            return f"call {a1}, {a2}"
        elif op == 'return':
            if a1:
                return f"return {a1}"
            return "return"
        elif op == 'func':
            params_str = a2 if a2 else ""
            return f"func {a1}({params_str}):"
        elif op == 'end_func':
            return "end_func"
        elif op == 'halt':
            return "halt"
        else:
            return f"{op} {a1} {a2} {res}".strip()


# ==============================================================================
# 2. GENERADOR DE CODIGO INTERMEDIO
# ==============================================================================

class IntermediateCodeGenerator:
    """
    Genera codigo de tres direcciones (cuadruplos) a partir del AST validado
    y decorado por el Analizador Semantico.
    """

    def __init__(self, sym_table=None):
        self.quads = []
        self.temp_count = 0
        self.label_count = 0
        self.sym_table = sym_table

        # Manejo de nombres y ambitos (renombramiento de variables con shadowing)
        # Pila de diccionarios: mapeo de nombre original a nombre unico
        self.scope_stack = [{}]  # Ambito global
        self.var_counts = {}     # Conteo de veces que un nombre fue declarado

        # Informacion de tipos por funcion (para el generador MIPS)
        # {func_name: {'params': [name, ...], 'locals': [name, ...], 'temps': [name, ...],
        #              'types': {var_name: type}, 'return_type': type}}
        self.function_info = {}
        self.current_func_name = None
        self.global_vars = []  # Lista de nombres unicos de variables globales

    # ------------------------------------------------------------------
    # Generadores de nombres unicos
    # ------------------------------------------------------------------

    def new_temp(self, var_type='int'):
        """Genera un nuevo nombre de temporal consecutivo (t1, t2, ...)."""
        self.temp_count += 1
        t_name = f"t{self.temp_count}"

        if self.current_func_name:
            info = self.function_info[self.current_func_name]
            info['temps'].append(t_name)
            info['types'][t_name] = var_type

        return t_name

    def new_label(self):
        """Genera una nueva etiqueta consecutiva (L1, L2, ...)."""
        self.label_count += 1
        return f"L{self.label_count}"

    def emit(self, op, arg1=None, arg2=None, result=None):
        """Emite un nuevo cuadruplo a la lista."""
        q = Quadruple(op, arg1, arg2, result)
        self.quads.append(q)
        return q

    # ------------------------------------------------------------------
    # Manejo de ambitos y resolucion de nombres
    # ------------------------------------------------------------------

    def enter_scope(self):
        """Abre un nuevo ambito en la pila."""
        self.scope_stack.append({})

    def exit_scope(self):
        """Cierra el ambito actual."""
        if len(self.scope_stack) > 1:
            self.scope_stack.pop()

    def declare_var(self, name, var_type='int', is_param=False):
        """
        Registra una declaracion de variable en el ambito actual,
        asignandole un nombre unico si oculta a otra (shadowing).
        """
        count = self.var_counts.get(name, 0)
        self.var_counts[name] = count + 1

        if count == 0:
            unique_name = name
        else:
            unique_name = f"{name}.{count}"

        # Guardar en el ambito actual
        self.scope_stack[-1][name] = unique_name

        # Registrar en la funcion actual o global
        if self.current_func_name:
            info = self.function_info[self.current_func_name]
            if is_param:
                info['params'].append(unique_name)
            else:
                info['locals'].append(unique_name)
            info['types'][unique_name] = var_type
        else:
            self.global_vars.append(unique_name)

        return unique_name

    def resolve_var(self, name):
        """Busca el nombre unico de una variable desde el ambito actual hacia afuera."""
        for scope in reversed(self.scope_stack):
            if name in scope:
                return scope[name]
        return name

    def get_var_type(self, unique_name):
        """Obtiene el tipo de una variable o temporal."""
        if self.current_func_name:
            types = self.function_info[self.current_func_name]['types']
            if unique_name in types:
                return types[unique_name]
        # Buscar en tabla de simbolos
        if self.sym_table:
            # Eliminar sufijo .1, .2 para buscar en tabla
            base_name = unique_name.split('.')[0]
            sym = self.sym_table.lookup(base_name)
            if sym:
                return sym.sym_type
        return 'int'

    # ------------------------------------------------------------------
    # Plegado de constantes (Extra opcional)
    # ------------------------------------------------------------------

    @staticmethod
    def _is_string_literal(val):
        return isinstance(val, str) and len(val) >= 2 and val.startswith('"') and val.endswith('"')

    def _fold_binary(self, op, left_val, right_val, result_type):
        """
        Intenta evaluar una operacion binaria entre constantes en tiempo de compilacion.
        Retorna (True, valor_plegado) si fue posible, o (False, None) en caso contrario.
        """
        # Plegado de cadenas literales (+, ==, !=)
        if self._is_string_literal(left_val) and self._is_string_literal(right_val):
            s1 = left_val[1:-1]
            s2 = right_val[1:-1]
            if op == '+':
                return True, f'"{s1 + s2}"'
            elif op == '==':
                return True, 1 if s1 == s2 else 0
            elif op == '!=':
                return True, 1 if s1 != s2 else 0
            return False, None

        # Plegado numerico (int / float)
        if not (isinstance(left_val, (int, float)) and isinstance(right_val, (int, float))):
            return False, None

        if op == '/' and right_val == 0:
            return False, None  # Mantener para deteccion de division por cero en ejecucion

        if op == '+':
            res = left_val + right_val
        elif op == '-':
            res = left_val - right_val
        elif op == '*':
            res = left_val * right_val
        elif op == '/':
            res = left_val / right_val if result_type == 'float' else int(left_val / right_val)
        elif op == '<':
            return True, 1 if left_val < right_val else 0
        elif op == '>':
            return True, 1 if left_val > right_val else 0
        elif op == '<=':
            return True, 1 if left_val <= right_val else 0
        elif op == '>=':
            return True, 1 if left_val >= right_val else 0
        elif op == '==':
            return True, 1 if left_val == right_val else 0
        elif op == '!=':
            return True, 1 if left_val != right_val else 0
        else:
            return False, None

        return True, float(res) if result_type == 'float' else int(res)

    # ------------------------------------------------------------------
    # Conversiones implicitas (itof)
    # ------------------------------------------------------------------

    def convert_to_float_if_needed(self, operand, target_type):
        """
        Si target_type es 'float' y el operando es de tipo 'int',
        emite una instruccion 'itof' y retorna el temporal resultante.
        """
        if target_type == 'float':
            # Determinar el tipo actual del operando
            op_type = 'int'
            if isinstance(operand, str) and (operand.startswith('t') or '.' in operand):
                op_type = self.get_var_type(operand)
            elif isinstance(operand, float) or (isinstance(operand, str) and '.' in operand and operand.replace('.', '', 1).isdigit()):
                return operand  # Ya es flotante

            if op_type == 'int':
                temp = self.new_temp('float')
                self.emit('itof', operand, None, temp)
                return temp

        return operand

    # ------------------------------------------------------------------
    # Metodo principal de generacion
    # ------------------------------------------------------------------

    def generate(self, ast):
        """
        Punto de entrada. Traduce el AST completo a cuadruplos.
        Estructura requerida:
        1. Inicializaciones globales y sentencias fuera de funciones.
        2. call main, 0 y halt (si existe main).
        3. Definicion de cada funcion.
        """
        self.quads = []

        # Separar funciones de sentencias globales
        global_stmts = []
        function_nodes = []
        has_main = False

        for child in ast.children:
            if child.node_type == "DeclaracionFuncion":
                function_nodes.append(child)
                if child.value == "main":
                    has_main = True
            else:
                global_stmts.append(child)

        # 1. Generar sentencias e inicializaciones globales
        for stmt in global_stmts:
            self.translate_statement(stmt)

        # 2. Si existe funcion main, emitir llamada y halt
        if has_main:
            self.emit('call', 'main', 0)
            self.emit('halt')
        elif not function_nodes:
            # Programa sin funciones
            self.emit('halt')

        # 3. Generar codigo para cada funcion
        for func_node in function_nodes:
            self.translate_function(func_node)

        return self.quads

    # ------------------------------------------------------------------
    # Traduccion de Funciones
    # ------------------------------------------------------------------

    def translate_function(self, node):
        """
        Traduce una declaracion de funcion:
        func nombre(p1, p2): ... end_func
        """
        func_name = node.value
        return_type = getattr(node, 'return_type', 'void')
        self.current_func_name = func_name

        self.function_info[func_name] = {
            'params': [],
            'locals': [],
            'temps': [],
            'types': {},
            'return_type': return_type
        }

        self.enter_scope()

        # Extraer parametros
        param_names = []
        if len(node.children) > 0 and node.children[0].node_type == "Parametros":
            for p in node.children[0].children:
                p_type = getattr(p, 'param_type', 'int')
                u_name = self.declare_var(p.value, p_type, is_param=True)
                param_names.append(u_name)

        # Emitir encabezado de funcion
        params_str = ", ".join(param_names)
        self.emit('func', func_name, params_str)

        # Traducir cuerpo
        if len(node.children) > 1 and node.children[1].node_type == "Bloque":
            body = node.children[1]
            for stmt in body.children:
                self.translate_statement(stmt)

        self.emit('end_func')
        self.exit_scope()
        self.current_func_name = None

    # ------------------------------------------------------------------
    # Traduccion de Declaraciones y Sentencias
    # ------------------------------------------------------------------

    def translate_statement(self, node):
        """Traduce una sentencia cualquiera."""
        if node is None:
            return

        nt = node.node_type

        if nt == "Declaracion":
            self.translate_declaration(node)
        elif nt == "SentenciaExpresion":
            if len(node.children) > 0:
                self.translate_expression(node.children[0])
        elif nt == "Bloque":
            self.enter_scope()
            for child in node.children:
                self.translate_statement(child)
            self.exit_scope()
        elif nt == "If":
            self.translate_if(node)
        elif nt == "While":
            self.translate_while(node)
        elif nt == "For":
            self.translate_for(node)
        elif nt == "Return":
            self.translate_return(node)
        elif nt == "SentenciaVacia":
            pass

    def translate_declaration(self, node):
        """
        Declaracion de variables: tipo v1 = expr, v2;
        Si no tiene valor inicial, se asigna el valor por defecto:
        int: 0, float: 0.0, string: ""
        """
        var_type = node.value

        for var_node in node.children:
            var_name = var_node.value
            unique_name = self.declare_var(var_name, var_type)

            if len(var_node.children) > 0:
                # Con inicializacion
                expr_node = var_node.children[0]
                val = self.translate_expression(expr_node)
                # Promocion int -> float si la variable es float
                if var_type == 'float':
                    val = self.convert_to_float_if_needed(val, 'float')
                self.emit('=', val, None, unique_name)
            else:
                # Sin valor inicial: inicializar con defecto
                default_val = 0 if var_type == 'int' else (0.0 if var_type == 'float' else '""')
                if var_type == 'float':
                    t = self.new_temp('float')
                    self.emit('itof', 0, None, t)
                    self.emit('=', t, None, unique_name)
                else:
                    self.emit('=', default_val, None, unique_name)

    def translate_if(self, node):
        """
        if (cond) stmt [else stmt]
        Esquema:
            <cond -> t>
            if_false t goto L1
            <then_stmt>
            goto L2
            L1:
            <else_stmt>
            L2:
        """
        cond_node = node.children[0]
        t_cond = self.translate_expression(cond_node)

        has_else = len(node.children) > 2
        lbl_else = self.new_label()
        lbl_end = self.new_label() if has_else else lbl_else

        self.emit('if_false', t_cond, None, lbl_else)

        # Rama then
        if len(node.children) > 1:
            self.translate_statement(node.children[1])

        if has_else:
            self.emit('goto', None, None, lbl_end)
            self.emit('label', None, None, lbl_else)
            self.translate_statement(node.children[2])
            self.emit('label', None, None, lbl_end)
        else:
            self.emit('label', None, None, lbl_else)

    def translate_while(self, node):
        """
        while (cond) stmt
        Esquema:
            L1:
            <cond -> t>
            if_false t goto L2
            <cuerpo>
            goto L1
            L2:
        """
        lbl_start = self.new_label()
        lbl_end = self.new_label()

        self.emit('label', None, None, lbl_start)

        cond_node = node.children[0]
        t_cond = self.translate_expression(cond_node)

        self.emit('if_false', t_cond, None, lbl_end)

        if len(node.children) > 1:
            self.translate_statement(node.children[1])

        self.emit('goto', None, None, lbl_start)
        self.emit('label', None, None, lbl_end)

    def translate_for(self, node):
        """
        for (init; cond; step) cuerpo
        Esquema:
            <inicio>
            L1:
            <cond -> t>
            if_false t goto L2
            <cuerpo>
            <paso>
            goto L1
            L2:
        """
        self.enter_scope()

        # init
        if len(node.children) > 0 and node.children[0].node_type != "SentenciaVacia":
            init_node = node.children[0]
            if init_node.node_type == "Declaracion":
                self.translate_declaration(init_node)
            else:
                self.translate_expression(init_node)

        lbl_start = self.new_label()
        lbl_end = self.new_label()

        self.emit('label', None, None, lbl_start)

        # cond
        if len(node.children) > 1 and node.children[1].node_type != "SentenciaVacia":
            cond_node = node.children[1]
            t_cond = self.translate_expression(cond_node)
            self.emit('if_false', t_cond, None, lbl_end)

        # cuerpo
        if len(node.children) > 3:
            self.translate_statement(node.children[3])

        # paso
        if len(node.children) > 2 and node.children[2].node_type != "SentenciaVacia":
            self.translate_expression(node.children[2])

        self.emit('goto', None, None, lbl_start)
        self.emit('label', None, None, lbl_end)

        self.exit_scope()

    def translate_return(self, node):
        """return [expr];"""
        if len(node.children) > 0:
            val = self.translate_expression(node.children[0])
            # Si la funcion retorna float y val es int, promocion itof
            if self.current_func_name:
                ret_type = self.function_info[self.current_func_name]['return_type']
                if ret_type == 'float':
                    val = self.convert_to_float_if_needed(val, 'float')
            self.emit('return', val)
        else:
            self.emit('return')

    # ------------------------------------------------------------------
    # Traduccion de Expresiones
    # ------------------------------------------------------------------

    def translate_expression(self, node):
        """
        Traduce una expresion y retorna el operando resultante
        (constante, nombre de variable o temporal).
        """
        if node is None:
            return None

        nt = node.node_type

        # Literales constantes
        if nt == "Entero":
            return int(node.value)
        elif nt == "Flotante":
            return float(node.value)
        elif nt == "Cadena":
            return node.value
        elif nt == "Booleano":
            return 1 if node.value == 'true' else 0

        # Identificador
        elif nt == "Identificador":
            return self.resolve_var(node.value)

        # Asignacion
        elif nt == "Asignacion":
            var_name = self.resolve_var(node.value)
            rhs_node = node.children[0]
            val = self.translate_expression(rhs_node)

            var_type = self.get_var_type(var_name)
            if var_type == 'float':
                val = self.convert_to_float_if_needed(val, 'float')

            self.emit('=', val, None, var_name)
            return var_name

        # Operacion Binaria (+, -, *, /, <, >, <=, >=, ==, !=)
        elif nt == "OpBinaria":
            op = node.value
            left_node = node.children[0]
            right_node = node.children[1]

            left_val = self.translate_expression(left_node)
            right_val = self.translate_expression(right_node)

            result_type = getattr(node, 'expr_type', 'int')
            left_type = getattr(left_node, 'expr_type', 'int')
            right_type = getattr(right_node, 'expr_type', 'int')

            # Plegado de constantes antes de emitir temporales
            folded, folded_val = self._fold_binary(op, left_val, right_val, result_type)
            if folded:
                return folded_val

            # Promocion de int a float en operaciones mixtas (aritmeticas y relacionales)
            is_mixed_float = (left_type == 'float' or right_type == 'float')
            if result_type == 'float' or is_mixed_float:
                if left_type == 'int':
                    left_val = self.convert_to_float_if_needed(left_val, 'float')
                if right_type == 'int':
                    right_val = self.convert_to_float_if_needed(right_val, 'float')

            temp = self.new_temp(result_type)
            self.emit(op, left_val, right_val, temp)
            return temp

        # Menos Unario (-)
        elif nt == "OpUnaria":
            operand_node = node.children[0]
            val = self.translate_expression(operand_node)
            if isinstance(val, (int, float)):
                return -val
            res_type = getattr(node, 'expr_type', 'int')
            temp = self.new_temp(res_type)
            self.emit('neg', val, None, temp)
            return temp

        # Llamada a Funcion
        elif nt == "Llamada":
            func_name = node.value
            arg_values = []

            # Obtener tipos esperados de parametros si estan disponibles
            expected_param_types = []
            if self.sym_table:
                sym = self.sym_table.lookup(func_name)
                if sym and sym.category == 'funcion':
                    expected_param_types = sym.param_types

            # f) Primero evaluar TODOS los argumentos
            for i, arg_node in enumerate(node.children):
                val = self.translate_expression(arg_node)
                # Promocion implicita si el parametro espera float
                if i < len(expected_param_types) and expected_param_types[i] == 'float':
                    val = self.convert_to_float_if_needed(val, 'float')
                arg_values.append(val)

            # Despues emitir los param en orden
            for val in arg_values:
                self.emit('param', val)

            # Emitir call
            ret_type = getattr(node, 'expr_type', 'void')
            if ret_type == 'void' or func_name == 'imprimir':
                self.emit('call', func_name, len(arg_values))
                return None
            else:
                temp = self.new_temp(ret_type)
                self.emit('call', func_name, len(arg_values), temp)
                return temp

        return None


# ==============================================================================
# 3. FUNCIONES DE IMPRESION DEL CODIGO INTERMEDIO
# ==============================================================================

def print_intermediate_code(quads):
    """Imprime el codigo intermedio numerado."""
    text = intermediate_code_to_string(quads)
    print(text)
    return text


def intermediate_code_to_string(quads):
    """Retorna el codigo intermedio en formato de tres direcciones numerado."""
    lines = ["=== CODIGO INTERMEDIO (TRES DIRECCIONES) ==="]
    indent = False

    for i, q in enumerate(quads):
        instr = q.to_instruction_string()
        if q.op == 'end_func':
            indent = False

        prefix = "    " if indent else ""
        lines.append(f"{i:>4}: {prefix}{instr}")

        if q.op == 'func':
            indent = True

    return "\n".join(lines)


def print_quadruples_table(quads):
    """Imprime la tabla de cuadruplos formateada."""
    text = quadruples_table_to_string(quads)
    print(text)
    return text


def quadruples_table_to_string(quads):
    """Retorna la representacion en tabla de los cuadruplos."""
    lines = [
        "=== CUADRUPLOS ===",
        f"{'#':<4} | {'op':<10} | {'arg1':<12} | {'arg2':<14} | {'resultado':<10}",
        "----+------------+--------------+----------------+-----------"
    ]

    for i, q in enumerate(quads):
        op = q.op
        a1 = "" if q.arg1 is None else str(q.arg1)
        a2 = "" if q.arg2 is None else str(q.arg2)
        res = "" if q.result is None else str(q.result)
        lines.append(f"{i:<4} | {op:<10} | {a1:<12} | {a2:<14} | {res:<10}")

    return "\n".join(lines)
