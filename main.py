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
    def __init__(self, value: int):
        self.value = int(value)
    
class SymbolTable:
    def __init__(self):
        self._table = {}

    def get_value(self, name: str) -> int:
        if name not in self._table:
            raise Exception(f"[Semantic] Variável '{name}' não definida")
        return int(self._table[name].value)

    def set_value(self, name: str, value: int) -> None:
        self._table[name] = Variable(int(value))

class Node(ABC):
    def __init__(self, value, children):
        self.value = value
        self.children = children

    @abstractmethod
    def evaluate(self, st):
        pass

class BinOp(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self, st):
        resultado = 0

        if self.value == "PLUS":
            resultado = self.children[0].evaluate(st) + self.children[1].evaluate(st)

        if self.value == "MINUS":
            resultado = self.children[0].evaluate(st) - self.children[1].evaluate(st)

        if self.value == "DIV":
            divisor = self.children[1].evaluate(st)
            if divisor == 0:
                raise Exception("[Semantic] Division by zero")
            resultado = self.children[0].evaluate(st) // divisor

        if self.value == "MULT":
            resultado = self.children[0].evaluate(st) * self.children[1].evaluate(st)

        return resultado 

class IntVal(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self, st):
        return self.value
    
class UnOp(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self, st):
        val = self.children[0].evaluate(st)

        if self.value == "PLUS":
            return val
        
        else:
            return -val
        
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

class Print(Node):
    # children[0] = expressão
    def evaluate(self, st: SymbolTable):
        val = self.children[0].evaluate(st)
        print(val)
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

class Token:
    def __init__(self, kind, value):
        self.kind = kind
        self.value = value

class Lexer:
    RESERVED = {
        "print": "PRINT",
        "log": "PRINT",   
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

            # >>> NÃO usar .upper()
            if ident in Lexer.RESERVED:
                self.next = Token(Lexer.RESERVED[ident], ident)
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
            # permite linhas vazias com ; repetidos
            stmt = Parser.parse_statement()
            children.append(stmt)
            # Consome zero ou mais END após uma instrução (tolerante)
            while Parser.lexer.next.kind == 'END':
                Parser.lexer.select_next()
        return Block(None, children)

    @staticmethod
    def parse_statement():
        tok = Parser.lexer.next

        if tok.kind == 'IDEN':
            # Assignment: IDEN ASSIGN Expression
            ident_name = tok.value
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'ASSIGN':
                raise Exception("[Parser] Esperado '=' após identificador em atribuição")
            Parser.lexer.select_next()
            expr = Parser.parse_expression()
            return Assignment(None, [Identifier(ident_name, []), expr])

        if tok.kind == 'PRINT':
            # PRINT '(' Expression ')'
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Esperado '(' após PRINT")
            Parser.lexer.select_next()
            expr = Parser.parse_expression()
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
    def parse_expression():
        filhos = []
        # Defensive: lexer must have produced a token
        if Parser.lexer is None or Parser.lexer.next is None:
            raise Exception("[Parser] Unexpected token")

        resultado = Parser.parse_term()

        while Parser.lexer.next is not None and Parser.lexer.next.kind in ('PLUS', 'MINUS'):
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

        if Parser.lexer.next.kind == 'INT':
            resultado = Parser.lexer.next.value
            Parser.lexer.select_next()
            return IntVal(resultado, [])
        
        if Parser.lexer.next.kind == 'IDEN':
            name = Parser.lexer.next.value
            Parser.lexer.select_next()
            return Identifier(name, [])

        if Parser.lexer.next.kind == 'PLUS':
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()
            filho = Parser.parse_factor()
            return UnOp(op, [filho])

        if Parser.lexer.next.kind == 'MINUS':
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()
            filho = Parser.parse_factor()
            return UnOp(op, [filho])

        if Parser.lexer.next.kind == 'OPEN_PAR':
            Parser.lexer.select_next() 
            exp = Parser.parse_expression()

            if Parser.lexer.next is None or Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Expected closing parenthesis")
            
            Parser.lexer.select_next()
            
            return exp
        
        # Token inesperado
        raise Exception(f"[Parser] Unexpected token {Parser.lexer.next.kind}")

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