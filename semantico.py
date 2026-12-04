"""
MODULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3
Analizador Semantico y Tabla de Simbolos con manejo de ambitos anidados.
Verifica tipos, declaraciones, ambitos y decora el AST con tipos de expresion.
"""


# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class Symbol:
    """Representa un simbolo en la tabla de simbolos."""

    def __init__(self, name, category, sym_type, scope_name, line,
                 param_types=None, return_type=None):
        self.name = name
        self.category = category      # 'variable', 'parametro', 'funcion'
        self.sym_type = sym_type      # int, float, string, void, o firma tipo func
        self.scope_name = scope_name  # Nombre descriptivo del ambito
        self.line = line
        self.param_types = param_types or []  # Para funciones: ['int', 'float']
        self.return_type = return_type        # Para funciones: 'int', 'void', etc.
        self.used = False                     # Para advertencias de variables sin uso

    def formatted_type(self):
        """Retorna el tipo formateado segun el requerimiento."""
        if self.category == 'funcion':
            params_str = ", ".join(self.param_types)
            return f"{self.return_type}({params_str})"
        return self.sym_type

    def __repr__(self):
        return (f"Symbol(name={self.name}, cat={self.category}, "
                f"type={self.formatted_type()}, scope={self.scope_name}, line={self.line})")


class SemanticError:
    """Representa un error semantico detectado."""

    def __init__(self, message, line, column):
        self.message = message
        self.line = line
        self.column = column

    def __str__(self):
        return (f"[ERROR SEMANTICO] {self.message} "
                f"en Posicion: [Linea {self.line}, Col {self.column}]")


class SemanticWarning:
    """Representa una advertencia semantica."""

    def __init__(self, message, line, column):
        self.message = message
        self.line = line
        self.column = column

    def __str__(self):
        return (f"[ADVERTENCIA] {self.message} "
                f"en Posicion: [Linea {self.line}, Col {self.column}]")


# ==============================================================================
# 2. MANEJO DE AMBITOS Y TABLA DE SIMBOLOS
# ==============================================================================

class Scope:
    """Representa un ambito individual en el arbol o pila de ambitos."""

    def __init__(self, name, parent=None):
        self.name = name
        self.parent = parent
        self.symbols = {}  # dict[str, Symbol]

    def define(self, symbol):
        """Define un simbolo en este ambito."""
        self.symbols[symbol.name] = symbol

    def lookup_local(self, name):
        """Busca un simbolo solo en este ambito."""
        return self.symbols.get(name, None)

    def lookup(self, name):
        """Busca un simbolo desde este ambito hacia arriba (hasta el global)."""
        if name in self.symbols:
            return self.symbols[name]
        if self.parent is not None:
            return self.parent.lookup(name)
        return None


class SymbolTable:
    """Tabla de simbolos con soporte para ambitos anidados y registro historico."""

    def __init__(self):
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.all_symbols = []  # Lista historica de todos los simbolos declarados

        # Registrar funcion predefinida: imprimir
        builtin_print = Symbol(
            name="imprimir",
            category="funcion",
            sym_type="void",
            scope_name="global",
            line=0,
            param_types=[],
            return_type="void"
        )
        # Nota: imprimir acepta cualquier cantidad de argumentos
        self.global_scope.define(builtin_print)

    def enter_scope(self, name):
        """Abre un nuevo ambito anidado."""
        new_scope = Scope(name, parent=self.current_scope)
        self.current_scope = new_scope
        return new_scope

    def exit_scope(self):
        """Cierra el ambito actual y regresa al padre."""
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def define(self, symbol):
        """Agrega un simbolo al ambito actual y al registro historico."""
        self.current_scope.define(symbol)
        self.all_symbols.append(symbol)

    def lookup(self, name):
        """Busca un simbolo en el ambito actual o ambitos superiores."""
        return self.current_scope.lookup(name)

    def lookup_local(self, name):
        """Busca un simbolo solo en el ambito actual."""
        return self.current_scope.lookup_local(name)


# ==============================================================================
# 3. ANALIZADOR SEMANTICO (VISITOR)
# ==============================================================================

