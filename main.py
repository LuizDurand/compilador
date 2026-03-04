import sys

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

        while self.position < tamanho and fonte[self.position].isspace():
            self.position += 1
        
        if self.position >= tamanho:
            self.next = Token('EOF', '')
            return

        if fonte[self.position] == '+':
            self.position += 1
            self.next = Token('PLUS', '+')
            return

        if fonte[self.position] == '-':
            self.position += 1
            self.next = Token('MINUS', '-')
            return
        
        if fonte[self.position].isdigit():
            start = self.position

            while self.position < tamanho and fonte[self.position].isdigit():
                self.position += 1

            valor = int(fonte[start:self.position])
            self.next = Token('INT', valor)
            return

class Parser:
    lexer = None

    @staticmethod
    def parse_expression():
        resultado = 0

        if Parser.lexer.next.kind != 'INT':
            raise Exception("[Parser] Unexpected token")

        resultado += Parser.lexer.next.value
        Parser.lexer.select_next()

        while Parser.lexer.next.kind in ('PLUS', 'MINUS'):
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()

            if Parser.lexer.next.kind != 'INT':
                raise Exception(f"[Parser] Expected INT after {op}, got {Parser.lexer.next.kind}")

            if op == 'PLUS':
                resultado += Parser.lexer.next.value
            else:
                resultado -= Parser.lexer.next.value

            Parser.lexer.select_next()

        return resultado

    @staticmethod
    def run(code: str):
        Parser.lexer = Lexer(code)
        Parser.lexer.select_next()
        result = Parser.parse_expression()

        if Parser.lexer.next.kind != 'EOF':
            raise Exception(f"[Parser] Unexpected token {Parser.lexer.next.kind} after end of expression")

        return result
    
    
def main():
    if len(sys.argv) < 2:
        print("[Main] Tamanho inválido para a operação")
        return
    
    code = sys.argv[1]

    print(Parser.run(code))

if __name__ == "__main__":
    main()