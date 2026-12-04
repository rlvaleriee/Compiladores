"""
MODULO: main.py
PROYECTO FINAL: COMPILADORES
Compilador Completo (Fases 1, 2, 3 y 4).
Punto de entrada por linea de comandos.
Uso: python main.py <archivo_fuente> [--tokens] [--ast] [--cuadruplos] [--asm]
"""

import sys
import os
from lexer import Lexer
from sintactico import Parser, print_ast
from semantico import SemanticAnalyzer, print_symbol_table
from intermedio import IntermediateCodeGenerator, print_intermediate_code, print_quadruples_table
from mips import MIPSGenerator


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Procesar argumentos de linea de comandos
    args = sys.argv[1:]
    if not args:
        print("Uso: python main.py <archivo_fuente> [--tokens] [--ast] [--cuadruplos] [--asm]")
        return 1

    # Separar opciones de la ruta del archivo
    flags = {arg for arg in args if arg.startswith("--")}
    files = [arg for arg in args if not arg.startswith("--")]

    if not files:
        print("Error: Debe especificar la ruta de un archivo fuente.")
        return 1

    ruta = files[0]

    try:
        with open(ruta, "r", encoding="utf-8") as f:
            codigo = f.read()
    except FileNotFoundError:
        print(f"Error: no se encontro el archivo '{ruta}'.")
        return 1
    except (OSError, UnicodeDecodeError) as e:
        print(f"Error al leer el archivo '{ruta}': {e}")
        return 1

    show_tokens = "--tokens" in flags
    show_ast = "--ast" in flags
    show_quads = "--cuadruplos" in flags
    show_asm = "--asm" in flags

    # =========================================================================
    # FASE 1: ANALISIS LEXICO
    # =========================================================================
    lexer = Lexer(codigo)
    tokens, lexical_errors = lexer.tokenize()

    if show_tokens:
        print("=== ANALISIS LEXICO (TOKENS) ===")
        for t in tokens:
            lexema = f"'{t.value}'"
            print(f"[TOKEN] Tipo: {t.type:<16}| Lexema: {lexema:<14}| "
                  f"Posicion: [Linea {t.line}, Col {t.column}]")

    for e in lexical_errors:
        print(f"[ERROR LEXICO] {e.message} '{e.char}' en "
              f"Posicion: [Linea {e.line}, Col {e.column}]")

    # =========================================================================
    # FASE 2: ANALISIS SINTACTICO
    # =========================================================================
    parser = Parser(tokens)
    ast, parse_errors = parser.parse()

    for e in parse_errors:
        print(e)

    # Si hay errores sintacticos o lexicos, reportar y detener
    if lexical_errors or parse_errors:
        print(f"\nErrores lexicos: {len(lexical_errors)}")
        print(f"Errores sintacticos: {len(parse_errors)}")
        print("Analisis semantico omitido: corrija primero los errores anteriores.")
        print(f"Resultado: {len(lexical_errors) + len(parse_errors)} error(es) encontrados")
        return 1

    # =========================================================================
    # FASE 3: ANALISIS SEMANTICO
    # =========================================================================
    print("=== ANALISIS SEMANTICO ===")
    analyzer = SemanticAnalyzer()
    semantic_errors, semantic_warnings, sym_table = analyzer.analyze(ast)

    if show_ast:
        print("\n=== ARBOL DE SINTAXIS ABSTRACTA (AST) ===")
        print_ast(ast)

    for w in semantic_warnings:
        print(w)

    for e in semantic_errors:
        print(e)

    if semantic_errors:
        print()
        print_symbol_table(sym_table)
        print(f"\nErrores semanticos: {len(semantic_errors)}")
        print(f"Resultado: {len(semantic_errors)} error(es) encontrados")
        return 1

    print("Analisis semantico completado sin errores.\n")
    print_symbol_table(sym_table)

    # =========================================================================
    # FASE 4 (PARTE A): CODIGO INTERMEDIO
    # =========================================================================
    ic_gen = IntermediateCodeGenerator(sym_table)
    quads = ic_gen.generate(ast)
    print()
    print_intermediate_code(quads)

    if show_quads:
        print()
        print_quadruples_table(quads)

    # =========================================================================
    # FASE 4 (PARTE B): ENSAMBLADOR MIPS
    # =========================================================================
    print("\n=== CODIGO MIPS ===")
    mips_gen = MIPSGenerator(quads, ic_gen.function_info, ic_gen.global_vars)
    asm_code = mips_gen.generate()

    # Guardar archivo .asm junto al archivo fuente
    base_name = os.path.splitext(ruta)[0]
    asm_path = base_name + ".asm"
    try:
        with open(asm_path, "w", encoding="utf-8") as f:
            f.write(asm_code)
    except OSError as e:
        print(f"Error al escribir archivo ensamblador '{asm_path}': {e}")
        return 1

    line_count = len(asm_code.splitlines())
    print(f"Ensamblador generado: {asm_path} ({line_count} lineas)")
    print(f"Para ejecutarlo:  java -jar Mars4_5.jar nc {asm_path}\n")

    if show_asm:
        print("--- Codigo Ensamblador MIPS ---")
        print(asm_code)

    print("Resultado: COMPILACION EXITOSA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
