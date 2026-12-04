"""
MODULO: gui.py
PROYECTO FINAL: COMPILADORES
Interfaz Grafica de Usuario (GUI) para visualizar de forma ordenada e interactiva
todas las fases del compilador:
- Fase 1: Analisis Lexico (Tokens y Errores Lexicos)
- Fase 2: Analisis Sintactico (Arbol de Sintaxis Abstracta - AST y Errores Sintacticos)
- Fase 3: Analisis Semantico (Tabla de Simbolos, Chequeo de Tipos y Errores Semanticos)
- Fase 4: Generacion de Codigo (Codigo de Tres Direcciones, Cuadruplos y Ensamblador MIPS)
"""

import os
import sys
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from lexer import Lexer
from sintactico import Parser, ast_to_string
from semantico import SemanticAnalyzer, symbol_table_to_string
from intermedio import IntermediateCodeGenerator, intermediate_code_to_string
from mips import MIPSGenerator


class CompilerGUI:
    """Ventana principal de la aplicacion grafica del compilador."""

    def __init__(self, root):
        self.root = root
        self.root.title("Compilador - Entorno Visual de Compilacion")
        self.root.geometry("1200x800")
        self.root.minsize(950, 650)

        self.current_file_path = None
        self.last_asm_code = ""

        # Configuracion de estilos visuales
        self._setup_styles()

        # Construccion de la interfaz
        self._build_menu()
        self._build_toolbar()
        self._build_main_layout()
        self._build_status_bar()

        # Cargar caso por defecto si existe
        default_case = os.path.join(os.path.dirname(__file__), "tests", "caso_valido.txt")
        if os.path.exists(default_case):
            self.load_file(default_case)

    # =========================================================================
    # ESTILOS Y TEMAS
    # =========================================================================

    def _setup_styles(self):
        """Configura la paleta de colores y estilos ttk."""
        self.style = ttk.Style()
        self.style.theme_use("clam")

        # Paleta de colores
        self.COLOR_BG = "#1e1e2e"          # Fondo principal oscuro
        self.COLOR_PANEL = "#252538"       # Paneles y barras
        self.COLOR_TEXT = "#cdd6f4"        # Texto claro
        self.COLOR_ACCENT = "#89b4fa"      # Acento azul claro
        self.COLOR_SUCCESS = "#a6e3a1"     # Verde exito
        self.COLOR_ERROR = "#f38ba8"       # Rojo error
        self.COLOR_WARNING = "#fab387"     # Naranja advertencia

        self.root.configure(bg=self.COLOR_BG)

        self.style.configure(".", background=self.COLOR_BG, foreground=self.COLOR_TEXT, font=("Segoe UI", 10))
        self.style.configure("TFrame", background=self.COLOR_BG)
        self.style.configure("TLabel", background=self.COLOR_BG, foreground=self.COLOR_TEXT)
        self.style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=6)
        self.style.configure("TNotebook", background=self.COLOR_PANEL, borderwidth=0)
        self.style.configure("TNotebook.Tab", background=self.COLOR_PANEL, foreground=self.COLOR_TEXT,
                             padding=[12, 6], font=("Segoe UI", 9, "bold"))
        self.style.map("TNotebook.Tab",
                       background=[("selected", "#313244")],
                       foreground=[("selected", self.COLOR_ACCENT)])

        self.style.configure("Treeview",
                             background="#181825",
                             foreground=self.COLOR_TEXT,
                             fieldbackground="#181825",
                             rowheight=24,
                             font=("Consolas", 9))
        self.style.configure("Treeview.Heading",
                             background=self.COLOR_PANEL,
                             foreground=self.COLOR_ACCENT,
                             font=("Segoe UI", 9, "bold"))
        self.style.map("Treeview",
                       background=[("selected", "#45475a")],
                       foreground=[("selected", "#ffffff")])

    # =========================================================================
    # MENU Y BARRA DE HERRAMIENTAS
    # =========================================================================

    def _build_menu(self):
        menubar = tk.Menu(self.root, bg=self.COLOR_PANEL, fg=self.COLOR_TEXT)

        # Menu Archivo
        file_menu = tk.Menu(menubar, tearoff=0, bg=self.COLOR_PANEL, fg=self.COLOR_TEXT)
        file_menu.add_command(label="Nuevo", accelerator="Ctrl+N", command=self.new_file)
        file_menu.add_command(label="Abrir...", accelerator="Ctrl+O", command=self.open_file_dialog)
        file_menu.add_command(label="Guardar", accelerator="Ctrl+S", command=self.save_file)
        file_menu.add_command(label="Guardar Como...", command=self.save_file_as)
        file_menu.add_separator()
        file_menu.add_command(label="Salir", command=self.root.quit)
        menubar.add_cascade(label="Archivo", menu=file_menu)

        # Menu Casos de Prueba
        tests_menu = tk.Menu(menubar, tearoff=0, bg=self.COLOR_PANEL, fg=self.COLOR_TEXT)
        test_dir = os.path.join(os.path.dirname(__file__), "tests")
        if os.path.exists(test_dir):
            for fname in sorted(os.listdir(test_dir)):
                if fname.endswith(".txt"):
                    fpath = os.path.join(test_dir, fname)
                    tests_menu.add_command(
                        label=fname,
                        command=lambda p=fpath: self.load_file(p)
                    )
        menubar.add_cascade(label="Casos de Prueba", menu=tests_menu)

        # Menu Compilar
        comp_menu = tk.Menu(menubar, tearoff=0, bg=self.COLOR_PANEL, fg=self.COLOR_TEXT)
        comp_menu.add_command(label="Compilar Todo", accelerator="F5", command=self.compile_all)
        comp_menu.add_separator()
        comp_menu.add_command(label="Ejecutar en MARS", accelerator="F6", command=self.run_mars)
        menubar.add_cascade(label="Compilacion", menu=comp_menu)

        self.root.config(menu=menubar)

        # Atajos de teclado
        self.root.bind("<Control-n>", lambda e: self.new_file())
        self.root.bind("<Control-o>", lambda e: self.open_file_dialog())
        self.root.bind("<Control-s>", lambda e: self.save_file())
        self.root.bind("<F5>", lambda e: self.compile_all())
        self.root.bind("<F6>", lambda e: self.run_mars())

    def _build_toolbar(self):
        toolbar = tk.Frame(self.root, bg=self.COLOR_PANEL, height=44, padx=8, pady=4)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        btn_open = tk.Button(toolbar, text="Abrir Archivo", bg="#45475a", fg="#ffffff",
                             relief=tk.FLAT, padx=10, pady=4, font=("Segoe UI", 9, "bold"),
                             command=self.open_file_dialog)
        btn_open.pack(side=tk.LEFT, padx=3)

        btn_save = tk.Button(toolbar, text="Guardar", bg="#45475a", fg="#ffffff",
                             relief=tk.FLAT, padx=10, pady=4, font=("Segoe UI", 9, "bold"),
                             command=self.save_file)
        btn_save.pack(side=tk.LEFT, padx=3)

        sep1 = tk.Frame(toolbar, width=2, bg="#313244", height=24)
        sep1.pack(side=tk.LEFT, padx=8)

        btn_compile = tk.Button(toolbar, text="Compilar Todo (F5)", bg="#89b4fa", fg="#11111b",
                                relief=tk.FLAT, padx=14, pady=4, font=("Segoe UI", 9, "bold"),
                                command=self.compile_all)
        btn_compile.pack(side=tk.LEFT, padx=3)

        btn_mars = tk.Button(toolbar, text="Ejecutar en MARS (F6)", bg="#a6e3a1", fg="#11111b",
                             relief=tk.FLAT, padx=12, pady=4, font=("Segoe UI", 9, "bold"),
                             command=self.run_mars)
        btn_mars.pack(side=tk.LEFT, padx=3)

        btn_clear = tk.Button(toolbar, text="Limpiar Salida", bg="#45475a", fg="#ffffff",
                              relief=tk.FLAT, padx=10, pady=4, font=("Segoe UI", 9),
                              command=self.clear_outputs)
        btn_clear.pack(side=tk.LEFT, padx=3)

        # Selector rapido de pruebas
        lbl_tests = tk.Label(toolbar, text="Cargar Prueba:", bg=self.COLOR_PANEL, fg=self.COLOR_TEXT,
                             font=("Segoe UI", 9))
        lbl_tests.pack(side=tk.LEFT, padx=(15, 4))

        self.combo_tests = ttk.Combobox(toolbar, state="readonly", width=22)
        test_dir = os.path.join(os.path.dirname(__file__), "tests")
        if os.path.exists(test_dir):
            txt_files = [f for f in sorted(os.listdir(test_dir)) if f.endswith(".txt")]
            self.combo_tests["values"] = txt_files
            if txt_files:
                self.combo_tests.set("caso_valido.txt")
        self.combo_tests.pack(side=tk.LEFT, padx=4)
        self.combo_tests.bind("<<ComboboxSelected>>", self._on_test_selected)

    def _on_test_selected(self, event=None):
        selected = self.combo_tests.get()
        if selected:
            path = os.path.join(os.path.dirname(__file__), "tests", selected)
            if os.path.exists(path):
                self.load_file(path)

    # =========================================================================
    # LAYOUT PRINCIPAL: EDITOR (IZQUIERDA) Y RESULTADOS (DERECHA)
    # =========================================================================

    def _build_main_layout(self):
        paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg=self.COLOR_BG, sashwidth=6)
        paned.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # ---------------------------------------------------------------------
        # Panel Izquierdo: Editor de Codigo Fuente
        # ---------------------------------------------------------------------
        left_frame = tk.Frame(paned, bg=self.COLOR_PANEL)
        paned.add(left_frame, minsize=350, width=460)

        header_left = tk.Frame(left_frame, bg=self.COLOR_PANEL, padx=8, pady=4)
        header_left.pack(fill=tk.X)
        self.lbl_editor_title = tk.Label(header_left, text="Codigo Fuente", bg=self.COLOR_PANEL,
                                         fg=self.COLOR_ACCENT, font=("Segoe UI", 10, "bold"))
        self.lbl_editor_title.pack(side=tk.LEFT)

        # Contenedor del editor con numeros de linea
        editor_container = tk.Frame(left_frame, bg="#11111b")
        editor_container.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        self.line_numbers = tk.Text(editor_container, width=4, padx=4, takefocus=0, border=0,
                                    bg="#181825", fg="#6c7086", font=("Consolas", 11), state="disabled")
        self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)

        self.editor = tk.Text(editor_container, wrap=tk.NONE, border=0, bg="#11111b", fg="#cdd6f4",
                              insertbackground="#ffffff", font=("Consolas", 11), undo=True)
        self.editor.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar_y = ttk.Scrollbar(editor_container, orient=tk.VERTICAL, command=self._on_scroll_y)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.editor.config(yscrollcommand=scrollbar_y.set)

        scrollbar_x = ttk.Scrollbar(left_frame, orient=tk.HORIZONTAL, command=self.editor.xview)
        scrollbar_x.pack(fill=tk.X, padx=4)
        self.editor.config(xscrollcommand=scrollbar_x.set)

        self.editor.bind("<KeyRelease>", self._update_line_numbers)
        self.editor.bind("<MouseWheel>", self._on_mousewheel)

        # ---------------------------------------------------------------------
        # Panel Derecho: Cuaderno con Pestanas para cada Fase
        # ---------------------------------------------------------------------
        right_frame = tk.Frame(paned, bg=self.COLOR_BG)
        paned.add(right_frame, minsize=480)

        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Pestanas
        self.tab_console = ttk.Frame(self.notebook)
        self.tab_tokens = ttk.Frame(self.notebook)
        self.tab_ast = ttk.Frame(self.notebook)
        self.tab_symbols = ttk.Frame(self.notebook)
        self.tab_intermediate = ttk.Frame(self.notebook)
        self.tab_mips = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_console, text="Resumen / Consola")
        self.notebook.add(self.tab_tokens, text="Fase 1: Tokens")
        self.notebook.add(self.tab_ast, text="Fase 2: AST")
        self.notebook.add(self.tab_symbols, text="Fase 3: Simbolos")
        self.notebook.add(self.tab_intermediate, text="Fase 4: Codigo Intermedio")
        self.notebook.add(self.tab_mips, text="Fase 4: MIPS")

        self._build_tab_console()
        self._build_tab_tokens()
        self._build_tab_ast()
        self._build_tab_symbols()
        self._build_tab_intermediate()
        self._build_tab_mips()

    # -------------------------------------------------------------------------
    # Construccion individual de cada pestana
    # -------------------------------------------------------------------------

    def _build_tab_console(self):
        """Pestana de resumen general y salida de ejecucion."""
        frame = self.tab_console
        self.txt_console = tk.Text(frame, wrap=tk.WORD, bg="#11111b", fg="#cdd6f4",
                                   font=("Consolas", 10), border=0, padx=8, pady=8)
        self.txt_console.pack(fill=tk.BOTH, expand=True)

        # Tags de color para mensajes de la consola
        self.txt_console.tag_config("SUCCESS", foreground=self.COLOR_SUCCESS, font=("Consolas", 10, "bold"))
        self.txt_console.tag_config("ERROR", foreground=self.COLOR_ERROR, font=("Consolas", 10, "bold"))
        self.txt_console.tag_config("WARNING", foreground=self.COLOR_WARNING)
        self.txt_console.tag_config("HEADER", foreground=self.COLOR_ACCENT, font=("Consolas", 10, "bold"))

    def _build_tab_tokens(self):
        """Pestana de la Fase 1: Tabla de Tokens y Errores Lexicos."""
        frame = self.tab_tokens

        # Sub-paned: Tabla arriba, errores abajo
        paned = tk.PanedWindow(frame, orient=tk.VERTICAL, bg=self.COLOR_BG, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True)

        # Tabla de Tokens
        tree_frame = tk.Frame(paned, bg=self.COLOR_BG)
        paned.add(tree_frame, height=350)

        lbl = tk.Label(tree_frame, text="Secuencia de Tokens Validos", bg=self.COLOR_BG,
                       fg=self.COLOR_ACCENT, font=("Segoe UI", 9, "bold"))
        lbl.pack(anchor="w", padx=4, pady=2)

        cols = ("num", "type", "lexeme", "pos")
        self.tree_tokens = ttk.Treeview(tree_frame, columns=cols, show="headings")
        self.tree_tokens.heading("num", text="#")
        self.tree_tokens.heading("type", text="Tipo de Token")
        self.tree_tokens.heading("lexeme", text="Lexema")
        self.tree_tokens.heading("pos", text="Posicion [Linea, Columna]")

        self.tree_tokens.column("num", width=40, anchor="center")
        self.tree_tokens.column("type", width=140, anchor="w")
        self.tree_tokens.column("lexeme", width=140, anchor="w")
        self.tree_tokens.column("pos", width=160, anchor="center")

        scroll_tok = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree_tokens.yview)
        self.tree_tokens.configure(yscrollcommand=scroll_tok.set)
        self.tree_tokens.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_tok.pack(side=tk.RIGHT, fill=tk.Y)

        # Errores Lexicos
        err_frame = tk.Frame(paned, bg=self.COLOR_BG)
        paned.add(err_frame)

        lbl_err = tk.Label(err_frame, text="Errores Lexicos Detectados", bg=self.COLOR_BG,
                           fg=self.COLOR_ERROR, font=("Segoe UI", 9, "bold"))
        lbl_err.pack(anchor="w", padx=4, pady=2)

        self.txt_lex_errors = tk.Text(err_frame, height=6, bg="#11111b", fg=self.COLOR_ERROR,
                                      font=("Consolas", 10), border=0)
        self.txt_lex_errors.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)

    def _build_tab_ast(self):
        """Pestana de la Fase 2: Visualizador del AST."""
        frame = self.tab_ast
        self.txt_ast = tk.Text(frame, wrap=tk.NONE, bg="#11111b", fg="#cdd6f4",
                               font=("Consolas", 10), border=0, padx=8, pady=8)
        scroll_y = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.txt_ast.yview)
        scroll_x = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self.txt_ast.xview)
        self.txt_ast.config(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.txt_ast.pack(fill=tk.BOTH, expand=True)

    def _build_tab_symbols(self):
        """Pestana de la Fase 3: Tabla de Simbolos y Errores Semanticos."""
        frame = self.tab_symbols
        paned = tk.PanedWindow(frame, orient=tk.VERTICAL, bg=self.COLOR_BG, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True)

        # Tabla de Simbolos
        top_frame = tk.Frame(paned, bg=self.COLOR_BG)
        paned.add(top_frame, height=350)

        lbl = tk.Label(top_frame, text="Tabla de Simbolos", bg=self.COLOR_BG,
                       fg=self.COLOR_ACCENT, font=("Segoe UI", 9, "bold"))
        lbl.pack(anchor="w", padx=4, pady=2)

        cols = ("name", "category", "type", "scope", "line")
        self.tree_symbols = ttk.Treeview(top_frame, columns=cols, show="headings")
        self.tree_symbols.heading("name", text="Nombre")
        self.tree_symbols.heading("category", text="Categoria")
        self.tree_symbols.heading("type", text="Tipo")
        self.tree_symbols.heading("scope", text="Ambito")
        self.tree_symbols.heading("line", text="Linea")

        self.tree_symbols.column("name", width=130, anchor="w")
        self.tree_symbols.column("category", width=90, anchor="center")
        self.tree_symbols.column("type", width=120, anchor="w")
        self.tree_symbols.column("scope", width=160, anchor="w")
        self.tree_symbols.column("line", width=60, anchor="center")

        scroll_sym = ttk.Scrollbar(top_frame, orient=tk.VERTICAL, command=self.tree_symbols.yview)
        self.tree_symbols.configure(yscrollcommand=scroll_sym.set)
        self.tree_symbols.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_sym.pack(side=tk.RIGHT, fill=tk.Y)

        # Errores Semanticos
        bot_frame = tk.Frame(paned, bg=self.COLOR_BG)
        paned.add(bot_frame)

        lbl_sem_err = tk.Label(bot_frame, text="Errores y Advertencias Semanticas", bg=self.COLOR_BG,
                               fg=self.COLOR_ERROR, font=("Segoe UI", 9, "bold"))
        lbl_sem_err.pack(anchor="w", padx=4, pady=2)

        self.txt_sem_errors = tk.Text(bot_frame, height=6, bg="#11111b", fg=self.COLOR_ERROR,
                                      font=("Consolas", 10), border=0)
        self.txt_sem_errors.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)

    def _build_tab_intermediate(self):
        """Pestana de la Fase 4: Codigo de Tres Direcciones y Cuadruplos."""
        frame = self.tab_intermediate
        paned = tk.PanedWindow(frame, orient=tk.HORIZONTAL, bg=self.COLOR_BG, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True)

        # Izquierda: Texto de 3 Direcciones
        left_sub = tk.Frame(paned, bg=self.COLOR_BG)
        paned.add(left_sub, minsize=260)

        lbl_tac = tk.Label(left_sub, text="Codigo de Tres Direcciones", bg=self.COLOR_BG,
                           fg=self.COLOR_ACCENT, font=("Segoe UI", 9, "bold"))
        lbl_tac.pack(anchor="w", padx=4, pady=2)

        self.txt_tac = tk.Text(left_sub, wrap=tk.NONE, bg="#11111b", fg="#cdd6f4",
                               font=("Consolas", 10), border=0, padx=6, pady=6)
        scroll_tac_y = ttk.Scrollbar(left_sub, orient=tk.VERTICAL, command=self.txt_tac.yview)
        scroll_tac_x = ttk.Scrollbar(left_sub, orient=tk.HORIZONTAL, command=self.txt_tac.xview)
        self.txt_tac.config(yscrollcommand=scroll_tac_y.set, xscrollcommand=scroll_tac_x.set)
        scroll_tac_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_tac_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.txt_tac.pack(fill=tk.BOTH, expand=True)

        # Derecha: Tabla de Cuadruplos
        right_sub = tk.Frame(paned, bg=self.COLOR_BG)
        paned.add(right_sub, minsize=320)

        lbl_quads = tk.Label(right_sub, text="Tabla de Cuadruplos", bg=self.COLOR_BG,
                             fg=self.COLOR_ACCENT, font=("Segoe UI", 9, "bold"))
        lbl_quads.pack(anchor="w", padx=4, pady=2)

        q_cols = ("idx", "op", "arg1", "arg2", "res")
        self.tree_quads = ttk.Treeview(right_sub, columns=q_cols, show="headings")
        self.tree_quads.heading("idx", text="#")
        self.tree_quads.heading("op", text="op")
        self.tree_quads.heading("arg1", text="arg1")
        self.tree_quads.heading("arg2", text="arg2")
        self.tree_quads.heading("res", text="resultado")

        self.tree_quads.column("idx", width=36, anchor="center")
        self.tree_quads.column("op", width=70, anchor="center")
        self.tree_quads.column("arg1", width=90, anchor="w")
        self.tree_quads.column("arg2", width=90, anchor="w")
        self.tree_quads.column("res", width=90, anchor="w")

        scroll_q = ttk.Scrollbar(right_sub, orient=tk.VERTICAL, command=self.tree_quads.yview)
        self.tree_quads.configure(yscrollcommand=scroll_q.set)
        self.tree_quads.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_q.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_tab_mips(self):
        """Pestana de Ensamblador MIPS32."""
        frame = self.tab_mips

        header = tk.Frame(frame, bg=self.COLOR_PANEL, padx=6, pady=4)
        header.pack(fill=tk.X)

        btn_copy = tk.Button(header, text="Copiar Codigo MIPS", bg="#45475a", fg="#ffffff",
                             relief=tk.FLAT, padx=10, pady=3, font=("Segoe UI", 9),
                             command=self.copy_mips)
        btn_copy.pack(side=tk.LEFT, padx=4)

        btn_save_asm = tk.Button(header, text="Guardar como .asm", bg="#45475a", fg="#ffffff",
                                 relief=tk.FLAT, padx=10, pady=3, font=("Segoe UI", 9),
                                 command=self.save_asm_file)
        btn_save_asm.pack(side=tk.LEFT, padx=4)

        self.txt_mips = tk.Text(frame, wrap=tk.NONE, bg="#11111b", fg="#cdd6f4",
                                font=("Consolas", 10), border=0, padx=8, pady=8)
        scroll_mips_y = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.txt_mips.yview)
        scroll_mips_x = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self.txt_mips.xview)
        self.txt_mips.config(yscrollcommand=scroll_mips_y.set, xscrollcommand=scroll_mips_x.set)

        scroll_mips_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_mips_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.txt_mips.pack(fill=tk.BOTH, expand=True)

    def _build_status_bar(self):
        """Barra de estado inferior."""
        self.status_bar = tk.Frame(self.root, bg=self.COLOR_PANEL, height=24, padx=8)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.lbl_status = tk.Label(self.status_bar, text="Listo.", bg=self.COLOR_PANEL,
                                   fg=self.COLOR_TEXT, font=("Segoe UI", 9))
        self.lbl_status.pack(side=tk.LEFT)

        self.lbl_file_info = tk.Label(self.status_bar, text="", bg=self.COLOR_PANEL,
                                      fg="#6c7086", font=("Segoe UI", 9))
        self.lbl_file_info.pack(side=tk.RIGHT)

    # =========================================================================
    # SINCRONIZACION DEL EDITOR Y NUMEROS DE LINEA
    # =========================================================================

    def _update_line_numbers(self, event=None):
        lines_text = self.editor.get("1.0", tk.END)
        num_lines = lines_text.count("\n")

        line_str = "\n".join(str(i) for i in range(1, num_lines + 1))
        self.line_numbers.config(state="normal")
        self.line_numbers.delete("1.0", tk.END)
        self.line_numbers.insert("1.0", line_str)
        self.line_numbers.config(state="disabled")

    def _on_scroll_y(self, *args):
        self.editor.yview(*args)
        self.line_numbers.yview(*args)

    def _on_mousewheel(self, event):
        self.line_numbers.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # =========================================================================
    # OPERACIONES CON ARCHIVOS
    # =========================================================================

    def new_file(self):
        self.editor.delete("1.0", tk.END)
        self._update_line_numbers()
        self.current_file_path = None
        self.lbl_editor_title.config(text="Codigo Fuente (Nuevo)")
        self.lbl_file_info.config(text="")
        self.clear_outputs()

    def open_file_dialog(self):
        initial = os.path.join(os.path.dirname(__file__), "tests")
        path = filedialog.askopenfilename(
            initialdir=initial,
            title="Seleccionar archivo fuente",
            filetypes=[("Archivos de texto", "*.txt"), ("Todos los archivos", "*.*")]
        )
        if path:
            self.load_file(path)

    def load_file(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.editor.delete("1.0", tk.END)
            self.editor.insert("1.0", content)
            self._update_line_numbers()
            self.current_file_path = path
            fname = os.path.basename(path)
            self.lbl_editor_title.config(text=f"Codigo Fuente: {fname}")
            self.lbl_file_info.config(text=path)
            self.lbl_status.config(text=f"Archivo cargado: {fname}", fg=self.COLOR_TEXT)
        except Exception as e:
            messagebox.showerror("Error al abrir archivo", str(e))

    def save_file(self):
        if self.current_file_path:
            try:
                content = self.editor.get("1.0", tk.END)
                with open(self.current_file_path, "w", encoding="utf-8") as f:
                    f.write(content.rstrip() + "\n")
                self.lbl_status.config(text="Archivo guardado exitosamente.", fg=self.COLOR_SUCCESS)
                return True
            except Exception as e:
                messagebox.showerror("Error al guardar archivo", str(e))
                return False
        else:
            return self.save_file_as()

    def save_file_as(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Archivos de texto", "*.txt"), ("Todos los archivos", "*.*")]
        )
        if path:
            self.current_file_path = path
            return self.save_file()
        return False

    def copy_mips(self):
        if self.last_asm_code:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.last_asm_code)
            messagebox.showinfo("Copiado", "Codigo MIPS copiado al portapapeles.")

    def save_asm_file(self):
        if not self.last_asm_code:
            messagebox.showwarning("Atencion", "No hay codigo ensamblador generado.")
            return

        initial_name = "programa.asm"
        if self.current_file_path:
            initial_name = os.path.splitext(os.path.basename(self.current_file_path))[0] + ".asm"

        path = filedialog.asksaveasfilename(
            initialfile=initial_name,
            defaultextension=".asm",
            filetypes=[("Ensamblador MIPS", "*.asm"), ("Todos los archivos", "*.*")]
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.last_asm_code)
                messagebox.showinfo("Guardado", f"Archivo ensamblador guardado en:\n{path}")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def clear_outputs(self):
        """Limpia todos los visores de resultados."""
        self.txt_console.delete("1.0", tk.END)
        for row in self.tree_tokens.get_children():
            self.tree_tokens.delete(row)
        self.txt_lex_errors.delete("1.0", tk.END)
        self.txt_ast.delete("1.0", tk.END)
        for row in self.tree_symbols.get_children():
            self.tree_symbols.delete(row)
        self.txt_sem_errors.delete("1.0", tk.END)
        self.txt_tac.delete("1.0", tk.END)
        for row in self.tree_quads.get_children():
            self.tree_quads.delete(row)
        self.txt_mips.delete("1.0", tk.END)
        self.last_asm_code = ""
        self.lbl_status.config(text="Listo.", fg=self.COLOR_TEXT)

    # =========================================================================
    # COMPILACION COMPLETA (FASES 1, 2, 3 Y 4)
    # =========================================================================

    def compile_all(self):
        """Ejecuta secuencialmente todas las fases del compilador."""
        self.clear_outputs()
        code = self.editor.get("1.0", tk.END)

        if not code.strip():
            messagebox.showwarning("Atencion", "El editor de codigo esta vacio.")
            return

        # Guardar archivo automaticamente si ya tiene ruta
        if self.current_file_path:
            self.save_file()

        self.txt_console.insert(tk.END, "Iniciando proceso de compilacion...\n", "HEADER")

        # ---------------------------------------------------------------------
        # FASE 1: ANALISIS LEXICO
        # ---------------------------------------------------------------------
        lexer = Lexer(code)
        tokens, lexical_errors = lexer.tokenize()

        # Poblar tabla de tokens
        for i, t in enumerate(tokens, 1):
            pos_str = f"Línea {t.line}, Col {t.column}"
            self.tree_tokens.insert("", tk.END, values=(i, t.type, t.value, pos_str))

        if lexical_errors:
            for e in lexical_errors:
                msg = f"[ERROR LEXICO] {e.message} '{e.char}' en Posicion: [Linea {e.line}, Col {e.column}]\n"
                self.txt_lex_errors.insert(tk.END, msg)
                self.txt_console.insert(tk.END, msg, "ERROR")

        # ---------------------------------------------------------------------
        # FASE 2: ANALISIS SINTACTICO
        # ---------------------------------------------------------------------
        parser = Parser(tokens)
        ast, parse_errors = parser.parse()

        # Si hay errores lexicos o sintacticos
        if lexical_errors or parse_errors:
            for pe in parse_errors:
                msg = str(pe) + "\n"
                self.txt_console.insert(tk.END, msg, "ERROR")

            total_errs = len(lexical_errors) + len(parse_errors)
            summary = (f"\nCompilacion detenida por errores en fases iniciales.\n"
                       f"Errores lexicos: {len(lexical_errors)}\n"
                       f"Errores sintacticos: {len(parse_errors)}\n"
                       f"Analisis semantico omitido: corrija primero los errores anteriores.\n"
                       f"Resultado: {total_errs} error(es) encontrados\n")
            self.txt_console.insert(tk.END, summary, "ERROR")
            self.lbl_status.config(text=f"Errores encontrados ({total_errs}).", fg=self.COLOR_ERROR)
            self.notebook.select(self.tab_console)
            return

        # Mostrar AST en la pestana 2
        ast_str = ast_to_string(ast)
        self.txt_ast.insert(tk.END, ast_str)
        self.txt_console.insert(tk.END, "\nAnalisis lexico y sintactico completados con exito.\n", "SUCCESS")

        # ---------------------------------------------------------------------
        # FASE 3: ANALISIS SEMANTICO
        # ---------------------------------------------------------------------
        analyzer = SemanticAnalyzer()
        sem_errors, sem_warnings, sym_table = analyzer.analyze(ast)

        # Poblar tabla de simbolos
        for sym in sym_table.all_symbols:
            self.tree_symbols.insert("", tk.END, values=(
                sym.name, sym.category, sym.formatted_type(), sym.scope_name, sym.line
            ))

        # Mostrar advertencias semanticas
        for w in sem_warnings:
            w_str = str(w) + "\n"
            self.txt_sem_errors.insert(tk.END, w_str)
            self.txt_console.insert(tk.END, w_str, "WARNING")

        # Mostrar errores semanticos
        if sem_errors:
            for se in sem_errors:
                se_str = str(se) + "\n"
                self.txt_sem_errors.insert(tk.END, se_str)
                self.txt_console.insert(tk.END, se_str, "ERROR")

            summary = (f"\nErrores semanticos: {len(sem_errors)}\n"
                       f"Resultado: {len(sem_errors)} error(es) encontrados\n")
            self.txt_console.insert(tk.END, summary, "ERROR")
            self.lbl_status.config(text=f"Errores semanticos detectados ({len(sem_errors)}).", fg=self.COLOR_ERROR)
            self.notebook.select(self.tab_symbols)
            return

        self.txt_console.insert(tk.END, "Analisis semantico completado sin errores.\n", "SUCCESS")

        # ---------------------------------------------------------------------
        # FASE 4 (PARTE A): CODIGO INTERMEDIO
        # ---------------------------------------------------------------------
        ic_gen = IntermediateCodeGenerator(sym_table)
        quads = ic_gen.generate(ast)

        # Mostrar codigo de tres direcciones
        tac_str = intermediate_code_to_string(quads)
        self.txt_tac.insert(tk.END, tac_str)

        # Poblar tabla de cuadruplos
        for i, q in enumerate(quads):
            a1 = "" if q.arg1 is None else str(q.arg1)
            a2 = "" if q.arg2 is None else str(q.arg2)
            res = "" if q.result is None else str(q.result)
            self.tree_quads.insert("", tk.END, values=(i, q.op, a1, a2, res))

        # ---------------------------------------------------------------------
        # FASE 4 (PARTE B): ENSAMBLADOR MIPS
        # ---------------------------------------------------------------------
        mips_gen = MIPSGenerator(quads, ic_gen.function_info, ic_gen.global_vars)
        asm_code = mips_gen.generate()
        self.last_asm_code = asm_code
        self.txt_mips.insert(tk.END, asm_code)

        # Si hay archivo cargado, guardar el archivo .asm automaticamente
        asm_filename = "programa.asm"
        if self.current_file_path:
            asm_filename = os.path.splitext(self.current_file_path)[0] + ".asm"
            try:
                with open(asm_filename, "w", encoding="utf-8") as f_asm:
                    f_asm.write(asm_code)
            except Exception:
                pass

        self.txt_console.insert(tk.END, f"\nEnsamblador MIPS generado exitosamente: {asm_filename}\n", "SUCCESS")
        self.txt_console.insert(tk.END, f"Lineas de ensamblador: {len(asm_code.splitlines())}\n")
        self.txt_console.insert(tk.END, "Resultado: COMPILACION EXITOSA\n", "SUCCESS")

        self.lbl_status.config(text="Compilacion Exitosa. Todas las fases completadas.", fg=self.COLOR_SUCCESS)

    # =========================================================================
    # EJECUCION CON EL SIMULADOR MARS
    # =========================================================================

    def run_mars(self):
        """Ejecuta el archivo ensamblador generado en MARS si esta disponible."""
        if not self.last_asm_code:
            messagebox.showwarning("Atencion", "Primero debe compilar el codigo para generar el ensamblador.")
            return

        # Buscar archivo Mars4_5.jar en el proyecto o carpetas superiores
        current_dir = os.path.dirname(__file__)
        mars_candidates = [
            os.path.join(current_dir, "Mars4_5.jar"),
            os.path.join(current_dir, "MARS.jar"),
            os.path.join(current_dir, "..", "Mars4_5.jar"),
            os.path.join(os.path.expanduser("~"), "Desktop", "Mars4_5.jar"),
            r"C:\MARS\Mars4_5.jar",
            r"C:\MARS\MARS.jar",
        ]
        mars_jar = next((p for p in mars_candidates if os.path.exists(p)), None)

        # Guardar asm temporal
        temp_asm = os.path.join(current_dir, "temp_run.asm")
        try:
            with open(temp_asm, "w", encoding="utf-8") as f:
                f.write(self.last_asm_code)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar archivo temporal: {e}")
            return

        if mars_jar:
            self.txt_console.insert(tk.END, f"\nEjecutando en MARS: {mars_jar}...\n", "HEADER")
            try:
                cmd = ["java", "-jar", mars_jar, "nc", temp_asm]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                out = proc.stdout
                err = proc.stderr

                if out:
                    self.txt_console.insert(tk.END, "--- Salida del Programa en MARS ---\n", "SUCCESS")
                    self.txt_console.insert(tk.END, out + "\n")
                if err:
                    self.txt_console.insert(tk.END, "--- Errores reportados por MARS ---\n", "ERROR")
                    self.txt_console.insert(tk.END, err + "\n")

                self.notebook.select(self.tab_console)
            except subprocess.TimeoutExpired:
                self.txt_console.insert(tk.END, "Error: La ejecucion en MARS supero el tiempo limite.\n", "ERROR")
            except Exception as e:
                self.txt_console.insert(tk.END, f"Error al invocar Java / MARS: {e}\n", "ERROR")
        else:
            msg = (f"Para ejecutar el codigo generado en MARS:\n\n"
                   f"1. Descarga Mars4_5.jar (si no lo tienes) y colocalo en la carpeta del proyecto.\n"
                   f"2. Ejecuta desde consola:\n"
                   f"   java -jar Mars4_5.jar nc {temp_asm}\n\n"
                   f"O abre Mars4_5.jar graficamente y abre el archivo .asm.")
            messagebox.showinfo("Simulador MARS", msg)
            self.txt_console.insert(tk.END, f"\n{msg}\n", "WARNING")


def main():
    root = tk.Tk()
    app = CompilerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
