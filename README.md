# Proyecto Final de Compiladores

Compilador para un lenguaje tipo C, escrito en Python puro (sin PLY, ANTLR, Flex
ni otras librerías de análisis). Recibe un archivo fuente, lo analiza, genera
código intermedio y produce un archivo `.asm` que se ejecuta en el simulador MARS 4.5.
Incluye además una interfaz gráfica interactiva (`gui.py`) en Tkinter.

## Integrantes

- **Violeta Sofia Martinez Puente**
- **Dalila Astrid Murcia Medina**
- **Marelin Valeriana Romualdo Leonor**
- **Lucio Luke Landero**

## Manual de usuario

### Requisitos

- Python 3.8 o superior (no hay dependencias externas).
- Java 8 o superior y `Mars4_5.jar` para ejecutar el ensamblador.

### Compilar un programa

```bash
python main.py tests/caso_valido.txt
```

Esto ejecuta todas las fases y, si no hay errores, genera `tests/caso_valido.asm`
junto al archivo fuente. El programa termina con código `0` si no hubo errores y `1` si los hubo.

Opciones (se pueden combinar):

| Opción          | Qué imprime además                                  |
|-----------------|-----------------------------------------------------|
| `--tokens`      | La lista de tokens (Fase 1)                          |
| `--ast`         | El árbol de sintaxis abstracta decorado con tipos    |
| `--cuadruplos`  | La tabla de cuádruplos (Fase 4, parte A)             |
| `--asm`         | El ensamblador MIPS generado (Fase 4, parte B)       |

Para abrir la interfaz gráfica:

```bash
python gui.py
```

### Ejecutar en MARS

Desde consola:

```bash
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

`nc` evita que MARS imprima su aviso de copyright, así solo se ve la salida del programa.

Desde la interfaz gráfica: abrir `Mars4_5.jar`, *File > Open* el archivo `.asm`,
presionar *Assemble* (F3) y luego *Run* (F5). La salida aparece en la pestaña *Run I/O*.

## Estructura

```
main.py          Punto de entrada: ejecuta todas las fases en orden
gui.py           Interfaz gráfica de usuario (Tkinter)
lexer.py         Fase 1: analizador léxico
sintactico.py    Fase 2: parser descendente recursivo + AST
semantico.py     Fase 3: tabla de símbolos con ámbitos + verificación de tipos
intermedio.py    Fase 4A: código de tres direcciones con cuádruplos
mips.py          Fase 4B: generador de ensamblador MIPS para MARS
GRAMATICA.md     Gramática en EBNF, precedencia y estrategia de recuperación
README.md        Documentación completa del proyecto
tests/
  caso_valido.txt              Promedio de 3 notas con funciones
  caso_valido.asm              Ensamblador generado para caso_valido.txt
  caso_recursion.txt           Función recursiva (Factorial) dentro de un ciclo while
  caso_recursion.asm           Ensamblador generado para caso_recursion.txt
  caso_error_division.txt      Provoca una división entre cero en tiempo de ejecución
  caso_error_division.asm      Ensamblador generado para caso_error_division.txt
  caso_ejemplo_a.txt           Ejemplo A de código intermedio con promociones itof
  caso_valido_expresiones.txt  Precedencia, asociatividad y paréntesis
  caso_valido_control.txt      Estructuras de control anidadas (if, while, for)
  caso_valido_funciones.txt    Funciones, parámetros y llamadas anidadas
  caso_valido_semantico.txt    Promoción int -> float, ámbitos y concatenación
  caso_completo_fase2.txt      Programa completo de referencia (Fase 2)
  caso_error.txt               Errores léxicos intencionales
  caso_error_sintactico.txt    Errores sintácticos intencionales (modo pánico)
  caso_error_semantico.txt     Errores semánticos intencionales
  capturas/                    Capturas de MARS ejecutando los tres casos principales
