"""
MODULO: sintactico.py
PROYECTO FINAL: COMPILADORES - FASE 2
Analizador Sintactico (Parser) de tipo Descendente Recursivo.
Recibe la lista de tokens del analizador lexico y construye un AST.
"""


# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class ASTNode:
    """Nodo del Arbol de Sintaxis Abstracta (AST)."""

    def __init__(self, node_type, value=None, line=0, column=0):
        self.node_type = node_type
        self.value = value
        self.children = []
        self.line = line
        self.column = column
        # Atributo que el analizador semantico asignara despues
        self.expr_type = None

    def add_child(self, child):
        """Agrega un nodo hijo."""
        if child is not None:
            self.children.append(child)
        return self

    def __repr__(self):
        if self.value is not None:
            return f"ASTNode({self.node_type}: {self.value})"
        return f"ASTNode({self.node_type})"


class ParseError:
    """Representa un error sintactico detectado."""

    def __init__(self, message, line, column):
        self.message = message
        self.line = line
        self.column = column

    def __str__(self):
        return (f"[ERROR SINTACTICO] {self.message} "
                f"en Posicion: [Linea {self.line}, Col {self.column}]")


# ==============================================================================
# 2. FUNCIONES DE IMPRESION DEL AST
# ==============================================================================

def print_ast(node, prefix="", is_last=True, is_root=True):
    """
    Imprime el AST de forma jerarquica con caracteres de caja Unicode.
    Retorna la cadena completa del arbol.
    """
    lines = []
    _build_ast_string(node, "", True, True, lines)
    result = "\n".join(lines)
    print(result)
    return result


def _build_ast_string(node, prefix, is_last, is_root, lines):
    """Construye recursivamente la representacion del arbol."""
    if node is None:
        return

    # Determinar el conector para este nodo
    if is_root:
        connector = ""
        new_prefix = ""
    else:
        connector = prefix + ("└── " if is_last else "├── ")
        new_prefix = prefix + ("    " if is_last else "│   ")

    # Construir la etiqueta del nodo
    label = node.node_type
    if node.value is not None:
        label += f": {node.value}"
    if getattr(node, "expr_type", None):
        label += f" [{node.expr_type}]"

    lines.append(connector + label)

    # Procesar hijos
    for i, child in enumerate(node.children):
        is_last_child = (i == len(node.children) - 1)
        _build_ast_string(child, new_prefix, is_last_child, False, lines)


def ast_to_string(node):
    """Retorna la representacion en cadena del AST sin imprimirlo."""
    lines = []
    _build_ast_string(node, "", True, True, lines)
    return "\n".join(lines)


# ==============================================================================
# 3. CLASE PRINCIPAL DEL PARSER
# ==============================================================================

# Tipos de token que representan tipos de dato del lenguaje
TYPE_TOKENS = {'PR_INT', 'PR_FLOAT', 'PR_CHAR', 'PR_STRING', 'PR_BOOL', 'PR_VOID'}

# Tokens que inician una sentencia (usados para sincronizacion)
STATEMENT_STARTERS = {'PR_IF', 'PR_WHILE', 'PR_FOR', 'PR_RETURN',
                      'PR_BREAK', 'PR_CONTINUE'} | TYPE_TOKENS


