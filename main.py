import sys
import os
from abc import ABC, abstractmethod
import re

class PrePro:
    @staticmethod
    def filter(code: str) -> str:
        return re.sub(r"--[^\n]*", "", code)

class Code:
    instructions = []

    @staticmethod
    def append(code: str) -> None:
        Code.instructions.append(code)

    @staticmethod
    def dump(filename: str) -> None:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("section .data\n  format_out: db \"%d\", 10, 0\n  format_in:  db \"%d\", 0\n  scan_int:   dd 0\n\n")
            f.write("section .text\n  extern printf\n  extern scanf\n  global _start\n\n")
            f.write("_start:\n  push ebp\n  mov  ebp, esp\n\n  ; --- início do código gerado ---\n")
            f.write("\n".join(Code.instructions))
            f.write("\n  ; --- fim do código gerado ---\n\n")
            f.write("  mov esp, ebp\n  pop ebp\n  mov eax, 1\n  xor ebx, ebx\n  int 0x80\n")

class Variable:
    def __init__(self, value, vtype: str, shift: int = 0, is_function: bool = False):
        self.value = value
        self.type = vtype
        self.shift = shift
        self.is_function = is_function

class SymbolTable:
    def __init__(self, parent=None):
        self._table = {}
        self._next_shift = 0
        self.parent = parent

    def create_variable(self, name: str, vtype: str) -> None:
        if name in self._table:
            raise Exception(f"[Semantic] Variável '{name}' já declarada")
        if vtype not in ("number", "string", "boolean"):
            raise Exception(f"[Semantic] Tipo inválido: {vtype}")
        self._next_shift += 4
        shift = self._next_shift
        Code.append(f"  sub esp, 4")
        init = 0 if vtype == "number" else ("" if vtype == "string" else False)
        self._table[name] = Variable(init, vtype, shift, is_function=False)

    def get_value(self, name: str) -> Variable:
        if name in self._table:
            return self._table[name]
        if self.parent:
            return self.parent.get_value(name)
        raise Exception(f"[Semantic] Variável '{name}' não definida")

    def set_value(self, name: str, new_var: Variable) -> None:
        if name in self._table:
            old = self._table[name]
            if old.is_function:
                raise Exception(f"[Semantic] '{name}' é função, não pode receber atribuição")
            if old.type != new_var.type:
                raise Exception(f"[Semantic] Incompatível: '{name}' é {old.type} e recebeu {new_var.type}")
            old.value = new_var.value
            return
        if self.parent:
            self.parent.set_value(name, new_var)
            return
        raise Exception(f"[Semantic] Variável '{name}' não definida")


class Node(ABC):
    id = 0

    @staticmethod
    def new_id() -> int:
        Node.id += 1
        return Node.id

    def __init__(self, value, children):
        self.value = value
        self.children = children or []
        self.uid = Node.new_id()

    @abstractmethod
    def evaluate(self, st):
        pass

    @abstractmethod
    def generate(self, st):
        pass

def _ensure_type(var: Variable, want: str, ctx: str):
    if var.type != want:
        raise Exception(f"[Semantic] {ctx}")

def _to_string(v: Variable) -> str:
    return "true" if (v.type == "boolean" and v.value) else ("false" if v.type == "boolean" else str(v.value))