```

## Resumen de las fases

```
código fuente ──[lexer]──> tokens ──[sintactico]──> AST ──[semantico]──> AST decorado + tabla de símbolos
              ──[intermedio]──> cuádruplos ──[mips]──> programa.asm ──> MARS
```

| Fase | Entrada | Salida | Errores que detecta |
|------|---------|--------|---------------------|
| 1. Léxico | Texto del programa | Lista de tokens | Carácter no reconocido, número mal formado, cadena o comentario sin cerrar |
| 2. Sintáctico | Tokens | AST | Tokens faltantes o inesperados (recupera en modo pánico) |
| 3. Semántico | AST | AST con tipos + tabla de símbolos | Variables/funciones no declaradas, redeclaraciones, tipos incompatibles, argumentos, return |
| 4A. Intermedio | AST decorado | Cuádruplos (tres direcciones) | — |
| 4B. MIPS | Cuádruplos | Archivo `.asm` | División entre cero, recursión infinita y función sin return (en ejecución) |

Cada fase solo corre si las anteriores terminaron sin errores.

## Fase 1: Análisis léxico

`lexer.py` implementa el analizador léxico con el módulo nativo `re`:
todos los patrones se combinan en una sola expresión regular con grupos
etiquetados, en orden de prioridad, y `tokenize()` recorre las coincidencias
actualizando línea y columna (también dentro de comentarios multilínea).

| Categoría               | Tipo de token                                                    |
|-------------------------|------------------------------------------------------------------|
| Palabras reservadas     | `PR_INT PR_FLOAT PR_CHAR PR_STRING PR_BOOL PR_VOID PR_IF PR_ELSE PR_WHILE PR_FOR PR_RETURN PR_BREAK PR_CONTINUE PR_TRUE PR_FALSE` |
| Identificadores         | `ID`                                                             |
| Literales               | `INT_LITERAL FLOAT_LITERAL STRING_LITERAL`                       |
| Operadores              | `OP_ARIT (+ - * /)`, `OP_REL (== != < > <= >=)`, `OP_ASSIGN (=)` |
| Delimitadores           | `DELIM_LPAREN DELIM_RPAREN DELIM_LBRACE DELIM_RBRACE DELIM_COMMA DELIM_SEMICOLON` |
| Ignorados               | espacios, tabulaciones, saltos de línea, `// ...`, `/* ... */`   |

Errores léxicos detectados (el análisis continúa después de cada uno):
carácter no reconocido, número mal formado, cadena sin cerrar y comentario multilínea sin cerrar.

```
[TOKEN] Tipo: PR_INT          | Lexema: 'int'         | Posicion: [Linea 1, Col 1]
[ERROR LEXICO] Carácter no reconocido '$' en Posicion: [Linea 1, Col 14]
```

## Fase 2: Análisis sintáctico

Parser **descendente recursivo** escrito a mano: cada regla de la gramática
(`GRAMATICA.md`) es un método de la clase `Parser`. Se usa así:
`ast, errores = Parser(tokens).parse()`.

Consume la lista de tokens del lexer y construye un **Árbol de Sintaxis Abstracta (AST)**
con la línea y columna de origen en cada nodo, que sirve de entrada para el análisis semántico.

Construcciones soportadas: declaraciones de variables (múltiples y con
inicialización), funciones con parámetros, llamadas a funciones, `if/else`,
`while`, `for`, `return`, `break`, `continue`, bloques `{ }`, sentencia vacía `;`
y expresiones con precedencia y asociatividad correcta.

Ante un error, se reporta con su posición y el parser se **recupera en modo
pánico** (descarta tokens hasta `;`, `}` o el inicio de otra sentencia)
para seguir encontrando errores en la misma ejecución.

### Ejemplo de salida con errores (`tests/caso_error_sintactico.txt`)

```
[ERROR SINTACTICO] Se esperaba ';' pero se encontro 'int' en Posicion: [Linea 4, Col 1]
[ERROR SINTACTICO] Se esperaba una expresion pero se encontro ';' en Posicion: [Linea 4, Col 9]
[ERROR SINTACTICO] Se esperaba ')' pero se encontro '{' en Posicion: [Linea 7, Col 15]
...
Errores sintacticos: 16
```

