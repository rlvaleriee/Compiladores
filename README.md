# Proyecto Final: Compiladores

Analizador léxico (Fase 1) en Python, implementado a mano, sin generadores automáticos ni librerías de terceros.

**Integrantes:**
- Violeta Sofia Martinez Puente
- Dalila Astrid Murcia Medina
- Marelin Valeriana Romualdo Leonor
- Lucio Luke Landero

Universidad de Sonsonate, Ingeniería en Sistemas Computacionales. Curso: Compiladores.

## Estructura del repositorio

```
.
├── main.py          # Punto de entrada
├── lexer.py         # Analizador léxico (Fase 1)
├── tests/
│   ├── caso_valido.txt
│   └── caso_error_lexico.txt    # errores léxicos
├── .gitignore
└── README.md
```

## Requisitos

- Python 3.8 o superior
- Sin dependencias externas

---

# Fase 1: Análisis Léxico

Lee un archivo de texto con código fuente, reconoce los tokens del lenguaje y reporta los errores léxicos con su línea y columna. Usa una expresión regular del módulo nativo `re`.

## Ejecución

```bash
python main.py <ruta_del_archivo> --tokens
```

Con `--tokens` se imprime cada token y cada error léxico en el orden en que aparecen en el archivo. Sin esa opción solo se imprimen los errores léxicos.

```bash
python main.py tests/caso_valido.txt --tokens
python main.py tests/caso_error_lexico.txt --tokens
```

## Componentes reconocidos

| Categoría | Tipo de token | Elementos |
|---|---|---|
| Palabras reservadas | `PR_INT`, `PR_FLOAT`, `PR_CHAR`, `PR_STRING`, `PR_BOOL`, `PR_VOID`, `PR_IF`, `PR_ELSE`, `PR_WHILE`, `PR_FOR`, `PR_RETURN`, `PR_BREAK`, `PR_CONTINUE`, `PR_TRUE`, `PR_FALSE` | `int`, `float`, `char`, `string`, `bool`, `void`, `if`, `else`, `while`, `for`, `return`, `break`, `continue`, `true`, `false` |
| Identificadores | `ID` | Letra o `_` seguida de letras, dígitos o `_` |
| Enteros | `INT_LITERAL` | `[0-9]+` |
| Flotantes | `FLOAT_LITERAL` | `[0-9]+.[0-9]+` |
| Cadenas | `STRING_LITERAL` | Texto entre comillas dobles, con secuencias de escape (`\"`, `\\`) |
| Operadores aritméticos | `OP_ARIT` | `+` `-` `*` `/` |
| Operadores relacionales | `OP_REL` | `==` `!=` `<` `>` `<=` `>=` |
| Asignación | `OP_ASSIGN` | `=` |
| Delimitadores | `DELIM_LPAREN`, `DELIM_RPAREN`, `DELIM_LBRACE`, `DELIM_RBRACE`, `DELIM_COMMA`, `DELIM_SEMICOLON` | `(` `)` `{` `}` `,` `;` |

Se ignoran espacios, tabulaciones, saltos de línea y comentarios (`// ...` y `/* ... */`). Sus saltos de línea se cuentan para que la posición de los tokens siguientes sea correcta.

## Errores léxicos

El analizador no se detiene ante un error: lo registra y sigue con el resto del archivo.

| Error | Ejemplo | Qué consume |
|---|---|---|
| Carácter no reconocido | `$`, `@`, `#` | El carácter |
| Cadena sin cerrar | `"hola` | Hasta el final de la línea |
| Número mal formado | `123abc` | El número junto con las letras que lo siguen |
| Comentario multilínea sin cerrar | `/* ...` | Hasta el final del archivo |

## Formato de salida

```
[TOKEN] Tipo: PR_INT          | Lexema: 'int'         | Posición: [Línea 1, Col 1]
[TOKEN] Tipo: ID              | Lexema: 'limite'      | Posición: [Línea 1, Col 5]
[TOKEN] Tipo: OP_ASSIGN       | Lexema: '='           | Posición: [Línea 1, Col 12]
[ERROR LÉXICO] Carácter no reconocido '$' en Posición: [Línea 1, Col 14]
[TOKEN] Tipo: INT_LITERAL     | Lexema: '100'         | Posición: [Línea 1, Col 16]
```

## Decisiones de diseño (Fase 1)

- **Técnica:** una sola expresión regular compilada con grupos con nombre unidos con `|`. Se recorre con `finditer` y el primer patrón que coincide gana, por lo que el orden de `TOKEN_SPECIFICATION` importa (por ejemplo, `==` y `<=` van antes que `=` y `<`).
- **Palabras reservadas:** se reconocen con `\b` y se mapean con `KEYWORD_MAP`. `int` es `PR_INT`, pero `integer` es `ID`.
- **Posición:** línea y columna empiezan en 1; la columna es la posición del lexema menos el inicio de la línea actual.
- **Estructuras:** `Token(type, value, line, column)` y `LexicalError(message, char, line, column)`, ambas `NamedTuple`.
- **Errores:** los casos mal formados tienen su propio patrón para dar un mensaje específico; el resto cae en el comodín `MISMATCH`.