class BinOp(Node):
    def evaluate(self, st):
        left = self.children[0].evaluate(st)
        right = self.children[1].evaluate(st)
        op = self.value
        if op == "PLUS":
            if left.type == "number" and right.type == "number":
                return Variable(left.value + right.value, "number")
            if left.type == "string" or right.type == "string":
                return Variable(_to_string(left) + _to_string(right), "string")
        if op == "CONCAT":
            return Variable(_to_string(left) + _to_string(right), "string")
        if op in ("MINUS", "MULT", "DIV"):
            _ensure_type(left, "number", op)
            _ensure_type(right, "number", op)
            if op == "MINUS": return Variable(left.value - right.value, "number")
            if op == "MULT": return Variable(left.value * right.value, "number")
            if right.value == 0: raise Exception("[Semantic] Division by zero")
            return Variable(left.value // right.value, "number")
        if op == "EQ":
            if left.type != right.type: raise Exception("[Semantic] Tipos diferentes")
            return Variable(left.value == right.value, "boolean")
        if op in ("LT", "GT"):
            if left.type != right.type:
                raise Exception("[Semantic] Tipos diferentes")
            if left.type not in ("number", "string"):
                raise Exception("[Semantic] Operador inválido")
            return Variable((left.value < right.value) if op == "LT" else (left.value > right.value), "boolean")
        if op in ("AND", "OR"):
            _ensure_type(left, "boolean", op)
            _ensure_type(right, "boolean", op)
            return Variable((left.value and right.value) if op == "AND" else (left.value or right.value), "boolean")
        raise Exception(f"[Semantic] Operador desconhecido")

    def generate(self, st):
        self.children[0].generate(st)
        Code.append("  push eax")
        self.children[1].generate(st)
        Code.append("  pop ecx")
        op = self.value
        if op == "PLUS": Code.append("  add eax, ecx")
        elif op == "MINUS": Code.append("  sub ecx, eax"); Code.append("  mov eax, ecx")
        elif op == "MULT": Code.append("  imul ecx")
        elif op == "DIV": Code.append("  mov ebx, eax"); Code.append("  mov eax, ecx"); Code.append("  cdq"); Code.append("  idiv ebx")
        elif op == "LT": Code.append("  cmp ecx, eax"); Code.append("  mov eax, 0"); Code.append("  mov ecx, 1"); Code.append("  cmovl eax, ecx")
        elif op == "GT": Code.append("  cmp ecx, eax"); Code.append("  mov eax, 0"); Code.append("  mov ecx, 1"); Code.append("  cmovg eax, ecx")
        elif op == "EQ": Code.append("  cmp ecx, eax"); Code.append("  mov eax, 0"); Code.append("  mov ecx, 1"); Code.append("  cmove eax, ecx")
        elif op in ("AND", "OR"): 
            if op == "AND": Code.append("  and eax, ecx")
            else: Code.append("  or eax, ecx")
            Code.append("  cmp eax, 0"); Code.append("  mov eax, 0"); Code.append("  mov ecx, 1"); Code.append("  cmovne eax, ecx")

class UnOp(Node):
    def evaluate(self, st):
        val = self.children[0].evaluate(st)
        if self.value == "PLUS": return Variable(+val.value, "number")
        if self.value == "NOT":
            _ensure_type(val, "boolean", self.value)
            return Variable(not val.value, "boolean")
        return Variable(-val.value, "number")

    def generate(self, st):
        self.children[0].generate(st)
        if self.value == "MINUS": Code.append("  neg eax")
        elif self.value == "NOT": Code.append("  cmp eax, 0"); Code.append("  mov eax, 0"); Code.append("  mov ecx, 1"); Code.append("  cmove eax, ecx")

class IntVal(Node):
    def evaluate(self, st):
        return Variable(int(self.value), "number")
    def generate(self, st):
        Code.append(f"  mov eax, {int(self.value)}")

class StringVal(Node):
    def evaluate(self, st):
        return Variable(str(self.value), "string")
    def generate(self, st):
        pass

class BoolVal(Node):
    def evaluate(self, st):
        return Variable(bool(self.value), "boolean")
    def generate(self, st):
        Code.append(f"  mov eax, {1 if self.value else 0}")

class Identifier(Node):
    def evaluate(self, st):
        var = st.get_value(self.value)
        if var.is_function:
            raise Exception(f"[Semantic] '{self.value}' é função, não pode ser usado como valor")
        return var
    def generate(self, st):
        var = st.get_value(self.value)
        Code.append(f"  mov eax, [ebp-{var.shift}]")

class Assignment(Node):
    def evaluate(self, st):
        st.set_value(self.children[0].value, self.children[1].evaluate(st))
    def generate(self, st):
        var = st.get_value(self.children[0].value)
        self.children[1].generate(st)
        Code.append(f"  mov [ebp-{var.shift}], eax")

class VarDec(Node):
    def evaluate(self, st):
        st.create_variable(self.children[0].value, self.value)
        if len(self.children) > 1:
            rhs = self.children[1].evaluate(st)
            if rhs.type != self.value: raise Exception("[Semantic] Tipo incompat")
            st.set_value(self.children[0].value, rhs)

    def generate(self, st):
        st.create_variable(self.children[0].value, self.value)
        if len(self.children) > 1:
            self.children[1].generate(st)
            var = st.get_value(self.children[0].value)
            Code.append(f"  mov [ebp-{var.shift}], eax")

class Print(Node):
    def evaluate(self, st):
        val = self.children[0].evaluate(st)
        print("true" if (val.type == "boolean" and val.value) else ("false" if val.type == "boolean" else val.value))
    def generate(self, st):
        self.children[0].generate(st)
        Code.append("  push eax")
        Code.append("  push format_out")
        Code.append("  call printf")
        Code.append("  add esp, 8")

class Return(Node):
    def evaluate(self, st):
        if len(self.children) == 0:
            return Variable(None, "void")
        return self.children[0].evaluate(st)
    def generate(self, st):
        raise NotImplementedError("[Codegen] Return não suportado no R8")

class Block(Node):
    def evaluate(self, st):
        for c in self.children:
            if isinstance(c, Block):
                inner = SymbolTable(parent=st)
                result = c.evaluate(inner)
            else:
                result = c.evaluate(st)
            if isinstance(c, Return):
                return result
            if result is not None and isinstance(c, (Block, If, While)):
                return result
    def generate(self, st):
        for c in self.children: c.generate(st)

class NoOp(Node):
    def evaluate(self, st): pass
    def generate(self, st): pass

class If(Node):
    def evaluate(self, st):
        cond = self.children[0].evaluate(st)
        _ensure_type(cond, "boolean", "IF")
        if cond.value:
            result = self.children[1].evaluate(st)
            if result is not None:
                return result
        elif len(self.children) > 2:
            result = self.children[2].evaluate(st)
            if result is not None:
                return result

    def generate(self, st):
        self.children[0].generate(st)
        Code.append("  cmp eax, 0")
        if len(self.children) > 2:
            Code.append(f"  je else_{self.uid}")
            self.children[1].generate(st)
            Code.append(f"  jmp exit_{self.uid}")
            Code.append(f"else_{self.uid}:")
            self.children[2].generate(st)
            Code.append(f"exit_{self.uid}:")
        else:
            Code.append(f"  je exit_{self.uid}")
            self.children[1].generate(st)
            Code.append(f"exit_{self.uid}:")

class While(Node):
    def evaluate(self, st):
        while True:
            cond = self.children[0].evaluate(st)
            _ensure_type(cond, "boolean", "WHILE")
            if not cond.value:
                break
            result = self.children[1].evaluate(st)
            if result is not None:
                return result

    def generate(self, st):
        Code.append(f"loop_{self.uid}:")
        self.children[0].generate(st)
        Code.append("  cmp eax, 0")
        Code.append(f"  je exit_{self.uid}")
        self.children[1].generate(st)
        Code.append(f"  jmp loop_{self.uid}")
        Code.append(f"exit_{self.uid}:")

class Read(Node):
    def evaluate(self, st):
        return Variable(int(input()), "number")
    def generate(self, st):
        Code.append("  push dword scan_int")
        Code.append("  push dword format_in")
        Code.append("  call scanf")
        Code.append("  add esp, 8")
        Code.append("  mov eax, [scan_int]")

class FuncDec(Node):
    def evaluate(self, st):
        name = self.children[0].value
        if name in st._table:
            raise Exception(f"[Semantic] Função/variável '{name}' já declarada")
        st._table[name] = Variable(self, self.value, shift=0, is_function=True)

    def generate(self, st):
        raise NotImplementedError("[Codegen] Funções não suportadas no R8")


class FuncCall(Node):
    def evaluate(self, st):
        sym = st.get_value(self.value)
        if not sym.is_function:
            raise Exception(f"[Semantic] '{self.value}' não é função")
        func = sym.value
        decl_params = func.children[1:-1]
        if len(decl_params) != len(self.children):
            raise Exception(f"[Semantic] Chamada de '{self.value}' com {len(self.children)} arg(s); esperados {len(decl_params)}")
        call_st = SymbolTable(parent=st)
        for pnode, arg_expr in zip(decl_params, self.children):
            pname = pnode.children[0].value
            ptype = pnode.value
            call_st.create_variable(pname, ptype)
            aval = arg_expr.evaluate(st)
            if aval.type != ptype:
                raise Exception(f"[Semantic] Parâmetro '{pname}' espera {ptype}, recebeu {aval.type}")
            call_st.set_value(pname, aval)
        result = func.children[-1].evaluate(call_st)
        if result is None:
            if sym.type == "void":
                return None
            raise Exception(f"[Semantic] Função '{self.value}' deveria retornar {sym.type}, mas não retornou")
        if sym.type == "void":
            return None
        if result.type != sym.type:
            raise Exception(f"[Semantic] Retorno de '{self.value}' deveria ser {sym.type}, mas foi {result.type}")
        return result

    def generate(self, st):
        raise NotImplementedError("[Codegen] Chamada de função não suportada no R8")

class Token:
    def __init__(self, kind, value):
        self.kind = kind
        self.value = value

class Lexer:
    RESERVED = {"print": "PRINT", "if": "IF", "else": "ELSE", "while": "WHILE", "read": "READ", 
                "local": "VAR", "true": "BOOL", "false": "BOOL", "string": "TYPE", "number": "TYPE", 
                "boolean": "TYPE", "then": "OPEN_IF_BRA", "do": "OPEN_BRA", "end": "CLOSE_BRA",
                "and": "AND", "or": "OR", "not": "NOT", "function": "FUNC", "return": "RETURN"}

    def __init__(self, source: str):
        self.source = source
        self.position = 0
        self.next = None

    def select_next(self):
        fonte = self.source
        tamanho = len(fonte)
        while self.position < tamanho and fonte[self.position] in (' ', '\t', '\r'): self.position += 1
        if self.position >= tamanho: self.next = Token('EOF', ''); return
        if fonte[self.position] == '"':
            self.position += 1
            start = self.position
            while self.position < tamanho and fonte[self.position] != '"': self.position += 1
            if self.position >= tamanho:
                raise Exception("[Lexer] String sem aspas de fechamento")
            lexeme = fonte[start:self.position]
            self.position += 1
            self.next = Token('STR', lexeme)
            return
        ch = fonte[self.position]
        if ch == '+': self.position += 1; self.next = Token('PLUS', '+'); return
        if ch == '-': self.position += 1; self.next = Token('MINUS', '-'); return
        if ch == '\n': self.position += 1; self.next = Token('END', '\n'); return
        if ch == '*': self.position += 1; self.next = Token('MULT', '*'); return
        if ch == '/': self.position += 1; self.next = Token('DIV', '/'); return
        if ch == '(': self.position += 1; self.next = Token('OPEN_PAR', '('); return
        if ch == ')': self.position += 1; self.next = Token('CLOSE_PAR', ')'); return
        if ch == '=' and self.position + 1 < tamanho and fonte[self.position + 1] == '=': 
            self.position += 2; self.next = Token('EQ', '=='); return
        if ch == '.' and self.position + 1 < tamanho and fonte[self.position + 1] == '.':
            self.position += 2; self.next = Token('CONCAT', '..'); return
        if ch == ':': self.position += 1; self.next = Token('COLON', ':'); return
        if ch == ',': self.position += 1; self.next = Token('COMMA', ','); return
        if ch == '<': self.position += 1; self.next = Token('LT', '<'); return
        if ch == '>': self.position += 1; self.next = Token('GT', '>'); return
        if ch == '=': self.position += 1; self.next = Token('ASSIGN', '='); return
        if ch.isdigit():
            start = self.position
            while self.position < tamanho and fonte[self.position].isdigit(): self.position += 1
            self.next = Token('INT', int(fonte[start:self.position]))
            return
        if ch.isalpha():
            start = self.position
            self.position += 1
            while self.position < tamanho and (fonte[self.position].isalnum() or fonte[self.position] == '_'): self.position += 1
            ident = fonte[start:self.position]
            if ident in Lexer.RESERVED:
                kind = Lexer.RESERVED[ident]
                if kind == 'BOOL': self.next = Token('BOOL', ident == 'true')
                elif kind == 'TYPE': self.next = Token('TYPE', ident)
                else: self.next = Token(kind, ident)
            else: self.next = Token('IDEN', ident)
            return
        raise Exception(f"[Lexer] Caractere inválido: '{ch}'")

class Parser:
    lexer = None

    @staticmethod
    def parse_program():
        children = []
        while Parser.lexer.next.kind != 'EOF':
            if Parser.lexer.next.kind == 'FUNC':
                children.append(Parser.parse_func_declaration())
            else:
                children.append(Parser.parse_statement())
            while Parser.lexer.next.kind == 'END': Parser.lexer.select_next()
        return Block(None, children)

    @staticmethod
    def parse_var_declaration():
        Parser.lexer.select_next()
        ident = Identifier(Parser.lexer.next.value, [])
        Parser.lexer.select_next()
        if Parser.lexer.next.kind == 'COLON':
            Parser.lexer.select_next()
        if Parser.lexer.next.kind != 'TYPE':
            raise Exception("[Parser] Esperado tipo")
        var_type = Parser.lexer.next.value
        Parser.lexer.select_next()
        if Parser.lexer.next.kind == 'ASSIGN':
            Parser.lexer.select_next()
            return VarDec(var_type, [ident, Parser.parse_bool_expression()])
        return VarDec(var_type, [ident])

    @staticmethod
    def parse_func_declaration():
        if Parser.lexer.next.kind != 'FUNC':
            raise Exception("[Parser] Esperado 'function'")
        Parser.lexer.select_next()
        if Parser.lexer.next.kind != 'IDEN':
            raise Exception("[Parser] Esperado identificador de função")
        fname = Identifier(Parser.lexer.next.value, [])
        Parser.lexer.select_next()
        if Parser.lexer.next.kind != 'OPEN_PAR':
            raise Exception("[Parser] Esperado '('")
        Parser.lexer.select_next()
        params = []
        if Parser.lexer.next.kind != 'CLOSE_PAR':
            ident = Identifier(Parser.lexer.next.value, [])
            Parser.lexer.select_next()
            if Parser.lexer.next.kind == 'COLON':
                Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'TYPE':
                raise Exception("[Parser] Esperado tipo em parâmetro")
            ptype = Parser.lexer.next.value
            Parser.lexer.select_next()
            params.append(VarDec(ptype, [ident]))
            while Parser.lexer.next.kind == 'COMMA':
                Parser.lexer.select_next()
                ident = Identifier(Parser.lexer.next.value, [])
                Parser.lexer.select_next()
                if Parser.lexer.next.kind == 'COLON':
                    Parser.lexer.select_next()
                if Parser.lexer.next.kind != 'TYPE':
                    raise Exception("[Parser] Esperado tipo em parâmetro")
                ptype = Parser.lexer.next.value
                Parser.lexer.select_next()
                params.append(VarDec(ptype, [ident]))
            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Esperado ')' nos parâmetros")
        Parser.lexer.select_next()
        ret_type = "void"
        if Parser.lexer.next.kind == 'TYPE':
            ret_type = Parser.lexer.next.value
            Parser.lexer.select_next()
        body_children = []
        while Parser.lexer.next.kind != 'CLOSE_BRA':
            if Parser.lexer.next.kind == 'EOF':
                raise Exception("[Parser] EOF inesperado (esperado 'end')")
            body_children.append(Parser.parse_statement())
            while Parser.lexer.next.kind == 'END': Parser.lexer.select_next()
        Parser.lexer.select_next()
        return FuncDec(ret_type, [fname] + params + [Block(None, body_children)])

    @staticmethod
    def parse_block():
        if Parser.lexer.next.kind != 'OPEN_BRA': raise Exception("[Parser] Esperado 'do'")
        Parser.lexer.select_next()
        children = []
        while Parser.lexer.next.kind != 'CLOSE_BRA':
            if Parser.lexer.next.kind == 'EOF':
                raise Exception("[Parser] EOF inesperado (esperado 'end')")
            if Parser.lexer.next.kind == 'FUNC':
                raise Exception("[Parser] Função não pode ser declarada dentro de bloco")
            children.append(Parser.parse_statement())
            while Parser.lexer.next.kind == 'END': Parser.lexer.select_next()
        Parser.lexer.select_next()
        return Block(None, children)

    @staticmethod
    def parse_statement():
        tok = Parser.lexer.next
        if tok.kind == 'OPEN_BRA': return Parser.parse_block()
        if tok.kind == 'VAR':
            return Parser.parse_var_declaration()
        if tok.kind == 'IF':
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Esperado '('")
            Parser.lexer.select_next()
            condition = Parser.parse_bool_expression()
            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Esperado ')'")
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'OPEN_IF_BRA':
                raise Exception("[Parser] Esperado 'then'")
            Parser.lexer.select_next()
            then_children = []
            while Parser.lexer.next.kind not in ('ELSE', 'CLOSE_BRA', 'EOF'):
                then_children.append(Parser.parse_statement())
                while Parser.lexer.next.kind == 'END': Parser.lexer.select_next()
            if Parser.lexer.next.kind == 'ELSE':
                Parser.lexer.select_next()
                else_children = []
                while Parser.lexer.next.kind != 'CLOSE_BRA':
                    else_children.append(Parser.parse_statement())
                    while Parser.lexer.next.kind == 'END': Parser.lexer.select_next()
                Parser.lexer.select_next()
                return If(None, [condition, Block(None, then_children), Block(None, else_children)])
            Parser.lexer.select_next()
            return If(None, [condition, Block(None, then_children)])
        if tok.kind == 'WHILE':
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Esperado '('")
            Parser.lexer.select_next()
            condition = Parser.parse_bool_expression()
            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Esperado ')'")
            Parser.lexer.select_next()
            body = Parser.parse_block()
            return While(None, [condition, body])
        if tok.kind == 'RETURN':
            Parser.lexer.select_next()
            if Parser.lexer.next.kind in ('END', 'CLOSE_BRA', 'EOF'):
                return Return(None, [])
            return Return(None, [Parser.parse_bool_expression()])
        if tok.kind == 'IDEN':
            ident_name = tok.value
            Parser.lexer.select_next()
            if Parser.lexer.next.kind == 'OPEN_PAR':
                Parser.lexer.select_next()
                args = []
                if Parser.lexer.next.kind != 'CLOSE_PAR':
                    args.append(Parser.parse_bool_expression())
                    while Parser.lexer.next.kind == 'COMMA':
                        Parser.lexer.select_next()
                        args.append(Parser.parse_bool_expression())
                if Parser.lexer.next.kind != 'CLOSE_PAR':
                    raise Exception("[Parser] Esperado ')' na chamada de função")
                Parser.lexer.select_next()
                return FuncCall(ident_name, args)
            if Parser.lexer.next.kind != 'ASSIGN':
                raise Exception("[Parser] Esperado '=' após identificador")
            Parser.lexer.select_next()
            return Assignment(None, [Identifier(ident_name, []), Parser.parse_bool_expression()])
        if tok.kind == 'PRINT':
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Esperado '('")
            Parser.lexer.select_next()
            expr = Parser.parse_bool_expression()
            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Esperado ')'")
            Parser.lexer.select_next()
            return Print(None, [expr])
        if tok.kind in ('END', 'EOF'): return NoOp(None, [])
        raise Exception(f"[Parser] Inválido")

    @staticmethod
    def parse_bool_expression():
        node = Parser.parse_bool_term()
        while Parser.lexer.next.kind == 'OR': Parser.lexer.select_next(); node = BinOp('OR', [node, Parser.parse_bool_term()])
        return node

    @staticmethod
    def parse_bool_term():
        node = Parser.parse_rel_expression()
        while Parser.lexer.next.kind == 'AND': Parser.lexer.select_next(); node = BinOp('AND', [node, Parser.parse_rel_expression()])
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
        node = Parser.parse_term()
        while Parser.lexer.next.kind in ('PLUS', 'MINUS', 'CONCAT'):
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()
            node = BinOp(op, [node, Parser.parse_term()])
        return node

    @staticmethod
    def parse_term():
        node = Parser.parse_factor()
        while Parser.lexer.next.kind in ('MULT', 'DIV'):
            op = Parser.lexer.next.kind
            Parser.lexer.select_next()
            node = BinOp(op, [node, Parser.parse_factor()])
        return node

    @staticmethod
    def parse_factor():
        unary_ops = []
        while Parser.lexer.next.kind in ('PLUS', 'MINUS', 'NOT'):
            unary_ops.append(Parser.lexer.next.kind)
            Parser.lexer.select_next()
        if Parser.lexer.next.kind == 'INT': node = IntVal(Parser.lexer.next.value, []); Parser.lexer.select_next()
        elif Parser.lexer.next.kind == 'STR': node = StringVal(Parser.lexer.next.value, []); Parser.lexer.select_next()
        elif Parser.lexer.next.kind == 'BOOL': node = BoolVal(Parser.lexer.next.value, []); Parser.lexer.select_next()
        elif Parser.lexer.next.kind == 'IDEN':
            name = Parser.lexer.next.value
            Parser.lexer.select_next()
            if Parser.lexer.next.kind == 'OPEN_PAR':
                Parser.lexer.select_next()
                args = []
                if Parser.lexer.next.kind != 'CLOSE_PAR':
                    args.append(Parser.parse_bool_expression())
                    while Parser.lexer.next.kind == 'COMMA':
                        Parser.lexer.select_next()
                        args.append(Parser.parse_bool_expression())
                if Parser.lexer.next.kind != 'CLOSE_PAR':
                    raise Exception("[Parser] Esperado ')' na chamada de função")
                Parser.lexer.select_next()
                node = FuncCall(name, args)
            else:
                node = Identifier(name, [])
        elif Parser.lexer.next.kind == 'READ':
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'OPEN_PAR':
                raise Exception("[Parser] Esperado '('")
            Parser.lexer.select_next()
            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Esperado ')'")
            Parser.lexer.select_next()
            node = Read(None, [])
        elif Parser.lexer.next.kind == 'OPEN_PAR':
            Parser.lexer.select_next()
            node = Parser.parse_bool_expression()
            if Parser.lexer.next.kind != 'CLOSE_PAR':
                raise Exception("[Parser] Esperado ')'")
            Parser.lexer.select_next()
        else: raise Exception("[Parser] Inválido")
        for op in reversed(unary_ops): node = UnOp(op, [node])
        return node

    @staticmethod
    def run(code: str):
        Parser.lexer = Lexer(code)
        Parser.lexer.select_next()
        ast = Parser.parse_program()
        if Parser.lexer.next.kind != 'EOF': raise Exception("[Parser] Fim inválido")
        return ast

def _contains_function_nodes(node):
    if isinstance(node, (FuncDec, FuncCall, Return)):
        return True
    for child in getattr(node, "children", []):
        if _contains_function_nodes(child):
            return True
    return False

def main():
    if len(sys.argv) < 2:
        print("[Main] Uso: python3 main.py arquivo.lua")
        return
    filename = sys.argv[1]
    try:
        with open(filename, "r", encoding="utf-8") as f:
            raw_code = f.read()
        cleaned = PrePro.filter(raw_code + "\n")
        ast = Parser.run(cleaned)
        has_functions = re.search(r"\bfunction\b", cleaned) is not None
        has_function_nodes = _contains_function_nodes(ast)
        st = SymbolTable()
        ast.evaluate(st)
    except Exception as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
