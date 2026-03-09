# LogCompDP

[![Compilation Status](https://compiler-tester.insper-comp.com.br/svg/LuizDurand/LogCompDP)](https://compiler-tester.insper-comp.com.br/svg/LuizDurand/LogCompDP)

rep para a materia de logcomp

```ebnf

EXPRESSION = TERM, { ("+" | "-"), TERM } ;
TERM = FACTOR, { ("*" | "/"), FACTOR } ;
FACTOR = ("+" | "-"), FACTOR | "(", EXPRESSION, ")" | NUMBER ;
NUMBER = DIGIT, {DIGIT} ;
DIGIT = 0 | 1 | ... | 9 ;

```
