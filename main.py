import sys
from abc import ABC, abstractmethod

class Node(ABC):
    def __init__(self, value, children):
        self.value = value
        self.children = children

    @abstractmethod
    def evaluate(self):
        pass

class BinOp(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self):
        resultado = 0

        if self.value == "PLUS":
            resultado = self.children[0].evaluate() + self.children[1].evaluate()

        if self.value == "MINUS":
            resultado = self.children[0].evaluate() - self.children[1].evaluate()

        if self.value == "DIV":
            divisor = self.children[1].evaluate()
            if divisor == 0:
                raise Exception("[Semantic] Division by zero")
            resultado = self.children[0].evaluate() // divisor

        if self.value == "MULT":
            resultado = self.children[0].evaluate() * self.children[1].evaluate()

        return resultado 

class IntVal(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self):
        return self.value
    
class UnOp(Node):
    def __init__(self, value, children):
        super().__init__(value, children)

    def evaluate(self):
        val = self.children.evaluate()

        if self.value == "PLUS":
            return val
        
        else:
            return -val

class Token:
    def __init__(self, kind, value):
        self.kind = kind
        self.value = value

class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.position = 0
        self.next = None

    def select_next(self):
        fonte = self.source
        tamanho = len(fonte)

        # Skip whitespace
        while self.position < tamanho and fonte[self.position].isspace():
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

        # Integer literal
        if ch.isdigit():
            start = self.position
            while self.position < tamanho and fonte[self.position].isdigit():
                self.position += 1
            valor = int(fonte[start:self.position])
            self.next = Token('INT', valor)
            return

        # Invalid character
        raise Exception(f"[Lexer] Invalid character: '{ch}'")

class Parser:
    lexer = None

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
            return IntVal(resultado, 0)

        if Parser.lexer.next.kind == 'PLUS':
            op = Parser.lexer.select_next() 
            filho = Parser.parse_factor()
            return UnOp(op, filho)

        if Parser.lexer.next.kind == 'MINUS':
            op = Parser.lexer.select_next() 
            filho = Parser.parse_factor()
            return UnOp(op, filho)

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

        result = Parser.parse_expression()

        if Parser.lexer.next is None:
            raise Exception("[Parser] Unexpected token")

        if Parser.lexer.next.kind != 'EOF':
            raise Exception(f"[Parser] Unexpected token {Parser.lexer.next.kind} after end of expression")

        return result

def main():
    if len(sys.argv) < 2:
        print("[Main] Tamanho inválido para a operação", file=sys.stderr)
        return

    code = sys.argv[1]

    try:
        print(Parser.run(code).evaluate())
    except Exception as e:
        # Autograder wants errors prefixed with [Lexer], [Parser], or [Semantic]
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()