# Grammar

A grammar is a set of rules that says which sequences of words and symbols form a program. Each rule gives a name to one kind of phrase (a statement, an expression, a type) and says what it is made of, in terms of other rules and of the tokens of the language. A grammar answers one question: is this text shaped like a program? It does not say what the program means or whether its types agree; the checker of the compiler does that.

The grammar of NZ is the file [`spec/grammar.ebnf`](../../spec/grammar.ebnf). It describes the programs the parser of `nzc` accepts today, and a tool of `nzc` checks the two against each other over many thousands of programs. Where they still differ, the difference is listed at the end of this page.

## 1. The notation

The file is written in EBNF (Extended Backus-Naur Form, ISO 14977, without its commas). A rule has a name, `=`, what the name stands for, and `;`:

```text
if_statement = "if" "(" expression ")" embedded_statement [ "else" embedded_statement ] ;
```

| Form | Meaning |
|---|---|
| `a b` | `a`, then `b` |
| `a \| b` | `a` or `b` |
| `[ a ]` | `a` or nothing |
| `{ a }` | `a` zero or more times |
| `( a )` | grouping |
| `"x"` or `'x'` | the token spelled `x`: a keyword, a word with a meaning in one place (`get`, `when`, `on`) or a symbol |
| `A - B` | what `A` matches, except what `B` matches |
| `"a" .. "z"` | one character in the range (lexical rules only) |
| `? text ?` | a set of characters described in words (lexical rules only) |
| `(* text *)` | a comment |

A name in `lower_case` is a **syntactic rule**: it reads tokens. A name in `UPPER_CASE` is a **lexical rule**: it describes one kind of token (a name, a number, a string), as the lexer reads it from characters. The syntactic rules use the lexical rules as classes of tokens and never look inside them.

The file has eight sections: files, declarations, members, types, statements, expressions (from the loosest operator to the tightest), patterns, and the lexical rules. The start rule is `compilation_unit`, a whole file.

### Two tokens that the parser splits

The lexer reads `>>` and `>>>` as one token each, the shift operators. In `List<List<int>>` the parser splits that token to close two type argument lists. The grammar does the same: where a rule needs `>`, it may take the first `>` of a `>>`. In the same way `?[` (the conditional index `a?[i]`) is split into `?` and `[` after a type (`int?[]`, an array of optional integers).

## 2. What the grammar leaves to the parser

Some rules are easier to state in words than in EBNF, and the parser applies them after the grammar has matched:

- Which modifiers fit which declaration (`override` on a method, not on a class), and that a constructor has the name of its type.
- A method without a body (`;`) appears only in an interface or as an `abstract` method; the accessors of one property have all bodies or all `;`.
- The statements of a script (code outside any function) come before the type declarations of its file, and imports come only at the top.
- An expression statement does not start with `[`; a statement that starts with a modifier is a declaration.
- A `mut` or `ref` pattern binds a name; a cast to a generic type is a cast to a function type.
- `checked` and `unchecked` are keywords before `(` and `{`, and names elsewhere.
- Limits of depth: 256 levels of nested types, 1000 levels of parentheses, 64 nested lambdas, 16 `*` in one pointer type.
- An interpolation hole holds an expression and, after `:`, a format (`F2`, `D4`, `X`); a hole with a format has no conditional `?` outside brackets.
- **`?` after an expression.** The grammar has three uses of `?` after an expression: the propagation operator (`f()?`), the conditional (`a ? b : c`), and, after the type of an `is` test, the mark of an optional type (`x is int?`). The parser chooses by the next token: when it can start an expression, `?` starts a conditional. So `Get()? - 1` and `x is int? y` read as unfinished conditionals and are refused, where the grammar alone would also allow the other reading. Parentheses settle it: `(Get()?) - 1`.
- **Type arguments in an expression.** After a name, `<` starts type arguments when the tokens after it read as a closed list of types and the token after its `>` is one of `(` `)` `]` `}` `:` `;` `,` `.` `?` `==` `!=` `|` `^` `&&` `||`; otherwise it is the operator "less than", so `a < b > c` is two comparisons. Type arguments not followed by `(` name a function value (`Func<int, int> g = Id<int>;`), and are accepted only before `;`, `,`, `)`, `]`, `}`, `:`, `==`, `!=`, `|`, `^`, `&&` and `||`: `Box<int>.Empty` is an error.
- **Casts.** `(T)x` is a cast when `T` is a built-in type name (`int`, `long`, `string` and the others), when it ends in `*`, `?` or `[]`, or when the token after `)` starts an operand (a name, a literal, `this`, `new`, `!`, `~`). Otherwise the parentheses group an expression: `(a) - b` is a subtraction, and `(long)` with nothing after it is refused. `(Name)(byte)x`, a cast to a name before another cast, is refused too (NZ0582), since `(Name)(` starts a call.
- A reserved word (`int`, `out`, `object` and the others in [0.3](../00-introduction.md#03-characteristics-rules-and-naming)) is a name token for the lexer; the parser refuses it as the name of a declaration. `namespace` is refused with a message that says what to write.
- A `foreach` variable whose type holds a tuple type is not supported yet.

## 3. How the grammar is checked

The grammar is checked against the parser by the tool `grammar_check` of `nzc` (`zig build grammar-check`). It reads the grammar and a set of programs. For each program it asks the parser whether it accepts it, and asks a recognizer built from the grammar the same question, over the same tokens. The recognizer is general: it follows every rule that may match, so it needs no hints about which alternative to try, and it reports a rule that calls itself before reading a token. Every program falls in one of four groups:

- **both accept**: the grammar describes the program;
- **both refuse**: a program with a syntax error, refused by both;
- **only the parser accepts**: the grammar is too narrow. The tool lists each such program with the token where the grammar stopped; the check fails while there is one;
- **only the grammar accepts**: the parser refuses the program for a rule the grammar leaves to it (section 2). The tool groups these by the parser's message.

From the programs both accept, the tool also counts which rules and which alternatives were used, so a rule with no example in any program is found.

Measured on 2026-12-22 (Linux x86_64, 6 cores, 5 GB, Zig 0.17.1, a Debug build of `nzc` 0.0.90-dev) over 47 471 programs: the 46 385 files of the contract corpus, `examples/`, `src/testdata` and every `nz` block of this guide (a `fragment` block wrapped in `Main`, as the block checker runs it). 2 063 s.

| Group | Programs |
|---|---|
| both accept | 32 362 |
| both refuse | 13 790 |
| only the parser accepts | 1 |
| only the grammar accepts | 232 |
| not lexed | 1 079 |
| nested deeper than the recognizer goes (100 000 rule levels) | 7 |

The 7 programs nested too deep are stress files of the corpus; the parser refuses all 7 for its own depth limits. The 232 programs only the grammar accepts are refused by the parser for the rules of section 2 (most often a `?` followed by an expression, 47, and modifiers that do not fit their declaration). Every one of the 117 syntactic rules has an example; 197 of the 206 alternatives of the syntactic rules do. The alternatives with no example are seven operators that can be declared with `operator` (`~`, `/`, `<`, `>`, `<=`, `>=`, `&`), the view name `Span`, and `typeof(T)`.

## 4. Where the grammar and the parser differ

- **Operators after an `is` or `as` test.** Right after `x is T` or `x as T`, the parser refuses a postfix operator, an arithmetic, shift or comparison operator, `..`, `switch` or another `as` (NZ0570), with a message that asks for parentheses: `x is int?[0]` would read as `(x is int)?[0]`. The grammar reads the tokens after the type as it reads them after any operand, so such a program falls in "only the grammar accepts".
- **`goto`.** `goto` is a reserved word that the lexer reads as a name. The parser refuses `goto` followed by a name, `case` or `default` (NZ4548); the grammar has no `goto` statement and reads `goto done;` as the declaration of a variable `done` of a type `goto`, which the parser does not accept.
- **Labels.** Both agree: a label stands only before `while`, `do`, `for` or `foreach`, directly in a block (rule `labeled_loop`); the parser names the refusals (NZ0028 for a label before another statement, NZ0029 for a labeled loop as the body of `if`, a loop, `using` or `defer`).
- The grammar is wider than the parser where section 2 says so; each such program falls in "only the grammar accepts".

Checked on 2026-12-24 (Linux x86_64, 6 cores, Zig 0.17.1, a Debug build of `nzc` 0.0.114-dev) over `src/testdata`, `examples`, every page of this guide and SPEC.md of the design notes (1 145 programs): both accept 1 054, both refuse 41, only the parser accepts 0, only the grammar accepts 12 (each for a rule of section 2), not lexed 38.

[Guides](../README.md#guides)
