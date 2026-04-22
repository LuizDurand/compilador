import sys
from abc import ABC, abstractmethod
import re

# =========================
# Pre-processador (comentários)
# =========================
class PrePro:
    @staticmethod
    def filter(code: str) -> str:
        # Remove -- até o fim da linha, preservando a quebra
        # Não insere espaços extras nem remove quebras
        return re.sub(r"--[^\n]*", "", code)
    
# =========================
# Tabela de Símbolos
# =========================
class Variable:
    def __init__(self, value, vtype: str):
        self.value = value
        self.type = vtype
    
class SymbolTable:
    def __init__(self):
        self._table = {}

    def create_variable(self, name: str, vtype: str) -> None:
        if name in self._table:
            raise Exception(f"[Semantic] Variável '{name}' já declarada")
        if vtype not in ("number", "string", "boolean"):
            raise Exception(f"[Semantic] Tipo inválido: {vtype}")
        init = 0 if vtype == "number" else ("" if vtype == "string" else False)
        self._table[name] = Variable(init, vtype)

    def get_value(self, name: str) -> Variable:
        if name not in self._table:
            raise Exception(f"[Semantic] Variável '{name}' não definida")
        var = self._table[name]
        return Variable(var.value, var.type)

    def set_value(self, name: str, new_var: Variable) -> None:
        if name not in self._table:
            raise Exception(f"[Semantic] Variável '{name}' não definida")
        old = self._table[name]
        if old.type != new_var.type:
            raise Exception(f"[Semantic] Incompatível: '{name}' é {old.type} e recebeu {new_var.type}")
        old.value = new_var.value

class Node(ABC):
    def __init__(self, value, children):
        self.value = value
        self.children = children

    @abstractmethod
    def evaluate(self, st):
        pass


def _ensure_type(var: Variable, want: str, ctx: str):
    if var.type != want:
        raise Exception(f"[Semantic] {ctx}: esperado {want}, recebi {var.type}")


def _to_string(v: Variable) -> str:
    if v.type == "boolean":
        return "true" if v.value else "false"
    return str(v.value)

