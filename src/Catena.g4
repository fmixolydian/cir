grammar Catena;

// lexer
LBRAC: '[';
RBRAC: ']';
LREM: '(';
RREM: ')';
DO:  'do';
END: 'end';
WHILE: 'while';
IF: 'if';
THEN: 'then';
ELSE: 'else';
ELIF: 'elif';
FUNC: 'func';
SET:  'set';
CLASS: 'class';
SYM: ':';

OBJECT_DEREF:  '.';

WS: [ \t\r\f]+ -> skip ;

I_DEC: '-'? [0-9]+;
I_HEX: '0x' [0-9A-Fa-f]+;
I_OCT: '0o' [0-7]+;
I_BOOL: ('false' | 'true' |
         'no'    | 'yes'  |
         'off'   | 'on'   |
         'nope'  | 'yay');
FLOAT: I_DEC? '.' I_DEC;

S_SINGLE: '\'' .*? ~[\\]'\'';
S_DOUBLE: '"'  .*? ~[\\]'"';
ID: [a-zA-Z_+\-*/%&'0-9?!]+;


COMMAND_SEP: ('\n'|EOF|'|');
ARGUMENT_SEP: ',' ('\n'?);

COMMENT_BLOCK: LREM .*? RREM -> skip;
COMMENT_LINE: '#' .*? '\n' -> skip;

// parser

expr: LBRAC stmt RBRAC;
block: DO stmt END;
condition: stmt;

name: ID;
sym: SYM ID;
ident: ID (OBJECT_DEREF ID)*;
number: (I_DEC | I_HEX | I_OCT | FLOAT | I_BOOL);
string: (S_SINGLE | S_DOUBLE);

word: (
    number |
    string |
    block |
    ident |
    sym |
    expr
);

s_while: WHILE condition block;
s_elif: ELIF condition THEN stmt;
s_else: ELSE stmt;
s_if: IF condition THEN stmt s_elif* s_else? END;
s_func: FUNC name (name ARGUMENT_SEP)* name? block;
s_set: SET ident;
s_class: CLASS name block;

command: (s_while | s_if | s_func | s_set | s_class | (word ARGUMENT_SEP?)+ | COMMAND_SEP);

stmt: (command COMMAND_SEP?)*;

program: stmt EOF;

