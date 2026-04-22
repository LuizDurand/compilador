# LogCompDP

[![Compilation Status](https://compiler-tester.insper-comp.com.br/svg/LuizDurand/LogCompDP)](https://compiler-tester.insper-comp.com.br/svg/LuizDurand/LogCompDP)

rep para a materia de logcomp

```ebnf

PROGRAM = { STATEMENT } ;
STATEMENT = ((BLOCK)
		  | (VAR, IDENTIFIER, ":", TYPE, ["=", BOOLEXPRESSION])
		  | (IF, "(", BOOLEXPRESSION, ")", "then", { STATEMENT }, ["else", { STATEMENT }], "end")
		  | (WHILE, "(", BOOLEXPRESSION, ")", BLOCK)
		  | (IDENTIFIER, "=", BOOLEXPRESSION)
		  | (PRINT, "(", BOOLEXPRESSION, ")")
		  | ε), EOL ;
BLOCK = "do", { STATEMENT }, "end" ;
BOOLEXPRESSION = BOOLTERM, { "or", BOOLTERM } ;
BOOLTERM = RELEXPRESSION, { "and", RELEXPRESSION } ;
RELEXPRESSION = EXPRESSION, [ ("==" | "<" | ">"), EXPRESSION ] ;
EXPRESSION = TERM, { ("+" | "-"), TERM } ;
TERM = FACTOR, { ("*" | "/"), FACTOR } ;
FACTOR = { ("+" | "-" | "not") }, ("(", BOOLEXPRESSION, ")" | NUMBER | STRING | BOOLEAN | IDENTIFIER | READ, "(", ")") ;
NUMBER = DIGIT, {DIGIT} ;
DIGIT = 0 | 1 | ... | 9 ;
IDENTIFIER = LETTER, {LETTER | DIGIT | "_"} ;
LETTER = a | b | ... | z | A | B | ... | Z ;
STRING = '"', {CHAR}, '"' ;
BOOLEAN = "true" | "false" ;
TYPE = "number" | "string" | "boolean" ;

```