class SemanticAnalyzer:
    """
    Recorre el AST generado por el Parser para:
    1. Validar tipos y reglas del lenguaje.
    2. Construir la tabla de simbolos.
    3. Detectar y reportar errores semanticos y advertencias.
    4. Asignar el tipo resultante a cada nodo de expresion (expr_type).
    """

    def __init__(self):
        self.sym_table = SymbolTable()
        self.errors = []
        self.warnings = []
        self.current_function = None  # Symbol de la funcion actual
        self.scope_counter = 0
        self.is_standalone_call = False

    def error(self, message, line, column):
        """Registra un error semantico."""
        self.errors.append(SemanticError(message, line, column))

    def warning(self, message, line, column):
        """Registra una advertencia."""
        self.warnings.append(SemanticWarning(message, line, column))

    def analyze(self, ast):
        """
        Punto de entrada. Analiza el AST completo.
        Retorna (errors, warnings, sym_table).
        """
        self.visit(ast)
        self._check_unused_variables()
        return self.errors, self.warnings, self.sym_table

    def _check_unused_variables(self):
        """Genera advertencias para variables declaradas que nunca se usaron."""
        for sym in self.sym_table.all_symbols:
            if sym.category in ('variable', 'parametro') and not sym.used:
                # No advertir sobre variables predefinidas
                if sym.name != "imprimir":
                    self.warning(f"Variable '{sym.name}' declarada pero nunca usada",
                                 sym.line, 1)

    # ------------------------------------------------------------------
    # Metodo de despacho Visitor
    # ------------------------------------------------------------------

    def visit(self, node):
        """Despacha la llamada al metodo correspondiente segun node.node_type."""
        if node is None:
            return None

        method_name = f"visit_{node.node_type}"
        visitor = getattr(self, method_name, self.generic_visit)
        return visitor(node)

    def generic_visit(self, node):
        """Recorre todos los hijos de un nodo generico."""
        for child in node.children:
            self.visit(child)
        return None

    # ------------------------------------------------------------------
    # Nodos de Programa y Bloques
    # ------------------------------------------------------------------

    def visit_Programa(self, node):
        """
        Visita el nodo raiz.
        Primero registra todas las declaraciones de funciones en el ambito global
        para permitir llamadas mutuas y hacia adelante.
        """
        # Primera pasada: registrar funciones
        for child in node.children:
            if child.node_type == "DeclaracionFuncion":
                self._register_function_signature(child)

        # Segunda pasada: analizar declaraciones y cuerpos
        for child in node.children:
            self.visit(child)

    def _register_function_signature(self, node):
        """Registra la firma de una funcion en el ambito global."""
        func_name = node.value
        return_type = getattr(node, 'return_type', 'void')

        # Extraer parametros
        param_types = []
        if len(node.children) > 0 and node.children[0].node_type == "Parametros":
            for p in node.children[0].children:
                param_type = getattr(p, 'param_type', 'int')
                param_types.append(param_type)

        # Verificar si ya existe en el ambito global
        existing = self.sym_table.lookup_local(func_name)
        if existing is not None:
            self.error(f"Funcion '{func_name}' ya declarada en este ambito (Linea {existing.line})",
                       node.line, node.column)
            return

        func_sym = Symbol(
            name=func_name,
            category="funcion",
            sym_type=return_type,
            scope_name="global",
            line=node.line,
            param_types=param_types,
            return_type=return_type
        )
        self.sym_table.define(func_sym)
        node.symbol = func_sym

    def visit_Bloque(self, node, scope_name=None):
        """Visita un bloque delimitado por llaves abriendo un nuevo ambito."""
        if scope_name is None:
            self.scope_counter += 1
            scope_name = f"{self.sym_table.current_scope.name} > bloque L{node.line}"

        self.sym_table.enter_scope(scope_name)
        for child in node.children:
            self.visit(child)
        self.sym_table.exit_scope()

    # ------------------------------------------------------------------
    # Declaraciones de Variables
    # ------------------------------------------------------------------

    def visit_Declaracion(self, node):
        """
        Parsea una declaracion de variables: tipo v1 [= expr], v2 [= expr];
        node.value = nombre del tipo (int, float, string, etc.)
        node.children = lista de nodos Variable
        """
        var_type = node.value

        for var_node in node.children:
            var_name = var_node.value
            existing = self.sym_table.lookup_local(var_name)

            if existing is not None:
                self.error(
                    f"Variable '{var_name}' ya declarada en este ambito (Linea {existing.line})",
                    var_node.line, var_node.column
                )
                continue

            # Crear y registrar simbolo
            sym = Symbol(
                name=var_name,
                category="variable",
                sym_type=var_type,
                scope_name=self.sym_table.current_scope.name,
                line=var_node.line
            )
            self.sym_table.define(sym)
            var_node.symbol = sym

            # Si tiene inicializacion
            if len(var_node.children) > 0:
                init_expr = var_node.children[0]
                expr_type = self.visit(init_expr)
                var_node.expr_type = var_type

                if expr_type and expr_type != 'error':
                    if not self._is_assignable(var_type, expr_type):
                        self.error(
                            f"Tipos incompatibles: no se puede asignar '{expr_type}' a '{var_name}' de tipo '{var_type}'",
                            var_node.line, var_node.column
                        )

    # ------------------------------------------------------------------
    # Declaracion de Funciones
    # ------------------------------------------------------------------

    def visit_DeclaracionFuncion(self, node):
        """
        Visita el cuerpo de una declaracion de funcion.
        node.value = nombre de funcion
        node.children = [Parametros, Bloque]
        """
        func_name = node.value
        func_sym = self.sym_table.lookup(func_name)

        old_func = self.current_function
        self.current_function = func_sym

        # Entrar al ambito de la funcion
        self.sym_table.enter_scope(func_name)

        # Registrar los parametros en el ambito de la funcion
        if len(node.children) > 0 and node.children[0].node_type == "Parametros":
            for p in node.children[0].children:
                p_name = p.value
                p_type = getattr(p, 'param_type', 'int')

                existing = self.sym_table.lookup_local(p_name)
                if existing is not None:
                    self.error(f"Parametro '{p_name}' ya declarado en este ambito (Linea {existing.line})",
                               p.line, p.column)
                else:
                    param_sym = Symbol(
                        name=p_name,
                        category="parametro",
                        sym_type=p_type,
                        scope_name=func_name,
                        line=p.line
                    )
                    self.sym_table.define(param_sym)
                    p.symbol = param_sym

        # Visitar el cuerpo (segundo hijo, Bloque)
        if len(node.children) > 1 and node.children[1].node_type == "Bloque":
            # El cuerpo se ejecuta en el ambito de la funcion
            body = node.children[1]
            for stmt in body.children:
                self.visit(stmt)

        self.sym_table.exit_scope()
        self.current_function = old_func

    # ------------------------------------------------------------------
    # Sentencias de Control
    # ------------------------------------------------------------------

    def visit_If(self, node):
        """
        if (condicion) then_stmt [else else_stmt]
        node.children = [condicion, then_stmt, (opcional) else_stmt]
        """
        if len(node.children) > 0:
            cond_type = self.visit(node.children[0])
            if cond_type and cond_type != 'error':
                if cond_type not in ('int', 'float', 'bool'):
                    self.error(
                        f"La condicion del 'if' debe ser numerica, se encontro '{cond_type}'",
                        node.children[0].line, node.children[0].column
                    )

        if len(node.children) > 1:
            self.visit(node.children[1])

        if len(node.children) > 2:
            self.visit(node.children[2])

    def visit_While(self, node):
        """
        while (condicion) cuerpo
        node.children = [condicion, cuerpo]
        """
        if len(node.children) > 0:
            cond_type = self.visit(node.children[0])
            if cond_type and cond_type != 'error':
                if cond_type not in ('int', 'float', 'bool'):
                    self.error(
                        f"La condicion del 'while' debe ser numerica, se encontro '{cond_type}'",
                        node.children[0].line, node.children[0].column
                    )

        if len(node.children) > 1:
            self.visit(node.children[1])

    def visit_For(self, node):
        """
        for (init; cond; step) cuerpo
        node.children = [init, cond, step, cuerpo]
        Abre un nuevo ambito para la variable del for si es declaracion.
        """
        self.scope_counter += 1
        for_scope = f"{self.sym_table.current_scope.name} > for L{node.line}"
        self.sym_table.enter_scope(for_scope)

        # init
        if len(node.children) > 0:
            self.visit(node.children[0])

        # cond
        if len(node.children) > 1:
            cond_node = node.children[1]
            if cond_node.node_type != "SentenciaVacia":
                cond_type = self.visit(cond_node)
                if cond_type and cond_type != 'error':
                    if cond_type not in ('int', 'float', 'bool'):
                        self.error(
                            f"La condicion del 'for' debe ser numerica, se encontro '{cond_type}'",
                            cond_node.line, cond_node.column
                        )

        # step
        if len(node.children) > 2:
            step_node = node.children[2]
            if step_node.node_type != "SentenciaVacia":
                self.visit(step_node)

        # cuerpo
        if len(node.children) > 3:
            self.visit(node.children[3])

        self.sym_table.exit_scope()

    def visit_Return(self, node):
        """
        return [expresion] ;
        Verifica coherencia con el tipo de retorno de la funcion actual.
        """
        if self.current_function is None:
            self.error("'return' fuera de una funcion", node.line, node.column)
            return

        expected_type = self.current_function.return_type
        has_expr = len(node.children) > 0

        if not has_expr:
            # return sin valor
            if expected_type != 'void':
                self.error(
                    f"La funcion '{self.current_function.name}' debe retornar un valor de tipo '{expected_type}'",
                    node.line, node.column
                )
        else:
            # return con valor
            expr_node = node.children[0]
            val_type = self.visit(expr_node)

            if expected_type == 'void':
                self.error(
                    f"La funcion '{self.current_function.name}' es de tipo 'void' y no puede retornar un valor",
                    node.line, node.column
                )
            elif val_type and val_type != 'error':
                if not self._is_assignable(expected_type, val_type):
                    self.error(
                        f"Tipo de retorno incompatible en funcion '{self.current_function.name}': se esperaba '{expected_type}' pero se retorno '{val_type}'",
                        expr_node.line, expr_node.column
                    )

    def visit_SentenciaExpresion(self, node):
        """Sentencia formada por una expresion."""
        if len(node.children) > 0:
            child = node.children[0]
            if child.node_type == 'Llamada':
                self.is_standalone_call = True
                self.visit(child)
                self.is_standalone_call = False
            else:
                self.visit(child)

    def visit_SentenciaVacia(self, node):
        """Sentencia vacia (;)."""
        pass

    def visit_Break(self, node):
        pass

    def visit_Continue(self, node):
        pass

    # ------------------------------------------------------------------
    # Expresiones y Tipado
    # ------------------------------------------------------------------

    def visit_Asignacion(self, node):
        """
        node.value = nombre de la variable
        node.children = [expresion_derecha]
        """
        var_name = node.value
        sym = self.sym_table.lookup(var_name)

        if sym is None:
            self.error(f"Variable '{var_name}' no declarada", node.line, node.column)
            var_type = 'error'
        elif sym.category == 'funcion':
            self.error(f"No se puede asignar a '{var_name}' porque es una funcion",
                       node.line, node.column)
            var_type = 'error'
        else:
            var_type = sym.sym_type
            sym.used = True  # Marcar como usada

        # Evaluar lado derecho
        right_type = 'error'
        if len(node.children) > 0:
            right_type = self.visit(node.children[0])

        node.expr_type = var_type

        if var_type != 'error' and right_type != 'error':
            if not self._is_assignable(var_type, right_type):
                self.error(
                    f"Tipos incompatibles: no se puede asignar '{right_type}' a '{var_name}' de tipo '{var_type}'",
                    node.line, node.column
                )
                node.expr_type = 'error'

        return node.expr_type

    def visit_OpBinaria(self, node):
        """
        node.value = operador (+, -, *, /, <, >, <=, >=, ==, !=)
        node.children = [left, right]
        """
        op = node.value
        left_type = self.visit(node.children[0])
        right_type = self.visit(node.children[1])

        # Si alguno ya es error, propagar error sin nuevo mensaje
        if left_type == 'error' or right_type == 'error':
            node.expr_type = 'error'
            return 'error'

        # Advertencia de division por cero constante
        if op == '/':
            right_child = node.children[1]
            if right_child.node_type == 'Entero' and right_child.value in ('0', 0):
                self.warning("Division entre la constante 0", right_child.line, right_child.column)
            elif right_child.node_type == 'Flotante' and float(right_child.value) == 0.0:
                self.warning("Division entre la constante 0", right_child.line, right_child.column)

        # Reglas para Aritmetica (+, -, *, /)
        if op in ('+', '-', '*', '/'):
            # Caso string + string (concatenacion)
            if op == '+':
                if left_type == 'string' and right_type == 'string':
                    node.expr_type = 'string'
                    return 'string'

            if left_type == 'string' or right_type == 'string':
                self.error(
                    f"Operador '{op}' no aplicable entre '{left_type}' y '{right_type}'",
                    node.line, node.column
                )
                node.expr_type = 'error'
                return 'error'

            if left_type in ('int', 'float') and right_type in ('int', 'float'):
                # Si alguno es float, el resultado es float (promocion)
                if left_type == 'float' or right_type == 'float':
                    node.expr_type = 'float'
                    return 'float'
                node.expr_type = 'int'
                return 'int'

            self.error(
                f"Operador '{op}' no aplicable entre '{left_type}' y '{right_type}'",
                node.line, node.column
            )
            node.expr_type = 'error'
            return 'error'

        # Reglas para Igualdad (==, !=)
        if op in ('==', '!='):
            if left_type == 'string' and right_type == 'string':
                node.expr_type = 'int'
                return 'int'

            if left_type in ('int', 'float') and right_type in ('int', 'float'):
                node.expr_type = 'int'
                return 'int'

            self.error(
                f"No se pueden comparar con '{op}' los tipos '{left_type}' y '{right_type}'",
                node.line, node.column
            )
            node.expr_type = 'error'
            return 'error'

        # Reglas para Relacionales (<, >, <=, >=)
        if op in ('<', '>', '<=', '>='):
            if left_type in ('int', 'float') and right_type in ('int', 'float'):
                node.expr_type = 'int'
                return 'int'

            self.error(
                f"Operador relacional '{op}' no aplicable entre '{left_type}' y '{right_type}'",
                node.line, node.column
            )
            node.expr_type = 'error'
            return 'error'

        node.expr_type = 'error'
        return 'error'

    def visit_OpUnaria(self, node):
        """
        node.value = '-'
        node.children = [operand]
        """
        op = node.value
        operand_type = self.visit(node.children[0])

        if operand_type == 'error':
            node.expr_type = 'error'
            return 'error'

        if op == '-':
            if operand_type in ('int', 'float'):
                node.expr_type = operand_type
                return operand_type
            self.error(
                f"Operador unario '-' no aplicable a tipo '{operand_type}'",
                node.line, node.column
            )
            node.expr_type = 'error'
            return 'error'

        node.expr_type = operand_type
        return operand_type

    def visit_Identificador(self, node):
        """
        Uso de un identificador como variable.
        node.value = nombre
        """
        name = node.value
        sym = self.sym_table.lookup(name)

        if sym is None:
            self.error(f"Variable '{name}' no declarada", node.line, node.column)
            node.expr_type = 'error'
            return 'error'

        if sym.category == 'funcion':
            self.error(f"La funcion '{name}' no puede usarse como una variable",
                       node.line, node.column)
            node.expr_type = 'error'
            return 'error'

        sym.used = True
        node.symbol = sym
        node.expr_type = sym.sym_type
        return node.expr_type

    def visit_Llamada(self, node):
        """
        Llamada a funcion: nombre(args)
        node.value = nombre de la funcion
        node.children = lista de expresiones como argumentos
        """
        func_name = node.value
        sym = self.sym_table.lookup(func_name)

        # Evaluar tipos de los argumentos
        arg_types = [self.visit(arg) for arg in node.children]

        if sym is None:
            self.error(f"Funcion '{func_name}' no declarada", node.line, node.column)
            node.expr_type = 'error'
            return 'error'

        if sym.category != 'funcion':
            self.error(f"'{func_name}' es una variable, no una funcion",
                       node.line, node.column)
            node.expr_type = 'error'
            return 'error'

        sym.used = True
        node.symbol = sym

        # Si una funcion void se usa dentro de una expresion (no como sentencia independiente)
        if sym.return_type == 'void' and not self.is_standalone_call:
            self.error(
                f"La funcion '{func_name}' es de tipo 'void' y no puede usarse en una expresion",
                node.line, node.column
            )
            node.expr_type = 'error'
            return 'error'

        # Caso especial: imprimir(...) acepta cualquier cantidad y tipos de argumentos
        if func_name == "imprimir":
            node.expr_type = "void"
            return "void"

        # Verificar cantidad de argumentos
        expected_count = len(sym.param_types)
        actual_count = len(arg_types)
        if actual_count != expected_count:
            self.error(
                f"La funcion '{func_name}' espera {expected_count} argumento(s) pero recibio {actual_count}",
                node.line, node.column
            )
            node.expr_type = sym.return_type
            return node.expr_type

        # Verificar compatibilidad de tipos de los argumentos
        for i, (expected_t, actual_t) in enumerate(zip(sym.param_types, arg_types)):
            if actual_t != 'error':
                if not self._is_assignable(expected_t, actual_t):
                    arg_node = node.children[i]
                    self.error(
                        f"Tipo incompatible en argumento {i+1} de '{func_name}': se esperaba '{expected_t}' pero se recibio '{actual_t}'",
                        arg_node.line, arg_node.column
                    )

        node.expr_type = sym.return_type
        return sym.return_type

    def visit_Entero(self, node):
        node.expr_type = 'int'
        return 'int'

    def visit_Flotante(self, node):
        node.expr_type = 'float'
        return 'float'

    def visit_Cadena(self, node):
        node.expr_type = 'string'
        return 'string'

    def visit_Booleano(self, node):
        node.expr_type = 'int'
        return 'int'

    # ------------------------------------------------------------------
    # Auxiliares de compatibilidad de tipos
    # ------------------------------------------------------------------

    def _is_assignable(self, target_type, source_type):
        """
        Determina si un valor de tipo source_type puede asignarse a una variable
        de tipo target_type.
        Reglas:
        - int <- int
        - float <- int o float (promocion)
        - string <- string
        - int <- float : ERROR (perdida de precision)
        - bool <- bool o int
        """
        if target_type == source_type:
            return True
        if target_type == 'float' and source_type == 'int':
            return True  # Promocion permitida
        return False


# ==============================================================================
# 4. FUNCION PARA IMPRIMIR LA TABLA DE SIMBOLOS
# ==============================================================================

def print_symbol_table(sym_table):
    """
    Imprime la tabla de simbolos formateada en 5 columnas:
    Nombre | Categoria | Tipo | Ambito | Linea
    """
    table_str = symbol_table_to_string(sym_table)
    print(table_str)
    return table_str


def symbol_table_to_string(sym_table):
    """Retorna la representacion en cadena de la tabla de simbolos."""
    lines = []
    lines.append("=== TABLA DE SIMBOLOS ===")
    lines.append(f"{'Nombre':<18} | {'Categoria':<10} | {'Tipo':<15} | {'Ambito':<22} | {'Linea':<5}")
    lines.append("-" * 19 + "+" + "-" * 12 + "+" + "-" * 17 + "+" + "-" * 24 + "+" + "-" * 6)

    for sym in sym_table.all_symbols:
        formatted_t = sym.formatted_type()
        lines.append(
            f"{sym.name:<18} | {sym.category:<10} | {formatted_t:<15} | {sym.scope_name:<22} | {sym.line:<5}"
        )

    return "\n".join(lines)
