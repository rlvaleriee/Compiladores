# Gramatica Formal del Lenguaje (Fase 2: Analisis Sintactico)

## 1. Gramatica en Notacion EBNF

```ebnf
Programa             ::= ( DeclaracionVariable | DeclaracionFuncion | Sentencia )*

Tipo                 ::= 'int' | 'float' | 'string' | 'char' | 'bool' | 'void'

DeclaracionVariable  ::= Tipo VariableDecl ( ',' VariableDecl )* ';'
VariableDecl         ::= ID ( '=' Expresion )?

DeclaracionFuncion   ::= Tipo ID '(' Parametros? ')' Bloque
Parametros           ::= Parametro ( ',' Parametro )*
Parametro            ::= Tipo ID

Bloque               ::= '{' ( DeclaracionVariable | Sentencia )* '}'

Sentencia            ::= SentenciaVacia
                       | Bloque
                       | SentenciaIf
                       | SentenciaWhile
                       | SentenciaFor
                       | SentenciaReturn
                       | SentenciaBreak
                       | SentenciaContinue
                       | SentenciaExpresion

SentenciaVacia       ::= ';'
SentenciaIf          ::= 'if' '(' Expresion ')' Sentencia ( 'else' Sentencia )?
SentenciaWhile       ::= 'while' '(' Expresion ')' Sentencia
SentenciaFor         ::= 'for' '(' ( DeclaracionVariable | Expresion )? ';' Expresion? ';' Expresion? ')' Sentencia
SentenciaReturn      ::= 'return' Expresion? ';'
SentenciaBreak       ::= 'break' ';'
SentenciaContinue    ::= 'continue' ';'
SentenciaExpresion   ::= Expresion ';'

Expresion            ::= Asignacion
Asignacion           ::= Igualdad ( '=' Asignacion )?
Igualdad             ::= Relacional ( ( '==' | '!=' ) Relacional )*
Relacional           ::= Aditiva ( ( '<' | '>' | '<=' | '>=' ) Aditiva )*
Aditiva              ::= Multiplicativa ( ( '+' | '-' ) Multiplicativa )*
Multiplicativa       ::= Unaria ( ( '*' | '/' ) Unaria )*
Unaria               ::= '-' Unaria | Primaria
Primaria             ::= INT_LITERAL
                       | FLOAT_LITERAL
                       | STRING_LITERAL
                       | 'true'
                       | 'false'
                       | ID ( '(' Argumentos? ')' )?
                       | '(' Expresion ')'

Argumentos           ::= Expresion ( ',' Expresion )*
```

---

## 2. Precedencia y Asociatividad de Operadores

| Nivel | Operador | Descripcion | Asociatividad |
|---|---|---|---|
| 1 (Menor) | `=` | Asignacion | Derecha a Izquierda |
| 2 | `==`, `!=` | Igualdad y Desigualdad | Izquierda a Derecha |
| 3 | `<`, `>`, `<=`, `>=` | Operadores Relacionales | Izquierda a Derecha |
| 4 | `+`, `-` | Suma y Resta | Izquierda a Derecha |
| 5 | `*`, `/` | Multiplicacion y Division | Izquierda a Derecha |
| 6 (Mayor) | `-` (unario), `()` | Negacion aritmetica y Agrupacion | Derecha a Izquierda (unario) |

---

## 3. Estrategia de Recuperacion de Errores (Modo Panico)

El analizador sintactico implementa recuperacion en Modo Panico para no detenerse ante el primer error sintactico y continuar procesando el resto del archivo:

1. **Deteccion del error**: Al encontrar un token inesperado o faltante, se instancia un `ParseError` con la linea y columna exactas, indicando que se esperaba y que se encontro.
2. **Descarte de tokens hasta sincronizacion**:
   - Se avanzan los tokens hasta encontrar un delimitador de fin de sentencia (`;`), consumiendolo para reanudar el analisis con la siguiente instruccion.
   - Si se encuentra una llave de cierre (`}`), no se consume directamente para permitir que el bloque que la contiene maneje su propio cierre de ambito.
   - Si se encuentra una palabra reservada de inicio de sentencia (`if`, `while`, `for`, `return`, `int`, `float`, `string`, `void`, etc.) o un identificador en posicion de sentencia, se detiene el descarte y se retoma el parsing en ese punto.