class BinOp(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self, st):
        left = self.children[0].evaluate(st)
        right = self.children[1].evaluate(st)
        op = self.value

        if op == "PLUS":
            if left.type == "number" and right.type == "number":
                return Variable(left.value + right.value, "number")
            if left.type == "string" or right.type == "string":
                return Variable(_to_string(left) + _to_string(right), "string")
            raise Exception("[Semantic] Operação '+' inválida para tipos fornecidos")

        if op == "CONCAT":
            return Variable(_to_string(left) + _to_string(right), "string")

        if op in ("MINUS", "MULT", "DIV"):
            _ensure_type(left, "number", op)
            _ensure_type(right, "number", op)
            if op == "MINUS":
                return Variable(left.value - right.value, "number")
            if op == "MULT":
                return Variable(left.value * right.value, "number")
            if right.value == 0:
                raise Exception("[Semantic] Division by zero")
            return Variable(left.value // right.value, "number")

        if op == "EQ":
            if left.type != right.type:
                raise Exception("[Semantic] Comparação '==' requer mesmo tipo")
            return Variable(left.value == right.value, "boolean")

        if op in ("LT", "GT"):
            if left.type == right.type and left.type in ("number", "string"):
                if op == "LT":
                    return Variable(left.value < right.value, "boolean")
                return Variable(left.value > right.value, "boolean")
            raise Exception(f"[Semantic] Operador '{op}' requer dois numbers ou duas strings")

        if op in ("AND", "OR"):
            _ensure_type(left, "boolean", op)
            _ensure_type(right, "boolean", op)
            if op == "AND":
                return Variable(left.value and right.value, "boolean")
            return Variable(left.value or right.value, "boolean")

        raise Exception(f"[Semantic] Operador binário desconhecido: {op}")

class IntVal(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self, st):
        return Variable(int(self.value), "number")


class StringVal(Node):
    def evaluate(self, st):
        return Variable(str(self.value), "string")


class BoolVal(Node):
    def evaluate(self, st):
        return Variable(bool(self.value), "boolean")
    
class UnOp(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self, st):
        val = self.children[0].evaluate(st)

        if self.value == "PLUS":
            _ensure_type(val, "number", "unário +")
            return Variable(+val.value, "number")

        if self.value == "NOT":
            _ensure_type(val, "boolean", "not")
            return Variable(not val.value, "boolean")

        _ensure_type(val, "number", "unário -")
        return Variable(-val.value, "number")
        
class Identifier(Node):
    # value = nome da variável (string), sem filhos
    def evaluate(self, st: SymbolTable):
        return st.get_value(self.value)

class Assignment(Node):
    # children[0] = Identifier (NÃO avaliar), children[1] = expressão
    def evaluate(self, st: SymbolTable):
        name = self.children[0].value
        val = self.children[1].evaluate(st)
        st.set_value(name, val)
        # sem retorno


class VarDec(Node):
    # value = number|string|boolean
    # children[0] = Identifier, children[1] opcional = expressão
    def evaluate(self, st: SymbolTable):
        ident = self.children[0]
        st.create_variable(ident.value, self.value)
        if len(self.children) > 1:
            rhs = self.children[1].evaluate(st)
            if rhs.type != self.value:
                raise Exception(f"[Semantic] Incompatível: '{ident.value}' é {self.value} e recebeu {rhs.type}")
            st.set_value(ident.value, rhs)

class Print(Node):
    # children[0] = expressão
    def evaluate(self, st: SymbolTable):
        val = self.children[0].evaluate(st)
        if val.type == "boolean":
            print("true" if val.value else "false")
        else:
            print(val.value)
        # sem retorno

class Block(Node):
    # children = lista de instruções
    def evaluate(self, st: SymbolTable):
        for child in self.children:
            child.evaluate(st)
        # sem retorno

class NoOp(Node):
    def evaluate(self, st: SymbolTable):
        # não faz nada
        return None

class If(Node):
    def evaluate(self, st: SymbolTable):
        cond = self.children[0].evaluate(st)
        _ensure_type(cond, "boolean", "if")
        if cond.value:
            self.children[1].evaluate(st)
        elif len(self.children) > 2:
            self.children[2].evaluate(st)

class While(Node):
    def evaluate(self, st: SymbolTable):
        while True:
            cond = self.children[0].evaluate(st)
            _ensure_type(cond, "boolean", "while")
            if not cond.value:
                break
            self.children[1].evaluate(st)

class Read(Node):
    def evaluate(self, st: SymbolTable):
        try:
            return Variable(int(input()), "number")
        except Exception:
            raise Exception("[Semantic] Invalid input for read()")

class Token:
    def __init__(self, kind, value):
        self.kind = kind
        self.value = value

class Lexer:
    RESERVED = {
        "print": "PRINT",
        "if": "IF",
        "else": "ELSE",
        "while": "WHILE",
        "read": "READ",
        "local": "VAR",
        "true": "BOOL",
        "false": "BOOL",
        "string": "TYPE",
        "number": "TYPE",
        "boolean": "TYPE",
        "then": "OPEN_IF_BRA",
        "do": "OPEN_BRA",
        "end": "CLOSE_BRA",
        "and": "AND",
        "or": "OR",
        "not": "NOT",
    }

    def __init__(self, source: str):
        self.source = source
        self.position = 0
        self.next = None

    def select_next(self):
        fonte = self.source
        tamanho = len(fonte)

        # Skip spaces/tabs but keep newlines as END tokens
        while self.position < tamanho and fonte[self.position] in (' ', '\t', '\r'):
            self.position += 1

        # End of input
        if self.position >= tamanho:
            self.next = Token('EOF', '')
            return

        # String literal: everything between double quotes
        if fonte[self.position] == '"':
            self.position += 1
            start = self.position
            while self.position < tamanho and fonte[self.position] != '"':
                self.position += 1
            if self.position >= tamanho:
                raise Exception("[Lexer] String sem aspas de fechamento")
            lexeme = fonte[start:self.position]
            self.position += 1
            self.next = Token('STR', lexeme)
            return

        ch = fonte[self.position]

        # Operators
        if ch == '+':
            self.position += 1
            self.next = Token('PLUS', '+')
            return

        if ch == '-':
            self.position += 1
            self.next = Token('MINUS', '-')
            return

        if ch == '\n':
            self.position += 1
            self.next = Token('END', '\n')
            return
        
        if fonte[self.position] == '*':
            self.position += 1
            self.next = Token('MULT', '*')
            return
        
        if fonte[self.position] == '/':
            self.position += 1
            self.next = Token('DIV', '/')
            return
        
        if fonte[self.position] == '(':
            self.position += 1
            self.next = Token('OPEN_PAR', '(')
            return
        
        if fonte[self.position] == ')':
            self.position += 1
            self.next = Token('CLOSE_PAR', ')')
            return

        if ch == '=' and self.position + 1 < tamanho and fonte[self.position + 1] == '=':
            self.position += 2
            self.next = Token('EQ', '==')
            return

        if ch == '.' and self.position + 1 < tamanho and fonte[self.position + 1] == '.':
            self.position += 2
            self.next = Token('CONCAT', '..')
            return

        if ch == ':':
            self.position += 1
            self.next = Token('COLON', ':')
            return

        if ch == '<':
            self.position += 1
            self.next = Token('LT', '<')
            return

        if ch == '>':
            self.position += 1
            self.next = Token('GT', '>')
            return
        
        if ch == '=':
            self.position += 1
            self.next = Token('ASSIGN', '=')
            return
        
        # Integer literal
        if ch.isdigit():
            start = self.position
            while self.position < tamanho and fonte[self.position].isdigit():
                self.position += 1
            valor = int(fonte[start:self.position])
            self.next = Token('INT', valor)
            return
        
        # Identificador (começa com letra, pode conter letra/dígito/_)
        if ch.isalpha():
            start = self.position
            self.position += 1
            while (self.position < tamanho and
                   (fonte[self.position].isalnum() or fonte[self.position] == '_')):
                self.position += 1
            ident = fonte[start:self.position]

            if ident in Lexer.RESERVED:
                kind = Lexer.RESERVED[ident]
                if kind == 'BOOL':
                    self.next = Token('BOOL', True if ident == 'true' else False)
                elif kind == 'TYPE':
                    self.next = Token('TYPE', ident)
                else:
                    self.next = Token(kind, ident)
            else:
                self.next = Token('IDEN', ident)
            return

        # Invalid character
        raise Exception(f"[Lexer] Invalid character: '{ch}'")

class Parser:
    lexer = None

    @staticmethod
    def parse_program():
        # Program := { Statement [END] } EOF
        children = []
        while Parser.lexer.next.kind != 'EOF':
            stmt = Parser.parse_statement()
            children.append(stmt)
            while Parser.lexer.next.kind == 'END':
                Parser.lexer.select_next()
        return Block(None, children)

    @staticmethod
    def parse_block():
        if Parser.lexer.next.kind != 'OPEN_BRA':
            raise Exception("[Parser] Expected 'do'")

        Parser.lexer.select_next()
        children = []

        while Parser.lexer.next.kind != 'CLOSE_BRA':
            if Parser.lexer.next.kind == 'EOF':
                raise Exception("[Parser] Unexpected EOF")

            stmt = Parser.parse_statement()
            children.append(stmt)
            while Parser.lexer.next.kind == 'END':
                Parser.lexer.select_next()

        Parser.lexer.select_next()
        return Block(None, children)

    @staticmethod
    def parse_statement():
        tok = Parser.lexer.next

        if tok.kind == 'OPEN_BRA':
            return Parser.parse_block()

        if tok.kind == 'VAR':
            Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'IDEN':
                raise Exception("[Parser] Esperado identificador após 'local'")
            ident = Identifier(Parser.lexer.next.value, [])
            Parser.lexer.select_next()

            # Lua-style declaration: local id type
            # Keep ':' optional for compatibility with previous format.
            if Parser.lexer.next.kind == 'COLON':
                Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'TYPE':
                raise Exception("[Parser] Esperado tipo após identificador em declaração")
            var_type = Parser.lexer.next.value
            Parser.lexer.select_next()

            if Parser.lexer.next.kind == 'ASSIGN':
                Parser.lexer.select_next()
                expr = Parser.parse_bool_expression()
                return VarDec(var_type, [ident, expr])

            return VarDec(var_type, [ident])

        if tok.kind == 'IF':
            Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Expected '('")
            Parser.lexer.select_next()

            condition = Parser.parse_bool_expression()

            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Expected ')'")
            Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'OPEN_IF_BRA':
                raise Exception("[Parser] Expected 'then'")
            Parser.lexer.select_next()

            then_children = []
            while Parser.lexer.next.kind not in ('ELSE', 'CLOSE_BRA', 'EOF'):
                then_children.append(Parser.parse_statement())
                while Parser.lexer.next.kind == 'END':
                    Parser.lexer.select_next()

            then_block = Block(None, then_children)

            if Parser.lexer.next.kind == 'ELSE':
                Parser.lexer.select_next()
                else_children = []
                while Parser.lexer.next.kind not in ('CLOSE_BRA', 'EOF'):
                    else_children.append(Parser.parse_statement())
                    while Parser.lexer.next.kind == 'END':
                        Parser.lexer.select_next()

                if Parser.lexer.next.kind != 'CLOSE_BRA':
                    raise Exception("[Parser] Expected 'end'")
                Parser.lexer.select_next()

                return If(None, [condition, then_block, Block(None, else_children)])

            if Parser.lexer.next.kind != 'CLOSE_BRA':
                raise Exception("[Parser] Expected 'end'")
            Parser.lexer.select_next()

            return If(None, [condition, then_block])

        if tok.kind == 'WHILE':
            Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Expected '('")
            Parser.lexer.select_next()

            condition = Parser.parse_bool_expression()

            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Expected ')'")
            Parser.lexer.select_next()

            body = Parser.parse_block()
            return While(None, [condition, body])

        if tok.kind == 'IDEN':
            # Assignment: IDEN ASSIGN Expression
            ident_name = tok.value
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'ASSIGN':
                raise Exception("[Parser] Esperado '=' após identificador em atribuição")
            Parser.lexer.select_next()
            expr = Parser.parse_bool_expression()
            return Assignment(None, [Identifier(ident_name, []), expr])

        if tok.kind == 'PRINT':
            # PRINT '(' Expression ')'
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Esperado '(' após PRINT")
            Parser.lexer.select_next()
            expr = Parser.parse_bool_expression()
            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Esperado ')' após expressão de PRINT")
            Parser.lexer.select_next()
            return Print(None, [expr])

        if tok.kind == 'END':
            # linha vazia ; -> NoOp (consumo em parseProgram)
            Parser.lexer.select_next()
            return NoOp(None, [])

        # Também permitir EOF direto como no-op quando não há nada
        if tok.kind == 'EOF':
            return NoOp(None, [])

        raise Exception(f"[Parser] Instrução inválida começando em token {tok.kind}")

    @staticmethod
    def parse_bool_expression():
        node = Parser.parse_bool_term()

        while Parser.lexer.next.kind == 'OR':
            Parser.lexer.select_next()
            node = BinOp('OR', [node, Parser.parse_bool_term()])

        return node

    @staticmethod
    def parse_bool_term():
        node = Parser.parse_rel_expression()

        while Parser.lexer.next.kind == 'AND':
            Parser.lexer.select_next()
            node = BinOp('AND', [node, Parser.parse_rel_expression()])

        return node

    @staticmethod
    def parse_rel_expression():
        node = Parser.parse_expression()

        while Parser.lexer.next.kind in ('EQ', 'LT', 'GT'):
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()
            node = BinOp(op, [node, Parser.parse_expression()])

        return node

    @staticmethod
    def parse_expression():
        filhos = []
        # Defensive: lexer must have produced a token
        if Parser.lexer is None or Parser.lexer.next is None:
            raise Exception("[Parser] Unexpected token")

        resultado = Parser.parse_term()

        while Parser.lexer.next is not None and Parser.lexer.next.kind in ('PLUS', 'MINUS', 'CONCAT'):
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()

            prox = Parser.parse_term()

            filhos = [resultado, prox]

            resultado = BinOp(op, filhos) 

        return resultado
    
    @staticmethod
    def parse_term():
        filhos = []
        resultado = Parser.parse_factor()
        
        while Parser.lexer.next is not None and Parser.lexer.next.kind in ('MULT', 'DIV'):
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()

            prox = Parser.parse_factor()

            filhos = [resultado, prox]

            resultado = BinOp(op, filhos)

        return resultado

    @staticmethod
    def parse_factor():
        if Parser.lexer.next is None:
            raise Exception("[Parser] Unexpected end of input")

        unary_ops = []
        while Parser.lexer.next.kind in ('PLUS', 'MINUS', 'NOT'):
            unary_ops.append(Parser.lexer.next.kind)
            Parser.lexer.select_next()

        if Parser.lexer.next.kind == 'INT':
            resultado = Parser.lexer.next.value
            Parser.lexer.select_next()
            node = IntVal(resultado, [])

        elif Parser.lexer.next.kind == 'STR':
            resultado = Parser.lexer.next.value
            Parser.lexer.select_next()
            node = StringVal(resultado, [])

        elif Parser.lexer.next.kind == 'BOOL':
            resultado = Parser.lexer.next.value
            Parser.lexer.select_next()
            node = BoolVal(resultado, [])
        
        elif Parser.lexer.next.kind == 'IDEN':
            name = Parser.lexer.next.value
            Parser.lexer.select_next()
            node = Identifier(name, [])

        elif Parser.lexer.next.kind == 'READ':
            Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Expected '(' after read")
            Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Expected ')' after read(")
            Parser.lexer.select_next()

            node = Read(None, [])

        elif Parser.lexer.next.kind == 'OPEN_PAR':
            Parser.lexer.select_next() 
            exp = Parser.parse_bool_expression()

            if Parser.lexer.next is None or Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Expected closing parenthesis")
            
            Parser.lexer.select_next()

            node = exp
        
        else:
            raise Exception(f"[Parser] Unexpected token {Parser.lexer.next.kind}")

        for op in reversed(unary_ops):
            node = UnOp(op, [node])

        return node

    @staticmethod
    def run(code: str):
        Parser.lexer = Lexer(code)
        Parser.lexer.select_next()

        ast = Parser.parse_program()

        if Parser.lexer.next is None:
            raise Exception("[Parser] Unexpected token")

        if Parser.lexer.next.kind != 'EOF':
            raise Exception(f"[Parser] Unexpected token {Parser.lexer.next.kind} after end of expression")

        return ast

def main():
    if len(sys.argv) < 2:
        print("[Main] Tamanho inválido para a operação", file=sys.stderr)
        return

    filename = sys.argv[1]

    try:
        with open(filename, "r", encoding="utf-8") as f:
            raw_code = f.read()
    except Exception as e:
        print(f"[Main] Erro ao ler arquivo: {e}")
        return

    try:
        cleaned = PrePro.filter(raw_code + "\n")
        ast = Parser.run(cleaned)
        st = SymbolTable()
        ast.evaluate(st)
    except Exception as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()