### Ejemplo de AST (`--ast`)

Con la opción `--ast`, los nodos de expresión muestran además su tipo calculado en la Fase 3:

```
Declaracion: int
└── Variable: nota1 [int]
    └── Entero: 8 [int]
```

## Fase 3: Análisis semántico

`semantico.py` recorre el AST con un método `visit_<Tipo>` por cada tipo de
nodo. Solo se ejecuta si no hubo errores léxicos ni sintácticos.

**Ámbitos.** La `SymbolTable` es una pila: global → función (parámetros y
variables del cuerpo comparten ámbito) → cada bloque `{ }` y cada `for`. La
búsqueda va del ámbito actual hacia afuera, así que una variable interna puede
ocultar a una externa. Las funciones se registran antes de analizar su cuerpo
para permitir recursión. `imprimir(...)` es predefinida, variádica y `void`.

**Reglas de tipos.**

| Operación                  | Resultado                                           |
|----------------------------|-----------------------------------------------------|
| `int op int` (`+ - * /`)   | `int`                                               |
| `int op float`             | `float` (promoción)                                 |
| `string + string`          | `string` (concatenación)                            |
| relacionales / igualdad    | `int`; strings solo con `==` y `!=`                 |
| `float x = 1;`             | válido (promoción)                                  |
| `int x = 1.5;`             | error (pérdida de precisión)                        |

**Verificaciones y advertencias.** Implementa las 6 verificaciones obligatorias,
las verificaciones adicionales (condición no numérica, argumentos incompatibles,
uso de `void` en expresiones, `return` incompatible, uso incorrecto de variable/función)
y advertencias (`[ADVERTENCIA]`) para variables no usadas y división entre constante `0`.

**Errores en cascada.** Una expresión con error toma el tipo `error`, y las
operaciones con `error` no reportan nada más.

```
=== ANALISIS SEMANTICO ===
[ERROR SEMANTICO] Variable 'cantidad' no declarada en Posicion: [Linea 17, Col 22]
[ERROR SEMANTICO] La funcion 'duplicar' espera 1 argumento(s) pero recibio 2 en Posicion: [Linea 20, Col 5]

=== TABLA DE SIMBOLOS ===
Nombre    | Categoría | Tipo     | Ámbito   | Línea
----------+-----------+----------+----------+-------
duplicar  | funcion   | int(int) | global   | 5
n         | parametro | int      | duplicar | 5
```

## Fase 4, parte A: Código intermedio

`intermedio.py` recorre el AST decorado y genera código de tres direcciones,
guardado como cuádruplos `(op, arg1, arg2, resultado)`. Usa el tipo que calculó
la Fase 3 (`node.expr_type`) para insertar las conversiones `itof`. Las variables que
ocultan a otra con el mismo nombre se renombran (`limite` -> `limite.1`).
Además implementa **plegado de constantes** en tiempo de compilación (ej. `2 * 3` -> `6`
y concatenación de literales de cadena).

### Conjunto de instrucciones

| Cuádruplo | Tres direcciones | Significado |
|-----------|------------------|-------------|
| `(=, a, -, x)` | `x = a` | Copia / asignación |
| `(op, a, b, t)` con `+ - * /` | `t = a op b` | Operación aritmética |
| `(op, a, b, t)` con `< > <= >= == !=` | `t = a op b` | Comparación (1 verdadero, 0 falso) |
| `(neg, a, -, t)` | `t = -a` | Menos unario |
| `(itof, a, -, t)` | `t = (float) a` | Conversión implícita int -> float |
| `(label, -, -, L)` | `L:` | Etiqueta |
| `(goto, -, -, L)` | `goto L` | Salto incondicional |
| `(if_false, a, -, L)` | `if_false a goto L` | Salta a L si a vale 0 |
| `(param, a, -, -)` | `param a` | Pasa un argumento |
| `(call, f, n, t)` | `t = call f, n` | Llama a f con n argumentos |
| `(return, a, -, -)` | `return a` | Retorna (a es opcional) |
| `(func, f, params, -)` | `func f(p1, p2):` | Inicio de una función |
| `(end_func, -, -, -)` | `end_func` | Fin de una función |
| `(halt, -, -, -)` | `halt` | Fin del programa |