class Parser:
    """
    Analizador Sintactico de tipo Descendente Recursivo.
    Consume la lista de tokens y produce un AST junto con los errores encontrados.
    """

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.errors = []

    # ------------------------------------------------------------------
    # Funciones auxiliares de navegacion
    # ------------------------------------------------------------------

    def current(self):
        """Retorna el token en la posicion actual, o None si se acabo la entrada."""
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def peek(self, offset=1):
        """Mira adelante 'offset' posiciones sin consumir."""
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return None

    def check(self, token_type, value=None):
        """Verifica si el token actual coincide con el tipo (y opcionalmente el valor)."""
        tok = self.current()
        if tok is None:
            return False
        if tok.type != token_type:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def check_type(self, *token_types):
        """Verifica si el token actual es alguno de los tipos dados."""
        tok = self.current()
        if tok is None:
            return False
        return tok.type in token_types

    def advance(self):
        """Consume y retorna el token actual."""
        tok = self.current()
        if tok is not None:
            self.pos += 1
        return tok

    def expect(self, token_type, value=None):
        """
        Consume el token actual si coincide. Si no, registra un error.
        Retorna el token consumido o None.
        """
        tok = self.current()
        if tok is None:
            # Usar la posicion del ultimo token si existe
            last = self.tokens[-1] if self.tokens else None
            line = last.line if last else 1
            col = last.column if last else 1
            expected = f"'{value}'" if value else token_type
            self.errors.append(ParseError(
                f"Se esperaba {expected} pero se alcanzo el final del archivo",
                line, col))
            return None

        if tok.type != token_type or (value is not None and tok.value != value):
            expected = f"'{value}'" if value else token_type
            found = f"'{tok.value}'"
            self.errors.append(ParseError(
                f"Se esperaba {expected} pero se encontro {found}",
                tok.line, tok.column))
            return None

        self.pos += 1
        return tok

    def error(self, message):
        """Registra un error sintactico en la posicion actual."""
        tok = self.current()
        if tok:
            self.errors.append(ParseError(message, tok.line, tok.column))
        else:
            last = self.tokens[-1] if self.tokens else None
            line = last.line if last else 1
            col = last.column if last else 1
            self.errors.append(ParseError(message, line, col))

    # ------------------------------------------------------------------
    # Recuperacion de errores (Modo Panico)
    # ------------------------------------------------------------------

    def synchronize(self):
        """
        Avanza tokens hasta encontrar un punto de sincronizacion:
        punto y coma, llave de cierre, o inicio de nueva sentencia.
        """
        while self.current() is not None:
            tok = self.current()

            # Si encontramos un punto y coma, lo consumimos y volvemos
            if tok.type == 'DELIM_SEMICOLON':
                self.advance()
                return

            # Si encontramos una llave de cierre, NO la consumimos (la consume el bloque)
            if tok.type == 'DELIM_RBRACE':
                return

            # Si encontramos el inicio de una nueva sentencia, NO lo consumimos
            if tok.type in STATEMENT_STARTERS:
                return

            # Token de inicio de sentencia por identificador (posible asignacion o llamada)
            if tok.type == 'ID':
                return

            self.advance()

    # ------------------------------------------------------------------
    # Metodo de verificacion: es un tipo de dato?
    # ------------------------------------------------------------------

    def is_type_token(self):
        """Verifica si el token actual es un tipo de dato."""
        tok = self.current()
        return tok is not None and tok.type in TYPE_TOKENS

    def parse_type(self):
        """Consume y retorna el nombre del tipo de dato."""
        tok = self.current()
        if tok and tok.type in TYPE_TOKENS:
            self.advance()
            return tok.value
        self.error("Se esperaba un tipo de dato")
        return None

    # ------------------------------------------------------------------
    # Punto de entrada del parser
    # ------------------------------------------------------------------

    def parse(self):
        """
        Punto de entrada principal. Analiza todo el programa.
        Retorna una tupla (ASTNode, list[ParseError]).
        """
        program = ASTNode("Programa", line=1, column=1)

        while self.current() is not None:
            try:
                decl = self.parse_declaration_or_statement()
                if decl is not None:
                    program.add_child(decl)
            except Exception:
                # Recuperacion de ultimo recurso: sincronizar y continuar
                self.synchronize()

        return program, self.errors

    # ------------------------------------------------------------------
    # Declaraciones globales (variables o funciones) y sentencias
    # ------------------------------------------------------------------

    def parse_declaration_or_statement(self):
        """
        Decide si lo que sigue es una declaracion (variable o funcion)
        o una sentencia.
        """
        # Si el token actual es un tipo de dato y el siguiente un identificador
        if self.is_type_token() and self.peek() and self.peek().type == 'ID':
            # Mirar el tercer token para decidir si es funcion o variable
            third = self.peek(2)
            if third and third.type == 'DELIM_LPAREN':
                return self.parse_function_declaration()
            else:
                return self.parse_variable_declaration()

        # Si es un tipo de dato sin identificador despues (error, pero intentamos manejar)
        if self.is_type_token() and (self.peek() is None or self.peek().type != 'ID'):
            # Podria ser una declaracion de variable incompleta
            return self.parse_variable_declaration()

        return self.parse_statement()

    # ------------------------------------------------------------------
    # Declaracion de variables: tipo id [= expr] {, id [= expr]} ;
    # ------------------------------------------------------------------

    def parse_variable_declaration(self):
        """
        Parsea una declaracion de variables, posiblemente multiples en una linea.
        Ejemplo: int a = 1, b, c = 3;
        """
        tok_type = self.current()
        type_name = self.parse_type()
        if type_name is None:
            self.synchronize()
            return None

        node = ASTNode("Declaracion", type_name, tok_type.line, tok_type.column)

        # Parsear la primera variable
        var = self._parse_single_var(type_name)
        if var is None:
            self.synchronize()
            return node
        node.add_child(var)

        # Parsear variables adicionales separadas por coma
        while self.check('DELIM_COMMA'):
            self.advance()  # consumir la coma
            var = self._parse_single_var(type_name)
            if var is None:
                self.synchronize()
                return node
            node.add_child(var)

        # Esperar punto y coma
        if self.expect('DELIM_SEMICOLON', ';') is None:
            self.synchronize()

        return node

    def _parse_single_var(self, type_name):
        """Parsea una variable individual dentro de una declaracion."""
        tok_id = self.current()
        if tok_id is None or tok_id.type != 'ID':
            self.error(f"Se esperaba un identificador despues de '{type_name}'")
            return None

        self.advance()
        var_node = ASTNode("Variable", tok_id.value, tok_id.line, tok_id.column)

        # Verificar si tiene inicializacion
        if self.check('OP_ASSIGN'):
            self.advance()  # consumir el '='
            expr = self.parse_expression()
            if expr is not None:
                var_node.add_child(expr)

        return var_node

    # ------------------------------------------------------------------
    # Declaracion de funciones: tipo nombre(params) { cuerpo }
    # ------------------------------------------------------------------

    def parse_function_declaration(self):
        """
        Parsea una declaracion de funcion completa.
        Ejemplo: int factorial(int n) { ... }
        """
        tok_type = self.current()
        return_type = self.parse_type()
        if return_type is None:
            self.synchronize()
            return None

        tok_name = self.expect('ID')
        if tok_name is None:
            self.synchronize()
            return None

        func_node = ASTNode("DeclaracionFuncion", tok_name.value,
                            tok_type.line, tok_type.column)
        # Guardar el tipo de retorno como metadato
        func_node.return_type = return_type

        # Parsear parametros
        if self.expect('DELIM_LPAREN', '(') is None:
            self.synchronize()
            return func_node

        params_node = ASTNode("Parametros", line=tok_name.line, column=tok_name.column)

        if not self.check('DELIM_RPAREN'):
            param = self._parse_parameter()
            if param:
                params_node.add_child(param)

            while self.check('DELIM_COMMA'):
                self.advance()
                param = self._parse_parameter()
                if param:
                    params_node.add_child(param)

        func_node.add_child(params_node)

        if self.expect('DELIM_RPAREN', ')') is None:
            self.synchronize()
            return func_node

        # Parsear el cuerpo de la funcion (bloque)
        body = self.parse_block()
        if body:
            func_node.add_child(body)

        return func_node

    def _parse_parameter(self):
        """Parsea un parametro de funcion: tipo nombre."""
        tok_type = self.current()
        param_type = self.parse_type()
        if param_type is None:
            return None

        tok_name = self.expect('ID')
        if tok_name is None:
            return None

        param = ASTNode("Parametro", tok_name.value, tok_type.line, tok_type.column)
        param.param_type = param_type
        return param

    # ------------------------------------------------------------------
    # Bloque: { sentencias }
    # ------------------------------------------------------------------

    def parse_block(self):
        """Parsea un bloque delimitado por llaves."""
        tok = self.current()
        if tok is None or tok.type != 'DELIM_LBRACE':
            self.error("Se esperaba '{'")
            self.synchronize()
            return None

        self.advance()  # consumir '{'
        block = ASTNode("Bloque", line=tok.line, column=tok.column)

        while self.current() is not None and not self.check('DELIM_RBRACE'):
            decl = self.parse_declaration_or_statement()
            if decl is not None:
                block.add_child(decl)

        if self.expect('DELIM_RBRACE', '}') is None:
            # No sincronizar aqui para evitar consumir tokens de mas
            pass

        return block

    # ------------------------------------------------------------------
    # Sentencias
    # ------------------------------------------------------------------

    def parse_statement(self):
        """Parsea una sentencia individual."""
        tok = self.current()
        if tok is None:
            return None

        # Sentencia vacia
        if tok.type == 'DELIM_SEMICOLON':
            self.advance()
            return ASTNode("SentenciaVacia", line=tok.line, column=tok.column)

        # Bloque
        if tok.type == 'DELIM_LBRACE':
            return self.parse_block()

        # if
        if tok.type == 'PR_IF':
            return self.parse_if()

        # while
        if tok.type == 'PR_WHILE':
            return self.parse_while()

        # for
        if tok.type == 'PR_FOR':
            return self.parse_for()

        # return
        if tok.type == 'PR_RETURN':
            return self.parse_return()

        # break
        if tok.type == 'PR_BREAK':
            self.advance()
            node = ASTNode("Break", line=tok.line, column=tok.column)
            if self.expect('DELIM_SEMICOLON', ';') is None:
                self.synchronize()
            return node

        # continue
        if tok.type == 'PR_CONTINUE':
            self.advance()
            node = ASTNode("Continue", line=tok.line, column=tok.column)
            if self.expect('DELIM_SEMICOLON', ';') is None:
                self.synchronize()
            return node

        # else sin if
        if tok.type == 'PR_ELSE':
            self.error("'else' sin 'if' correspondiente")
            self.advance()
            # Intentar parsear lo que sigue al else para recuperar
            self.parse_statement()
            return None

        # Sentencia de expresion (asignacion, llamada, etc.)
        return self.parse_expression_statement()

    # ------------------------------------------------------------------
    # Sentencias de control
    # ------------------------------------------------------------------

    def parse_if(self):
        """Parsea: if (condicion) sentencia [else sentencia]"""
        tok = self.advance()  # consumir 'if'
        node = ASTNode("If", line=tok.line, column=tok.column)

        # Condicion entre parentesis
        if self.expect('DELIM_LPAREN', '(') is None:
            self.synchronize()
            return node

        cond = self.parse_expression()
        if cond:
            node.add_child(cond)

        if self.expect('DELIM_RPAREN', ')') is None:
            self.synchronize()
            return node

        # Sentencia del if (puede ser bloque o sentencia simple)
        then_stmt = self.parse_statement()
        if then_stmt:
            node.add_child(then_stmt)

        # Parte else (opcional)
        if self.check('PR_ELSE'):
            self.advance()  # consumir 'else'
            else_stmt = self.parse_statement()
            if else_stmt:
                node.add_child(else_stmt)

        return node

    def parse_while(self):
        """Parsea: while (condicion) sentencia"""
        tok = self.advance()  # consumir 'while'
        node = ASTNode("While", line=tok.line, column=tok.column)

        if self.expect('DELIM_LPAREN', '(') is None:
            self.synchronize()
            return node

        # La condicion puede estar vacia para un while infinito? No segun la gramatica.
        # Pero la parsearemos y si esta vacia dara error naturalmente.
        cond = self.parse_expression()
        if cond:
            node.add_child(cond)

        if self.expect('DELIM_RPAREN', ')') is None:
            self.synchronize()
            return node

        body = self.parse_statement()
        if body:
            node.add_child(body)

        return node

    def parse_for(self):
        """
        Parsea: for (init; condicion; paso) sentencia
        Las tres partes son opcionales.
        """
        tok = self.advance()  # consumir 'for'
        node = ASTNode("For", line=tok.line, column=tok.column)

        if self.expect('DELIM_LPAREN', '(') is None:
            self.synchronize()
            return node

        # Inicializacion (puede ser declaracion de variable o expresion, o vacia)
        if self.check('DELIM_SEMICOLON'):
            node.add_child(ASTNode("SentenciaVacia", line=tok.line, column=tok.column))
            self.advance()
        elif self.is_type_token():
            init = self.parse_variable_declaration()
            if init:
                node.add_child(init)
            # La declaracion de variable ya consume el ';'
        else:
            init_expr = self.parse_expression()
            if init_expr:
                node.add_child(init_expr)
            if self.expect('DELIM_SEMICOLON', ';') is None:
                self.synchronize()
                return node

        # Condicion (opcional)
        if self.check('DELIM_SEMICOLON'):
            node.add_child(ASTNode("SentenciaVacia", line=tok.line, column=tok.column))
            self.advance()
        else:
            cond = self.parse_expression()
            if cond:
                node.add_child(cond)
            if self.expect('DELIM_SEMICOLON', ';') is None:
                self.synchronize()
                return node

        # Paso (opcional)
        if self.check('DELIM_RPAREN'):
            node.add_child(ASTNode("SentenciaVacia", line=tok.line, column=tok.column))
        else:
            step = self.parse_expression()
            if step:
                node.add_child(step)

        if self.expect('DELIM_RPAREN', ')') is None:
            self.synchronize()
            return node

        # Cuerpo
        body = self.parse_statement()
        if body:
            node.add_child(body)

        return node

    def parse_return(self):
        """Parsea: return [expresion] ;"""
        tok = self.advance()  # consumir 'return'
        node = ASTNode("Return", line=tok.line, column=tok.column)

        # Si no hay punto y coma inmediatamente, hay una expresion de retorno
        if not self.check('DELIM_SEMICOLON'):
            expr = self.parse_expression()
            if expr:
                node.add_child(expr)

        if self.expect('DELIM_SEMICOLON', ';') is None:
            self.synchronize()

        return node

    # ------------------------------------------------------------------
    # Sentencia de expresion: expresion ;
    # ------------------------------------------------------------------

    def parse_expression_statement(self):
        """Parsea una sentencia que consiste en una expresion seguida de ';'."""
        tok = self.current()
        if tok is None:
            return None

        expr = self.parse_expression()
        if expr is None:
            self.error(f"Se esperaba una sentencia pero se encontro '{tok.value}'")
            self.synchronize()
            return None

        node = ASTNode("SentenciaExpresion", line=expr.line, column=expr.column)
        node.add_child(expr)

        if self.expect('DELIM_SEMICOLON', ';') is None:
            self.synchronize()

        return node

    # ------------------------------------------------------------------
    # Expresiones con precedencia
    # ------------------------------------------------------------------

    def parse_expression(self):
        """
        Punto de entrada para parsear expresiones.
        Maneja la asignacion como la operacion de menor precedencia (asociativa a la derecha).
        """
        return self.parse_assignment()

    def parse_assignment(self):
        """
        Asignacion (asociativa a la derecha):
        assignment -> equality ('=' assignment)?
        """
        left = self.parse_equality()
        if left is None:
            return None

        if self.check('OP_ASSIGN'):
            tok_op = self.advance()  # consumir '='
            # Solo se puede asignar a un identificador
            if left.node_type != 'Identificador':
                self.error("El lado izquierdo de una asignacion debe ser una variable")
                # Intentar parsear el lado derecho de todas formas
                right = self.parse_assignment()
                return left
            right = self.parse_assignment()  # recursivo para asociatividad a la derecha
            if right is None:
                self.error("Se esperaba una expresion despues de '='")
                return left
            assign_node = ASTNode("Asignacion", left.value, tok_op.line, tok_op.column)
            assign_node.add_child(right)
            return assign_node

        return left

    def parse_equality(self):
        """
        Igualdad (asociativa a la izquierda):
        equality -> relational (('==' | '!=') relational)*
        """
        left = self.parse_relational()
        if left is None:
            return None

        while self.check('OP_REL') and self.current().value in ('==', '!='):
            tok_op = self.advance()
            right = self.parse_relational()
            if right is None:
                self.error(f"Se esperaba una expresion despues de '{tok_op.value}'")
                return left
            node = ASTNode("OpBinaria", tok_op.value, tok_op.line, tok_op.column)
            node.add_child(left)
            node.add_child(right)
            left = node

        return left

    def parse_relational(self):
        """
        Relacional (asociativa a la izquierda):
        relational -> additive (('<' | '>' | '<=' | '>=') additive)*
        """
        left = self.parse_additive()
        if left is None:
            return None

        while self.check('OP_REL') and self.current().value in ('<', '>', '<=', '>='):
            tok_op = self.advance()
            right = self.parse_additive()
            if right is None:
                self.error(f"Se esperaba una expresion despues de '{tok_op.value}'")
                return left
            node = ASTNode("OpBinaria", tok_op.value, tok_op.line, tok_op.column)
            node.add_child(left)
            node.add_child(right)
            left = node

        return left

    def parse_additive(self):
        """
        Aditivo (asociativa a la izquierda):
        additive -> multiplicative (('+' | '-') multiplicative)*
        """
        left = self.parse_multiplicative()
        if left is None:
            return None

        while self.check('OP_ARIT') and self.current().value in ('+', '-'):
            tok_op = self.advance()
            right = self.parse_multiplicative()
            if right is None:
                self.error(f"Se esperaba una expresion despues de '{tok_op.value}'")
                return left
            node = ASTNode("OpBinaria", tok_op.value, tok_op.line, tok_op.column)
            node.add_child(left)
            node.add_child(right)
            left = node

        return left

    def parse_multiplicative(self):
        """
        Multiplicativo (asociativa a la izquierda):
        multiplicative -> unary (('*' | '/') unary)*
        """
        left = self.parse_unary()
        if left is None:
            return None

        while self.check('OP_ARIT') and self.current().value in ('*', '/'):
            tok_op = self.advance()
            right = self.parse_unary()
            if right is None:
                self.error(f"Se esperaba una expresion despues de '{tok_op.value}'")
                return left
            node = ASTNode("OpBinaria", tok_op.value, tok_op.line, tok_op.column)
            node.add_child(left)
            node.add_child(right)
            left = node

        return left

    def parse_unary(self):
        """
        Unario:
        unary -> '-' unary | primary
        """
        if self.check('OP_ARIT') and self.current().value == '-':
            tok_op = self.advance()
            operand = self.parse_unary()
            if operand is None:
                self.error("Se esperaba una expresion despues de '-'")
                return None
            node = ASTNode("OpUnaria", '-', tok_op.line, tok_op.column)
            node.add_child(operand)
            return node

        return self.parse_primary()

    def parse_primary(self):
        """
        Primario:
        primary -> INT_LITERAL | FLOAT_LITERAL | STRING_LITERAL
                 | 'true' | 'false'
                 | ID ['(' argumentos ')']
                 | '(' expresion ')'
        """
        tok = self.current()
        if tok is None:
            self.error("Se esperaba una expresion pero se alcanzo el final del archivo")
            return None

        # Literal entero
        if tok.type == 'INT_LITERAL':
            self.advance()
            return ASTNode("Entero", tok.value, tok.line, tok.column)

        # Literal flotante
        if tok.type == 'FLOAT_LITERAL':
            self.advance()
            return ASTNode("Flotante", tok.value, tok.line, tok.column)

        # Literal cadena
        if tok.type == 'STRING_LITERAL':
            self.advance()
            return ASTNode("Cadena", tok.value, tok.line, tok.column)

        # Booleanos
        if tok.type in ('PR_TRUE', 'PR_FALSE'):
            self.advance()
            return ASTNode("Booleano", tok.value, tok.line, tok.column)

        # Identificador (variable o llamada a funcion)
        if tok.type == 'ID':
            self.advance()
            # Verificar si es una llamada a funcion
            if self.check('DELIM_LPAREN'):
                return self._parse_function_call(tok)
            return ASTNode("Identificador", tok.value, tok.line, tok.column)

        # Expresion entre parentesis
        if tok.type == 'DELIM_LPAREN':
            self.advance()  # consumir '('
            expr = self.parse_expression()
            if self.expect('DELIM_RPAREN', ')') is None:
                self.synchronize()
            return expr

        # Si llegamos aqui, no se reconoce la expresion
        self.error(f"Se esperaba una expresion pero se encontro '{tok.value}'")
        self.advance()  # consumir el token problematico para evitar ciclo infinito
        return None

    def _parse_function_call(self, name_tok):
        """Parsea una llamada a funcion: nombre(arg1, arg2, ...)"""
        call_node = ASTNode("Llamada", name_tok.value, name_tok.line, name_tok.column)

        self.advance()  # consumir '('

        # Parsear argumentos
        if not self.check('DELIM_RPAREN'):
            arg = self.parse_expression()
            if arg:
                call_node.add_child(arg)

            while self.check('DELIM_COMMA'):
                self.advance()  # consumir ','
                arg = self.parse_expression()
                if arg:
                    call_node.add_child(arg)

        if self.expect('DELIM_RPAREN', ')') is None:
            self.synchronize()

        return call_node
