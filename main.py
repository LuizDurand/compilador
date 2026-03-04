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
    lex:Lexer= None
    
    def parse_expression():
        resultado = 0

        if Parser.lex.next.kind != 'INT':
            raise Exception("[Parser] Unexpected token")
        
        resultado += Parser.lex.next.value
        Parser.lex.select_next()

        
        while Parser.lex.next.kind in ('PLUS', 'MINUS'):
            op = Parser.lex.next.kind
            Parser.lex.select_next()

            if Parser.lex.next.kind != 'INT':
                raise Exception(f"[Parser] Expected INT after {op}, got {Parser.lex.next.kind}")

            if op == 'PLUS':
                resultado += Parser.lex.next.value

            else:  
                resultado -= Parser.lex.next.value

            Parser.lex.select_next()


        return resultado

    def run(code: str):
        Parser.lex = Lexer(code)
        Parser.lex.select_next()               
        result = Parser.parse_expression()

        if Parser.lex.next.kind != 'EOF':      
            raise Exception(f"[Parser] Unexpected token {Parser.lex.next.kind} after end of expression")
        
        return result
    
    
def main():
    if len(sys.argv) < 2:
        print("[Main] Tamanho inválido para a operação")
        return
    
    code = sys.argv[1]

    print(Parser.run(code))

if __name__ == "__main__":
    main()