### Ejemplo comentado

Fragmento de `tests/caso_valido.txt` y su código intermedio:

```c
int promedio(int n1, int n2, int n3) {
    return (n1 + n2 + n3) / 3;
}

int aprobado(int nota) {
    if (nota >= 6) return 1;
    return 0;
}
```

```
   0: call main, 0              # el código global solo llama a main
   1: halt                      # y termina el programa
   2: func promedio(n1, n2, n3):
   3:     t1 = n1 + n2          # cada operación usa un temporal nuevo
   4:     t2 = t1 + n3          # la suma se asocia de izquierda a derecha
   5:     t3 = t2 / 3
   6:     return t3
   7: end_func
   8: func aprobado(nota):
   9:     t4 = nota >= 6        # la comparación deja 1 o 0
  10:     if_false t4 goto L1   # si es falsa, salta el "then"
  11:     return 1
  12: L1:
  13:     return 0
  14: end_func
  ...
  19:     param nota1           # primero se evalúan los argumentos,
  20:     param nota2           # luego se pasan en orden
  21:     param nota3
  22:     t5 = call promedio, 3 # el resultado queda en t5
  23:     prom = t5
```

## Fase 4, parte B: Código objeto (MIPS)

`mips.py` traduce cada cuádruplo a MIPS32 y guarda el resultado en
`<archivo>.asm`. Cada cuádruplo aparece como comentario `# ...` antes de sus instrucciones.

### Modelo de memoria

- Variables globales en `.data` con etiqueta `g_<nombre>` (`.word` para `int`/`string`, `.double` para `float`); los textos de `imprimir` como `.asciiz`.
- Locales, parámetros y temporales en el registro de activación, direccionados desde `$fp`.
- Cada valor ocupa 8 bytes (soporta tanto `int` de 4 bytes como `double` de 8 bytes).
- Incluye **soporte de `float` en doble precisión** (`$f0`/`$f2`/`$f12`, `l.d`, `s.d`, `add.d`, `sub.d`, `mul.d`, `div.d`, `c.lt.d`/`bc1t`, `mtc1` + `cvt.d.w`, `syscall 3`), **soporte de `string`** (`__concat` con `sbrk` y `__strequal`) y **optimización mirilla (peephole)** para eliminar pares redundantes `sw`/`lw` y `s.d`/`l.d`.

### Convención de llamadas y registro de activación

- `param a`: reserva 8 bytes en la pila (`$sp -= 8`) y guarda el valor.
- `call f, n`: `jal f_<nombre>`; al regresar libera los argumentos (`$sp += 8*n`) y toma el resultado de `$v0` (o `$f0` si retorna `float`).
- `return a`: deja el valor en `$v0` (o `$f0`) y salta al epílogo `f_<nombre>_ret`, que restaura `$sp`, `$fp` y `$ra` y hace `jr $ra`.

Prólogo de cada función:

```asm
addi $sp, $sp, -16
sw   $ra, 8($sp)
sw   $fp, 0($sp)
move $fp, $sp
addi $sp, $sp, -8*L      # L = locales + temporales de la función
```

Registro de activación de `promedio(n1, n2, n3)` (direcciones altas arriba):

```
            ┌──────────────────────────┐
 $fp + 32   │ n1  (parámetro 0)        │  ┐
 $fp + 24   │ n2  (parámetro 1)        │  │ los pone el llamador con "param"
 $fp + 16   │ n3  (parámetro 2)        │  ┘
            ├──────────────────────────┤
 $fp + 8    │ $ra guardado             │  ┐ prólogo
 $fp + 0    │ $fp del llamador         │  ┘ <── $fp
            ├──────────────────────────┤
 $fp - 8    │ t1                       │  ┐
 $fp - 16   │ t2                       │  │ locales y temporales
 $fp - 24   │ t3                       │  ┘ <── $sp
            └──────────────────────────┘
```

