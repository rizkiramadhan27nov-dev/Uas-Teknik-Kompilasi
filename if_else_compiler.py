import re
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any

# =========================================================
# Compiler Sederhana untuk Konstruksi Percabangan IF-ELSE
# Nama : Fiyado Yudha Witama
# NIM  : 231011400095
# =========================================================

Token = Tuple[str, str]


@dataclass
class ASTNode:
    type: str
    value: Any = None
    children: list = None

    def __post_init__(self):
        if self.children is None:
            self.children = []


class IfElseCompiler:
    def __init__(self, source_code: str):
        self.source_code = source_code
        self.tokens: List[Token] = []
        self.pos = 0
        self.symbol_table: Dict[str, str] = {}
        self.label_counter = 1

    # 1. Analisis Leksikal
    def lexical_analysis(self) -> List[Token]:
        token_patterns = [
            ("IF", r"if\b"),
            ("ELSE", r"else\b"),
            ("NUMBER", r"\d+"),
            ("ID", r"[a-zA-Z_][a-zA-Z0-9_]*"),
            ("OP", r"<=|>=|==|!=|<|>|\+|-|\*|/"),
            ("ASSIGN", r"="),
            ("LPAREN", r"\("),
            ("RPAREN", r"\)"),
            ("LBRACE", r"\{"),
            ("RBRACE", r"\}"),
            ("SKIP", r"[ \t\n]+"),
            ("MISMATCH", r".")
        ]
        combined = "|".join(f"(?P<{name}>{pattern})" for name, pattern in token_patterns)
        tokens = []
        for match in re.finditer(combined, self.source_code):
            kind = match.lastgroup
            value = match.group()
            if kind == "SKIP":
                continue
            elif kind == "MISMATCH":
                raise SyntaxError(f"Token tidak valid: {value}")
            else:
                tokens.append((kind, value))
        self.tokens = tokens
        return tokens

    def current_token(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return ("EOF", "")

    def eat(self, expected_type: str):
        token_type, token_value = self.current_token()
        if token_type == expected_type:
            self.pos += 1
            return token_value
        raise SyntaxError(f"Sintaks tidak valid. Diharapkan {expected_type}, tetapi ditemukan {token_type}")

    # 2. Analisis Sintaksis dan Pembentukan AST
    # Pola: if ( x > 5 ) { y = 1 } else { y = 0 }
    def syntax_analysis(self) -> ASTNode:
        self.eat("IF")
        self.eat("LPAREN")
        condition = self.parse_condition()
        self.eat("RPAREN")
        self.eat("LBRACE")
        if_statement = self.parse_assignment()
        self.eat("RBRACE")
        self.eat("ELSE")
        self.eat("LBRACE")
        else_statement = self.parse_assignment()
        self.eat("RBRACE")
        return ASTNode("IF_ELSE_STATEMENT", children=[condition, if_statement, else_statement])

    def parse_condition(self) -> ASTNode:
        left = self.eat("ID")
        operator = self.eat("OP")
        token_type, token_value = self.current_token()
        if token_type == "ID":
            right = self.eat("ID")
        elif token_type == "NUMBER":
            right = self.eat("NUMBER")
        else:
            raise SyntaxError("Kondisi tidak valid")
        return ASTNode("CONDITION", value=operator, children=[ASTNode("ID", left), ASTNode(token_type, right)])

    def parse_assignment(self) -> ASTNode:
        variable = self.eat("ID")
        self.eat("ASSIGN")
        token_type, token_value = self.current_token()
        if token_type == "ID":
            value = ASTNode("ID", self.eat("ID"))
        elif token_type == "NUMBER":
            value = ASTNode("NUMBER", self.eat("NUMBER"))
        else:
            raise SyntaxError("Statement tidak valid")
        return ASTNode("ASSIGNMENT", value=variable, children=[value])

    # 3. Analisis Semantik
    def semantic_analysis(self, ast: ASTNode):
        self.collect_variables(ast)
        for var_name, var_type in self.symbol_table.items():
            if var_type != "int":
                raise TypeError(f"Tipe data variabel {var_name} tidak valid")
        return True

    def collect_variables(self, node: ASTNode):
        if node.type == "ID":
            self.symbol_table[node.value] = "int"
        for child in node.children:
            self.collect_variables(child)

    # 4. Generasi Three Address Code (TAC)
    def new_label(self) -> str:
        label = f"L{self.label_counter}"
        self.label_counter += 1
        return label

    def generate_tac(self, ast: ASTNode) -> List[str]:
        condition = ast.children[0]
        if_statement = ast.children[1]
        else_statement = ast.children[2]
        label_else = self.new_label()
        label_end = self.new_label()
        cond_left = condition.children[0].value
        cond_op = condition.value
        cond_right = condition.children[1].value
        if_var = if_statement.value
        if_value = if_statement.children[0].value
        else_var = else_statement.value
        else_value = else_statement.children[0].value
        tac = [
            f"ifFalse {cond_left} {cond_op} {cond_right} goto {label_else}",
            f"{if_var} = {if_value}",
            f"goto {label_end}",
            f"{label_else}:",
            f"{else_var} = {else_value}",
            f"{label_end}:"
        ]
        return tac

    def print_ast(self, node: ASTNode, indent: int = 0) -> str:
        space = "  " * indent
        result = f"{space}{node.type}"
        if node.value is not None:
            result += f": {node.value}"
        result += "\n"
        for child in node.children:
            result += self.print_ast(child, indent + 1)
        return result

    def compile(self):
        tokens = self.lexical_analysis()
        ast = self.syntax_analysis()
        self.semantic_analysis(ast)
        tac = self.generate_tac(ast)
        return tokens, ast, self.symbol_table, tac


if __name__ == "__main__":
    source = "if ( x > 5 ) { y = 1 } else { y = 0 }"
    compiler = IfElseCompiler(source)
    tokens, ast, symbol_table, tac = compiler.compile()

    print("=== SOURCE CODE ===")
    print(source)
    print("\n=== HASIL ANALISIS LEKSIKAL / TOKEN ===")
    for token in tokens:
        print(token)
    print("\n=== ABSTRACT SYNTAX TREE (AST) ===")
    print(compiler.print_ast(ast))
    print("=== HASIL ANALISIS SEMANTIK ===")
    print("Validasi berhasil. Variabel yang ditemukan:")
    for name, tipe in symbol_table.items():
        print(f"{name} : {tipe}")
    print("\n=== THREE ADDRESS CODE (TAC) ===")
    for line in tac:
        print(line)
