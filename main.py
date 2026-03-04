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

        if ch == '^':
            self.position += 1
            self.next = Token('XOR', '^')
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
        # Defensive: lexer must have produced a token
        if Parser.lexer is None or Parser.lexer.next is None:
            raise Exception("[Parser] Unexpected token")

        resultado = 0

        if Parser.lexer.next.kind != 'INT':
            raise Exception("[Parser] Unexpected token")

        resultado += Parser.lexer.next.value
        Parser.lexer.select_next()

        while Parser.lexer.next is not None and Parser.lexer.next.kind in ('PLUS', 'MINUS', 'XOR'):
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()

            if Parser.lexer.next is None or Parser.lexer.next.kind != 'INT':
                got = Parser.lexer.next.kind if Parser.lexer.next is not None else "None"
                raise Exception(f"[Parser] Expected INT after {op}, got {got}")

            if op == 'PLUS':
                resultado += Parser.lexer.next.value
            elif op == 'MINUS':
                resultado -= Parser.lexer.next.value
            else:  # XOR
                resultado ^= Parser.lexer.next.value

            Parser.lexer.select_next()

        return resultado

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
        print(Parser.run(code))
    except Exception as e:
        # Autograder wants errors prefixed with [Lexer], [Parser], or [Semantic]
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()