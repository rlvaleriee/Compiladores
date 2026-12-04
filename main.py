"""Punto de entrada del compilador: fases 1 y 2."""
import argparse
import sys
from lexer import Lexer
from sintactico import Parser


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Compilador - Fases 1 y 2')
    parser.add_argument('ruta')
    parser.add_argument('--tokens', action='store_true')
    parser.add_argument('--ast', action='store_true')
    args = parser.parse_args()
    try:
        with open(args.ruta, encoding='utf-8') as f:
            codigo = f.read()
    except (OSError, UnicodeError) as e:
        print(f'Error al leer el archivo: {e}')
        return 1

    tokens, errores = Lexer(codigo).tokenize()
    print('=== FASE 1: ANALISIS LEXICO ===')
    eventos = [(t.line, t.column, 0, t) for t in tokens] + [(e.line, e.column, 1, e) for e in errores]
    for linea, columna, tipo, obj in sorted(eventos, key=lambda x: x[:3]):
        if tipo == 1:
            print(f'[ERROR LEXICO] {obj.message} {obj.char!r} [Linea {linea}, Col {columna}]')
        elif args.tokens or not args.ast:
            print(f'[TOKEN] {obj.type:<16} {obj.value!r} [Linea {linea}, Col {columna}]')
    print(f'Resumen: {len(tokens)} tokens, {len(errores)} errores lexicos.')

    print('\n=== FASE 2: ANALISIS SINTACTICO ===')
    try:
        ast, errores_sint = Parser(tokens).analizar()
        for e in errores_sint:
            print(f'[ERROR SINTACTICO] {e.mensaje} [Linea {e.linea}, Col {e.columna}]')
        if not errores and not errores_sint:
            print('=== AST ===')
            ast.imprimir()
            print('Analisis sintactico exitoso.')
            return 0
        print(f'Resumen: {len(errores_sint)} errores sintacticos.')
    except RecursionError:
        print('[ERROR SINTACTICO] Anidamiento excesivo.')
    return 1


if __name__ == '__main__':
    sys.exit(main())