En general: el parámetro `k` de `n` está en `$fp + 16 + 8*(n-1-k)` y el local o
temporal `i` en `$fp - 8*(i+1)`. Como cada llamada crea su propio registro, la
recursión funciona.

### Traducción de operaciones

| Cuádruplo | MIPS |
|-----------|------|
| `t = a + b` | `lw $t0, a` / `lw $t1, b` / `add $t0, $t0, $t1` / `sw $t0, t` (o `add.d` / `__concat`) |
| `t = a - b`, `a * b` | igual, con `sub` / `mul` (o `sub.d` / `mul.d`) |
| `t = a / b` | `beq $t1, $zero, __err_div` / `div $t0, $t1` / `mflo $t0` (o `div.d`) |
| `t = a < b` (y demás) | `slt`, `sgt`, `sle`, `sge`, `seq`, `sne` (o `c.lt.d`/`c.le.d`/`c.eq.d`, `__strequal`) |
| `t = -a` | `lw $t0, a` / `neg $t0, $t0` / `sw $t0, t` (o `neg.d`) |
| `if_false a goto L` | `lw $t0, a` / `beq $t0, $zero, L` |

Las constantes enteras se cargan con `li` en lugar de `lw`.

### Errores de ejecución

| Situación | Mensaje |
|-----------|---------|
| División entre cero | `[ERROR DE EJECUCION] Division entre cero` |
| Más de 1000 llamadas anidadas | `[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas` |
| Función no void que termina sin return | `[ERROR DE EJECUCION] La funcion 'nombre' termino sin retornar un valor` |

## Casos de prueba

| Caso | Descripción / Salida esperada | Capturas |
|------|-------------------------------|----------|
| `tests/caso_valido.txt` | `Nota 1: 8`, `Nota 2: 9`, `Nota 3: 7`, `Promedio: 8`, `Estado: Aprobado` | `tests/capturas/caso_valido.jpg`, `tests/capturas/caso_valido_captura.jpg` |
| `tests/caso_recursion.txt` | `Factorial de 1 es 1` hasta `Factorial de 5 es 120` | `tests/capturas/caso_recursion.jpg`, `tests/capturas/caso_recursion_captura.jpg` |
| `tests/caso_error_division.txt` | `Antes de dividir` y `[ERROR DE EJECUCION] Division entre cero` | `tests/capturas/caso_error_division.jpg`, `tests/capturas/caso_error_division_captura.jpg` |
| `tests/caso_error.txt` | 6 errores léxicos detectados sin detenerse | — |
| `tests/caso_error_sintactico.txt` | 16 errores sintácticos detectados en modo pánico | — |
| `tests/caso_error_semantico.txt` | 10 errores semánticos detectados | — |

### Capturas de ejecución en MARS

#### 1. Caso válido (`tests/caso_valido.txt`)
![Caso válido](tests/capturas/caso_valido.jpg)
![Caso válido captura](tests/capturas/caso_valido_captura.jpg)

#### 2. Caso recursión (`tests/caso_recursion.txt`)
![Caso recursión](tests/capturas/caso_recursion.jpg)
![Caso recursión captura](tests/capturas/caso_recursion_captura.jpg)

#### 3. Caso error división entre cero (`tests/caso_error_division.txt`)
![Caso error división](tests/capturas/caso_error_division.jpg)
![Caso error división captura](tests/capturas/caso_error_division_captura.jpg)

> **Nota:** el parser está en `sintactico.py` y no en `parser.py` porque en
> Python 3.8 y 3.9 existe un módulo estándar llamado `parser` que tiene
> prioridad y rompería el `import`.
