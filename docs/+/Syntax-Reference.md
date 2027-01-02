# Syntax Reference

This page is the reference for the syntax of NZ code: the lexical structure, the built-in types, variables, expressions, statements and patterns. Declarations (types and their members, generics, interfaces, delegates, attributes, packages and the rest) are in [Syntax Reference: Declarations](Syntax-Declarations.md). The [language guide](../README.md) explains the same features as a tour, with more examples.

Every construct has a short entry with its syntax, a short explanation and a small example. Every example in an `nz` block is compiled by the real compiler when the tests run, and the examples with an output are also run.

# 1. Lexical structure

## 1.1 Source files

A source file is UTF-8 text with the extension `.nz`. It starts with a `package` line, then `import` lines, then declarations. Statements end with `;`, and blocks use `{ }`. Whitespace and comments only separate tokens.

```nz output="Hello, NZ\n"
package main;

import std.io.Console;

void Main(string[] args) {
    Console.WriteLine("Hello, NZ");
}
```

- `package` and `import` declare and use packages (see [Declarations](Syntax-Declarations.md)). A file without a `package` line is a script, and statements at the top of a file are the body of `Main` (see [20.1](../20-module-system-and-visibility.md#top-level-statements)).

## 1.2 Comments

`// text` runs to the end of the line. `/* text */` can span lines and does not nest: the first `*/` ends it. A run of `///` lines before a declaration is a documentation comment, written in markdown.

```nz fragment output="3\n"
// a line comment
int x = 3; /* a block comment */
/* a block comment
   over several lines */
Console.WriteLine($"{x}");
```

- Documentation comments are markdown, not XML. A `///` run that belongs to no declaration gives a warning.

## 1.3 Identifiers

An identifier is letters, digits and `_`, and does not start with a digit. Names are case-sensitive.

```nz fragment output="6\n"
int count = 1;
int _hidden2 = 5;
Console.WriteLine($"{count + _hidden2}");
```

A name with a letter outside ASCII is refused:

```text
int café = 1;    // Error: non-ASCII identifier
```

- Access is set with `public` and `private`, and the case of a name follows its kind (see [Declarations](Syntax-Declarations.md#2-visibility-and-naming)).

## 1.4 Keywords

The compiler's keyword table, generated from the compiler:

<!-- GEN:keywords -->
NZ has 64 keywords: `import` `package` `void` `public` `private` `class` `struct` `enum` `interface` `var` `new` `this` `if` `else` `while` `for` `foreach` `in` `break` `continue` `return` `switch` `case` `default` `is` `ref` `using` `defer` `unsafe` `true` `false` `null` `abstract` `base` `const` `do` `nameof` `operator` `override` `params` `protected` `readonly` `mut` `sealed` `sizeof` `static` `type` `union` `virtual` `where` `async` `await` `move` `lock` `yield` `extern` `volatile` `fixed` `stackalloc` `try` `catch` `finally` `throw` `derive`.
<!-- /GEN -->

`async` and `await` mark asynchronous functions and the places where they wait ([7.1](../07-concurrency-and-parallel-programming.md#71-concurrency)); as a name each gives "`async` is a keyword and cannot be used as a name". `yield` is reserved and is not part of NZ: written anywhere, it gives "`yield` is reserved and is not part of NZ", and `nzc explain NZ0008` shows an iterator written as a class with `MoveNext()` and `Current()`. `move` has its one meaning before a lambda (`move x => e`), and `derive` has none: as a name each of these two gives "`move` is reserved for a future feature". `lock` is reserved and is not a statement: as a name or as a statement it gives a message that names the guard of a `Mutex<T>`, `using var g = m.Lock();`. `volatile` is reserved and is not a modifier: written anywhere, it gives a message that names `Volatile.Read` and `Volatile.Write`, which make volatile accesses through a pointer ([Syntax Declarations 16.9](Syntax-Declarations.md#169-volatile)). `derive(...)` is refused with a message that names the macro to write instead. A macro is written `[#Name]` on a line of its own before a class, struct, union or record, one per line: `[#Copy]`, `[#Clone]`, `[#Equals]`, `[#Hash]`, `[#Format]`, `[#Record]` and `[#Json]` ([Copying and moving](Ownership.md#copying-and-moving-copy), [Copies and `Clone()`](Ownership.md#copies-and-clone), [Equality, hashes and text](Ownership.md#equality-hashes-and-text-equals-hash-format), [JSON](Ownership.md#json-json), [Macros](Syntax-Declarations.md#114-macros)).

`checked` and `unchecked` are keywords: nothing can be named with them.

~~~nz fragment error="`checked` is a keyword"
int checked = 1;
~~~

A keyword is never a name. The reserved words that are not in the table above (`as`, `delegate`, `event`, `explicit`, `goto`, `implicit`, `internal`, `namespace`, `object`, `out`, `typeof`) and the built-in type names (`bool`, `byte`, `char`, `decimal`, `double`, `float`, `int`, `long`, `sbyte`, `short`, `string`, `uint`, `ulong`, `ushort`) cannot name a variable, parameter, field, method, type, package or label, and cannot be used where a name is read. `as` is still the word of an import alias and of `o as C`, `out` a parameter mode and an argument marker, `object` the top type of class objects, `typeof` the word of `typeof(T)`, `delegate` the word of a delegate declaration, `event` the word of an event member, and a built-in type name still names its type (`int.Parse`). NZ has no `@` identifiers, so `@class` is refused too.

~~~nz fragment error="`out` is a reserved word and cannot be used as a name"
int out = 1;
~~~

Contextual words are keywords only in one position and ordinary names elsewhere: `and`, `or`, `not`, `when` (in patterns), `get`, `set`, `init`, `value` (in properties), `required`. `record` is not a keyword in any position (a record is written `[#Record] struct P(...)`), so it is an ordinary name.

```nz fragment output="12\n"
int when = 3;
int record = 4;
int value = 5;
Console.WriteLine($"{when + record + value}");
```

- `package`, `import`, `defer`, `type`, `union` and `move` are NZ keywords. `namespace` is a reserved word that NZ does not use yet, `object` names the top type of class objects and `typeof(T)` gives a `Type` (24.2), and `goto` is reserved and refused (5.10); `dynamic` is not reserved and stays a name.

## 1.5 Integer literals

Decimal `42`, hexadecimal `0xFF`, binary `0b1010`, with `_` between digits (`1_000_000`). The suffixes `U`, `L` and `UL` (any case, also `LU`) choose an unsigned or long type.

Without a suffix, a literal has the first type that holds its value among `int`, `uint`, `long`, `ulong`. So `3000000000` is a `uint`. A literal that does not fit `ulong` is an error.

```nz fragment output="255 10 1000000 4 5 6 3000000000 -2147483648\n"
int a = 0xFF;
int b = 0b1010;
int c = 1_000_000;
uint d = 4u;
long e = 5L;
ulong f = 6UL;
var g = 3000000000;
Console.WriteLine($"{a} {b} {c} {d} {e} {f} {g} {-2147483648}");
```

```nz fragment error="must stand between two digits"
int x = 1__;
```

- The suffix `M` makes a `decimal` (section 1.6).

## 1.6 Real literals

A real literal has a fraction (`1.5`), an exponent (`1e5`, `2.5e-3`) or the suffix `F`. With `F` it is a `float`, otherwise a `double`.

```nz fragment output="1.5 0.0025 100000 2.5\n"
double a = 1.5;
double b = 2.5e-3;
double c = 1e5;
float f = 2.5F;
Console.WriteLine($"{a} {b} {c} {f}");
```

```nz fragment error="invalid suffix"
double d = 1.5d;
```

- With the suffix `M` (or `m`) a real or whole literal is a `decimal`: `1.50m`, `100m`, `1.5e2m`. It keeps its trailing zeros (its scale); one with too many digits is rounded half to even, and one outside the range of `decimal` is an error.

```nz fragment output="1.50 100 150\n"
Console.WriteLine($"{1.50m} {100m} {1.5e2m}");
```

## 1.7 Character literals

`'a'` is a `char`. The escapes are `\n \t \r \0 \\ \" \'` and `\u{...}` with 1 to 6 hexadecimal digits that name a Unicode scalar value.

```nz fragment output="A 10 128512 '\n"
char c = 'A';
char n = '\n';
char smile = '\u{1F600}';
char q = '\'';
Console.WriteLine($"{c} {(int)n} {(int)smile} {q}");
```

```nz fragment error="unknown escape sequence"
char c = '\x41';
```

- A code point is always written with braces, `\u{41}`; the forms with exactly four or eight digits and no braces, `\x`, `\a`, `\b`, `\f` and `\v` are not supported. A `char` holds any Unicode scalar value, so `'\u{1F600}'` is one `char` (see 2.5).

## 1.8 String literals

`"text"` is a `string`, with the same escapes as characters.

```nz fragment output="tab\there \"q\" \\\n"
string s = "tab\there \"q\" \\";
Console.WriteLine(s);
```

- A string is UTF-8 (see 2.6).

## 1.9 Verbatim string literals

`@"text"` is a `string` with no escapes: a backslash is a plain character, `""` stands for one `"`, and `{` and `}` are plain characters. It may span lines, and its line breaks and spaces are kept as written.

```nz fragment output="C:\\temp\\new \"q\"\na\n  b\n"
string path = @"C:\temp\new ""q""";
Console.WriteLine(path);
Console.WriteLine(@"a
  b");
```

- A verbatim string cannot be interpolated: `$@"..."` and `@$"..."` are errors. A verbatim string may stand inside a hole of `$"..."`.

```nz fragment error="verbatim strings cannot be interpolated"
string s = $@"C:\{args.Length}";
```

## 1.10 Raw string literals

A raw string starts with `"""` and ends at the next `"""`. It has no escapes. Over several lines, the line of the closing `"""` gives the indentation that is removed from every line.

```nz fragment output="raw \"quoted\" \\n\none\n  two\n"
string r = """raw "quoted" \n""";
Console.WriteLine(r);
string m = """
    one
      two
    """;
Console.WriteLine(m);
```


## 1.11 Interpolated strings

`$"text {expr} text"` inserts values. `{{` and `}}` are literal braces. A hole may end with a format: `F` (fixed point), `D` (digits, zero padded) or `X` (hexadecimal), each with an optional precision of 0 to 99.

```nz fragment output="x = 5, {braces}, 005 FF 1.500\n"
int x = 5;
Console.WriteLine($"x = {x}, {{braces}}, {x:D3} {255:X} {1.5:F3}");
```

A conditional directly in a hole needs parentheses, because its `:` would start a format:

```nz fragment output="b\n"
Console.WriteLine($"{(args.Length > 0 ? "a" : "b")}");
```

- Formatting never depends on the culture (it is always the invariant culture).

## 1.12 UTF-8 literals

`"text"u8` gives a pointer to static, read-only, NUL-terminated UTF-8 bytes. It is only valid inside `unsafe`.

```nz output="104 105 0\n"
package main;

import std.io.Console;

void Main(string[] args) {
    unsafe {
        byte* p = "hi"u8;
        Console.WriteLine($"{p[0]} {p[1]} {p[2]}");
    }
}
```

- The type is `byte*`, and it needs `unsafe`.
- A raw string (`"""..."""u8`) and a verbatim string (`@"..."u8`) take the suffix too.

## 1.13 Boolean and null literals

`true` and `false` are `bool`. `null` is the empty value of an optional type `T?` (and of a pointer); a non-optional type never holds `null`.

```nz fragment output="True False True\n"
bool t = true;
string? s = null;
Console.WriteLine($"{t} {false} {s == null}");
```

```nz fragment error="null"
string s = null;
```

- `null` is valid only for `T?`; a plain `string` or class type cannot be `null`.

## 1.14 Operators and punctuators

```text
+  -  *  /  %  ++  --
==  !=  <  >  <=  >=
&&  ||  !
&  |  ^  ~  <<  >>  >>>
=  +=  -=  *=  /=  %=  &=  |=  ^=  <<=  >>=  >>>=  ??=
?.  ?[  ??  ?  :  =>  ..  ^
.  ,  ;  ( )  [ ]  { }
```

`?` is also the postfix error-propagation operator (4.37), and `!` after an expression is the checked unwrap (4.14). `=>` is used by `switch` expression arms and expression bodies.

- `->` is member access through a pointer, inside `unsafe` code: `p->F` reads the field `F` of the struct `p` points to, as `(*p).F` does (see [1.1.4](../01-basic.md#114-pointer)). `?` after an expression can be NZ's propagation operator.

## 1.15 Precedence and associativity

From lowest to highest, generated from the compiler's parser:

<!-- GEN:precedence -->
| Precedence | Operators | Associativity |
|---|---|---|
| lowest | `=` `+=` `-=` `*=` `/=` `%=` `&=` `\|=` `^=` `<<=` `>>=` `>>>=` `??=` | right |
| | `? :` | right |
| | `??` | right |
| | `\|\|` | left |
| | `&&` | left |
| | `\|` | left |
| | `^` | left |
| | `&` | left |
| | `==` `!=` | left |
| | `<` `>` `<=` `>=` | left |
| | `<<` `>>` `>>>` | left |
| | `+` `-` | left |
| | `*` `/` `%` | left |
| | `switch` (expression) | left |
| | `..` (range) | none |
| | `!` `+` `-` `~` `^` `++` `--` `(T)x` (prefix) | right |
| highest | `.` `?.` `()` `[]` `++` `--` `!` `?` (postfix) | left |
<!-- /GEN -->

`is` binds at the level of the relational operators. The operand of a `switch` expression is a range expression, so a prefix operator or a cast binds tighter than `switch`, and a binary operator binds looser. Operands are evaluated from left to right.

```nz fragment output="14 20 2 True\n"
int a = 2 + 3 * 4;
int b = (2 + 3) * 4;
int c = 10 - 4 - 4;
bool d = 1 < 2 == true;
Console.WriteLine($"{a} {b} {c} {d}");
```


# 2. Built-in types

## 2.1 Integer types

| Type | Size | Range | Default |
|---|---|---|---|
| `sbyte` | 1 byte | -128 to 127 | `0` |
| `byte` | 1 byte | 0 to 255 | `0` |
| `short` | 2 bytes | -32,768 to 32,767 | `0` |
| `ushort` | 2 bytes | 0 to 65,535 | `0` |
| `int` | 4 bytes | -2,147,483,648 to 2,147,483,647 | `0` |
| `uint` | 4 bytes | 0 to 4,294,967,295 | `0` |
| `long` | 8 bytes | -9,223,372,036,854,775,808 to 9,223,372,036,854,775,807 | `0` |
| `ulong` | 8 bytes | 0 to 18,446,744,073,709,551,615 | `0` |

```nz fragment output="-128 255 -32768 65535 2147483647 4294967295 -9223372036854775808 18446744073709551615\n4 8\n"
sbyte a = -128;
byte b = 255;
short c = -32768;
ushort d = 65535;
int e = int.MaxValue;
uint f = uint.MaxValue;
long g = long.MinValue;
ulong h = ulong.MaxValue;
Console.WriteLine($"{a} {b} {c} {d} {e} {f} {g} {h}");
Console.WriteLine($"{sizeof(int)} {sizeof(long)}");
```

- Arithmetic is checked by default (2.16).

## 2.2 Native-size integers

`nint` and `nuint` have the width of a pointer on the target. A constant given to them must fit `int` or `uint`, so a program means the same on every target.

```nz fragment output="5 7\n"
nint i = 5;
nuint j = 7;
Console.WriteLine($"{i} {j}");
```

~~~nz fragment error="`sizeof(nint)` is not supported yet"
int s = sizeof(nint);
~~~

- A constant above the `int`/`uint` range is refused even on a 64-bit target.

## 2.3 Floating-point types

`float` is 4 bytes (IEEE 754 single precision), `double` is 8 bytes (double precision). Their default is `0`.

```nz fragment output="2.5 Infinity 0.33333334 True\n"
double d = 10.0 / 4;
double inf = 1.0 / 0.0;
float f = 1.0F / 3;
Console.WriteLine($"{d} {inf} {f} {double.IsNaN(0.0 / 0.0)}");
```

`decimal` is a 128-bit decimal number with 28 to 29 significant digits (a 96-bit integer, a sign and a scale of 0 to 28). Its default is `0`. An integer converts to it implicitly; `float` and `double` convert to and from it only by a cast. Its arithmetic rounds half to even when a result has too many digits, and overflow or a zero divisor always throws. See [Decimal](../01-basic.md#decimal).

```nz fragment output="0.3 2.50 0.3333333333333333333333333333\n"
decimal m = 1;
Console.WriteLine($"{0.1m + 0.2m} {m * 2.50m} {m / 3}");
```

- A `double` cast to `float` that is too large stops the program instead of giving an infinity (2.15).

## 2.4 `bool`

`bool` holds `true` or `false`. Its default is `false`. It does not convert to or from a number.

~~~nz fragment error="cannot cast `bool` to `int`"
bool t = true;
int n = (int)t;
~~~


## 2.5 `char`

A `char` is one Unicode scalar value (U+0000 to U+10FFFF without the surrogates), stored in 4 bytes. Its default is `'\0'`. A `char` converts implicitly to `int`, `uint`, `long`, `ulong`, `nint`, `nuint`, `float` and `double`; an integer never converts to `char` without a cast.

```nz fragment output="65 65 66 4\n"
char c = 'A';
int n = c;
double d = c;
Console.WriteLine($"{n} {d} {'A' + 1} {sizeof(char)}");
```

~~~nz fragment error="cannot assign `char` to `ushort`"
char c = 'A';
ushort u = c;
~~~

- An NZ `char` is a whole code point, so `sizeof(char)` is 4 and `char` does not convert to `ushort`. `c += 1` is an error; `c++` works.

## 2.6 `string`

A `string` is an immutable sequence of UTF-8 bytes. A character (`char`) takes one to four of them, so a text has two units, and the byte is the one a string counts in: `Length` counts bytes, and `s[i]` is the `byte` at offset `i`. Characters are read where the code names them: `foreach (char c in s.Chars())` gives the characters, and `s.CharAt(i)` the one that starts at byte `i`. `==` compares bytes, and comparisons and case changes are ordinal (they never depend on a culture). A string is copied freely, never moved.

```nz fragment output="6 195 é True -31\n97\n233\n"
string s = "héllo";
Console.WriteLine($"{s.Length} {s[1]} {s.CharAt(1)} {s == "héllo"} {"B".CompareTo("a")}");
foreach (char c in "aé".Chars()) {
    Console.WriteLine($"{(int)c}");
}
```

- Strings are UTF-8, so `Length` and positions count bytes; comparisons are ordinal, so `"B".CompareTo("a")` is negative; a `string` is never `null` (use `string?`).

## 2.7 Optional types `T?`

`T?` holds a `T` or `null`, for every type `T`. A `T?` must be checked before its value is used: `is`, `== null`, `!= null` and an early `return` narrow it. `??` gives a fallback. For value types, `.HasValue` and `.Value` work.

```nz fragment output="4\n7 True 4\n"
int? a = null;
int? b = 4;
if (b is int v) {
    Console.WriteLine($"{v}");
}
Console.WriteLine($"{a ?? 7} {b.HasValue} {b.Value}");
```

```nz fragment error="possibly null"
string? s = null;
int n = s.Length;
```

- `T?` is the only way to hold `null`, for classes and strings too, and the compiler refuses a use that is not checked. The details are in [Null Safety](Null-Safety.md).

## 2.8 Arrays

`T[]` is a one-dimensional array on the heap, created with `new T[n]`, an initializer or a collection expression. `Length` gives its size; an index out of range throws `IndexOutOfRangeException`.

```nz fragment output="3 3 5 6 8 0\n"
int[] a = new int[3];
int[] b = { 1, 2, 3 };
int[] c = [4, 5];
var d = new[] { 6, 7 };
var e = new int[] { 8 };
Console.WriteLine($"{a.Length} {b[2]} {c[1]} {d[0]} {e[0]} {a[0]}");
```

```nz fragment error="expected an expression"
int[,] grid = new int[2, 3];
```

- An array of a class type owns its elements; see [Ownership](Ownership.md).

## 2.9 Spans

`Span<T>` is a borrowed view over contiguous elements (an array, a list or a stack buffer) that may write them; `ReadOnlySpan<T>` only reads them. An array handed to a span parameter is borrowed for that call: `Fill(ref a)` for a `Span<T>`, `Sum(in a)` for a `ReadOnlySpan<T>`. A list is lent with a range, `Fill(ref l[..])` or `Sum(in l[..])`. A view may also be a local, a result or a field of a `ref struct` ([Ownership](Ownership.md)); it is made with a borrow word on a range, `ref a[..]` or `in a[1..3]`.

```nz output="12\n"
package main;

import std.io.Console;

int Sum(ReadOnlySpan<int> xs) {
    mut int s = 0;
    foreach (int x in xs) {
        s += x;
    }
    return s;
}

void Double(Span<int> xs) {
    foreach (ref var x in xs) {
        x *= 2;
    }
}

void Main(string[] args) {
    mut int[] a = [1, 2, 3];
    Double(ref a);
    Console.WriteLine($"{Sum(in a)}");
}
```

```nz fragment error="a view borrows its storage"
int[] a = [1, 2, 3];
Span<int> s = a;
```

- An owner never turns into a view by itself: `Span<int> s = ref a[..];` makes one, and the borrow checker keeps it from outliving `a`. An `in Span<T>` is read-only.

## 2.10 `Index` and `Range`

`^n` is an index counted from the end, and `a..b` is a range (both ends optional, the end excluded). They have the types `Index` and `Range`. These names, and `Span`, `ReadOnlySpan` and `str`, are no keywords: a program that declares or imports a type of one of these names gets its own type where it writes the name, as for the library's `Box`, and `^n` and `a..b` keep their built-in types.

```nz fragment output="4 1..^1\n"
int[] a = [1, 2, 3, 4, 5];
Index i = ^2;
Range r = 1..^1;
Console.WriteLine($"{a[i]} {r}");
```


## 2.11 Tuples

`(T1, T2, ...)` is a value tuple of two or more elements. Elements may have names; every element is also `Item1`, `Item2`, and so on. `var (a, b) = t;` deconstructs it, and `_` discards an element.

```nz fragment output="1 a 3 4 1 a 4\n"
(int, string) t = (1, "a");
(int x, int y) p = (3, 4);
var (q, r) = t;
var (_, w) = p;
Console.WriteLine($"{t.Item1} {t.Item2} {p.x} {p.y} {q} {r} {w}");
```

```nz fragment error="cannot assign to this expression"
int x = 0;
int y = 1;
(x, y) = (y, x);
```

- A tuple that holds an owned value is moved as a whole.

## 2.12 Pointers

Inside `unsafe`, `T*` is a pointer, `&x` takes an address, `*p` reads or writes through it, and `p[i]` indexes it. `null` is a valid pointer.

```nz output="7 7 8\n"
package main;

import std.io.Console;

void Main(string[] args) {
    unsafe {
        int x = 5;
        int* p = &x;
        *p = 7;
        Console.WriteLine($"{x} {*p} {sizeof(int*)}");
    }
}
```

~~~nz fragment error="can only be used inside `unsafe`"
int x = 5;
int* p = &x;
~~~

- The ownership rules still apply to managed values inside `unsafe`.

## 2.14 Default values

`default` and `default(T)` give the default of a type: `0` for numbers, `false`, `'\0'`, `""` for a `string`, and `null` for an optional. A bare `default` takes its type from the target.

```nz fragment output="0 0 False 0 True\n"
var x = default(int);
int y = default;
bool b = default;
char c = default;
int? n = default;
Console.WriteLine($"{x} {y} {b} {(int)c} {n == null}");
```

```nz fragment output="True True\n"
string s = default;
string? t = default;
Console.WriteLine($"{s == ""} {t == null}");
```

- In NZ a non-optional type never holds `null`, so the default of `string` is `""`, as the default of `int` is `0`. An empty `T?` is never turned into a `T` by itself: write `s ?? ""`.

## 2.15 Conversions

**Implicit conversions** exist only where every value of the source fits the target: `sbyte` to `short`, `int`, `long`, `nint`, `float`, `double`; `byte` to every wider integer type and the reals; `int` to `long`, `nint`, `float`, `double`; `uint` to `long`, `ulong`, `nuint`, `float`, `double`; `long` and `ulong` to `float` and `double`; `float` to `double`; and `char` as in 2.5. An integer constant converts to any integer type that holds it (`byte b = 7;`).

When two operands meet, both are converted to one type first: `double` if either is `double`, else `float`, else `ulong`, `long`, `uint` or `int`. `ulong` with a signed type has no common type.

```nz fragment output="5 5 3 4\n"
int x = 5;
long y = x;
double z = x;
float f = 3;
uint u = 5;
int i = -1;
long r = u + i;
Console.WriteLine($"{y} {z} {f} {r}");
```

~~~nz fragment error="cannot apply `+` to `ulong` and `int`"
ulong a = 5;
int b = 1;
var c = a + b;
~~~

**Explicit conversions** are casts, `(T)x`. A cast is checked: a value that does not fit stops the program, and a constant that does not fit is a compile-time error. The pairs: integer to integer, `float` or `double`; real to integer (truncated toward zero), `char` or the other real type; `char` to integer or real; integer to `char`; an enum to and from those types; and any type to itself.

```nz fragment output="200 2 -2 A 65\n"
int i = 200;
double d = 2.9;
Console.WriteLine($"{(byte)i} {(int)d} {(int)-d} {(char)65} {(int)'A'}");
```

~~~nz fragment error="constant `300` does not fit `byte`"
byte b = (byte)300;
~~~

- Casts are checked even outside `checked`; `(Name)(x)` is a call of `Name`, not a cast (write the cast of a parenthesised value to a built-in type, or use a variable), and `(Name)(byte)x` is an error (NZ0582): write `(Name)checked((byte)x)`; a too large `double` cast to `float` stops instead of giving an infinity.

## 2.16 Checked arithmetic

Integer arithmetic is **checked by default**: an overflow stops the program with `nz: integer overflow`, and a narrowing back into a small type stops with ``nz: value does not fit in `byte` ``. `unchecked(expr)` and `unchecked { ... }` make it wrap instead; `checked(...)` and `checked { ... }` restore the default. Division by zero always stops.

```nz fragment output="-2147483648 4 2147483646\n"
int big = 2147483647;
int wrapped = unchecked(big + 1);
mut byte b = 0;
unchecked { b--; }
int ok = checked(big - 1);
Console.WriteLine($"{wrapped} {unchecked((byte)260)} {ok}");
```

~~~nz fragment error="constant expression overflows `int`"
int x = 2147483647 + 1;
~~~

- Arithmetic is checked by default. An overflow throws `OverflowException`, and stops the program when nothing catches it.

# 3. Variables and constants

## 3.1 Local variables and `var`

`T name = value;` declares a local with a type; `var name = value;` takes the type from the value. A local changes only when it is declared `mut` (see [Ownership](Ownership.md#changing-a-value-mut)).

```nz fragment output="5 1.5 hi\n"
int a = 5;
var b = 1.5;
var c = "hi";
Console.WriteLine($"{a} {b} {c}");
```

~~~nz fragment error="cannot infer the type of a variable from `null`"
var n = null;
~~~

- Assigning a class value to another variable moves it (3.6).

`ref var x = ref place;` declares a variable that borrows a place for writing, and `in var x = in place;` one that borrows it for reading. The type may stand in place of `var`. A variable without the word owns its value: `var x = F(in a);` copies what `F` lends, and is an error when that value moves; see [Ownership](Ownership.md#borrows-where-values-go).

```nz fragment output="2 7\n"
mut int[] a = [1, 2];
ref var first = ref a[0];
first = 7;
in var second = in a[1];
Console.WriteLine($"{second} {a[0]}");
```

~~~nz fragment error="does not say whether `first` is a borrow or a variable of its own"
mut int[] a = [1, 2];
var first = ref a[0];
~~~

## 3.2 Definite assignment

Every non-optional local must be initialized where it is declared.

```nz fragment error="must be initialized"
int x;
```

- Write `int x = ...;`, or use a conditional, a `switch` expression or a local function.

## 3.3 Scope

A local belongs to its whole block and can be used from its declaration on. Its name cannot be declared again in that block or an inner one, also not before the declaration.

```nz fragment error="already declared"
int x = 1;
{
    int x = 2;
}
```


## 3.4 `const`

`const T Name = value;` declares a compile-time constant, local or at the top level. The value is a constant expression.

```nz output="20 nz 20000\n"
package main;

import std.io.Console;

const int Max = 10 * 2;
const string Name = "nz";

void Main(string[] args) {
    const long Big = Max * 1000L;
    Console.WriteLine($"{Max} {Name} {Big}");
}
```

```nz fragment error="cannot be a constant type"
const double D = 1.5;
```

- Real and `char` constants are not supported.

## 3.6 Ownership of variables

A class object has one owner. Assigning it to another variable, or passing it by value, **moves** it; the old variable cannot be used until it gets a new value. Numbers, `bool`, `char`, enums and `string` are copied. A struct or union moves as an object does, unless [`[#Copy]`](Ownership.md#copying-and-moving-copy) stands above its declaration. `in` and `ref` lend a value for one call instead (4.4).

~~~nz error="use of moved value `a`"
package main;

import std.io.Console;

class Box { public int V { get; set; } = 1; }

void Main(string[] args) {
    Box a = new Box();
    Box b = a;
    Console.WriteLine($"{a.V}");
}
~~~

- Assigning a class value moves it, and the old variable is not usable afterwards. See [Ownership](Ownership.md).

# 4. Expressions

## 4.1 Simple names, literals, parentheses and `this`

A name refers to a local, a parameter, a member or a type. `( e )` groups. `this` is the current object inside a method.

```nz output="3\n"
package main;

import std.io.Console;

class Point {
    public int X { get; set; } = 1;
    public int Y { get; set; } = 2;
    public int Sum() { return this.X + Y; }
}

void Main(string[] args) {
    var p = new Point();
    Console.WriteLine($"{p.Sum()}");
}
```

- `base.M()` calls the member of the base class.

## 4.2 Member access

`x.y` reads a field, property or method of `x`, a static member of a type (`int.MaxValue`), or a member of an enum.

```nz fragment output="3 ABC 2147483647\n"
string s = "abc";
Console.WriteLine($"{s.Length} {s.ToUpper()} {int.MaxValue}");
```

- `->` reads a member through a pointer, inside `unsafe` code only.

## 4.3 Invocation

`f(a, b)` calls a function or method. Arguments are evaluated from left to right, also when they are named.

```nz output="7\n"
package main;

import std.io.Console;

int Add(int a, int b) {
    return a + b;
}

void Main(string[] args) {
    Console.WriteLine($"{Add(3, 4)}");
}
```

- Passing a class object by value moves it into the call.

## 4.4 `ref`, `in` and `out` arguments

A `ref` parameter lends the argument for writing, an `in` parameter lends it for reading, and an `out` parameter hands a result back; each lasts for the time of the call. **The caller writes the same word at the call**: `Bump(ref n)`, `Next(in n)`, `TryParse(s, out v)`. A `Span<T>` parameter may write what it views, so an array, a span or a part of one handed to it takes `ref` too: `Fill(ref a)`, `Fill(ref a[1..])`; for a `ReadOnlySpan<T>` parameter the word is `in`: `Sum(in a)`. A value made in the argument takes no word: `Fill(new int[3])`, `Fill([1, 2])`.

```nz output="2 3\n"
package main;

import std.io.Console;

void Bump(ref int x) {
    x++;
}

int Next(in int x) {
    return x + 1;
}

void Main(string[] args) {
    mut int n = 1;
    Bump(ref n);
    Console.WriteLine($"{n} {Next(in n)}");
}
```

A call without the marker is an error that says what to write:

~~~nz error="argument 1 of `Bump` is a `ref` parameter, so the call must say so"
package main;

void Bump(ref int x) {
    x++;
}

void Main(string[] args) {
    int n = 1;
    Bump(n);
}
~~~

A marker the parameter does not have is refused the same way (``argument 1 of `Take` is passed by value, so `ref` does not belong here; write `Take(a)` ``), and so is the wrong one.

An `out` argument may declare its variable at the call: `out int n`, `out var n`, or `out _` to discard the value. The variable is in scope for the rest of the enclosing block (so `if (!TryParse(s, out int n)) return;` leaves `n` usable below), but not for the other arguments of the same call: the callee assigns it when the call returns, so `F(out C c, c.N)` is an error (use of an unassigned local), and so is capturing it in a lambda argument. An existing variable may be read by the other arguments (`F(out x, x.N)` reads the old value), and a string or a copied value may be passed by value and as `out` in either order (`F(s, out s)`, `F(out s, s)`): the arguments are read first, the `out` target is assigned after the call. An owned object (a class instance) is moved when passed by value, and both orders work for it too, `F(c, out c)` and `F(out c, c)`: the call takes the old object, and `c` holds the new one afterwards. When the call throws, `c` holds nothing, and using it in the `catch` or later is a use of a moved value.

```nz output="3\n"
package main;

import std.io.Console;

bool TryParse(string s, out int value) {
    if (s.Length == 0) {
        value = 0;
        return false;
    }
    value = s.Length;
    return true;
}

void Main(string[] args) {
    if (TryParse("abc", out int n)) {
        Console.WriteLine(n);
    }
    TryParse("x", out _);
}
```

The callee must assign every `out` parameter on every path that returns (a path that throws needs nothing), and may not read it before it is assigned:

~~~nz error="out parameter `v` is not assigned on every path"
package main;

void Fill(out int v, bool c) {
    if (c) {
        v = 1;
    }
}

void Main(string[] args) {
    Fill(out int x, true);
}
~~~

- A `ref` or `out` argument cannot share storage with another argument that the call lends (`ref`, `in` or `out`), and a `ref` argument not with one that the call moves either (`F(ref c, c)`). Neither can be a property (copy it into a variable first). A list element can be passed by `ref`, not by `out`.
- An `out` parameter cannot be used inside a lambda or local function of its own function; use a local variable there and assign the parameter after it.
- `out int n` / `out var n` must stand where the call certainly runs: not in the right operand of `&&`, `||`, `??`, nor in a `?:` or `switch` arm. Declare the variable first and write `out n` there.
- Not supported yet, with a message that says to declare the variable first: an `out` declaration in a loop condition, in a `for` step, in a `case` guard of a `switch` statement and in a field initializer.
- An `out` parameter that a `defer` statement reads must be assigned before the `defer` (the deferred code also runs when the function throws).
- Operators, indexers, `[Export]` functions, lambda parameters and extension receivers cannot be `out`.
- `in` is written at the call for your own functions; library members take no marker for `in` (`a.CompareTo(b)`; `a.CompareTo(in b)` is accepted too). `ref` and `out` are written everywhere.

## 4.5 Named and default arguments

A parameter can have a default value; a call may leave it out. An argument can name its parameter. Positional arguments come first.

```nz output="20 6\n"
package main;

import std.io.Console;

int Scale(int a, int b = 10) {
    return a * b;
}

void Main(string[] args) {
    Console.WriteLine($"{Scale(2)} {Scale(b: 3, a: 2)}");
}
```


## 4.6 `params`

`params T[] xs` or `params Span<T> xs` as the last parameter takes any number of arguments.

```nz output="3 2\n"
package main;

import std.io.Console;

int Count(params int[] xs) {
    return xs.Length;
}

int Total(params Span<int> xs) {
    return xs.Length;
}

void Main(string[] args) {
    Console.WriteLine($"{Count(1, 2, 3)} {Total(4, 5)}");
}
```

- With `params T[]` the array moves into the callee.
- One array given for a `params Span<T>` is lent for writing: `Total(ref a)`.

## 4.7 Element access and indexes from the end

`a[i]` reads or writes an element of an array, a list, a string or a span. `a[^1]` is the last element.

```nz fragment output="3 10 1 108\n"
int[] a = [3, 1];
List<int> l = [1, 2, 10];
int i = 0;
Console.WriteLine($"{a[0]} {l[^1]} {a[^1]} {"hello"[2]}");
```

- A string's index is a byte position and its element is that `byte` (2.6): `"hello"[2]` is `108`, the byte of `l`; `a[i]` of a class element is the element in place, not a copy of a reference: `in var x = in a[i];` borrows it.

## 4.8 Ranges

`a[x..y]` takes a part. On a `string` it gives a new string; on a span parameter, a span over the same storage.

```nz fragment output="el he llo\n"
string s = "hello";
Console.WriteLine($"{s[1..3]} {s[..2]} {s[^3..]}");
```


## 4.9 Object creation and object initializers

`new T(args)` creates an object. An object initializer sets members after the constructor: `new T { X = 1 }`.

```nz output="1 2\n"
package main;

import std.io.Console;

class Point {
    public int X { get; set; } = 0;
    public int Y { get; set; } = 0;
}

void Main(string[] args) {
    var p = new Point { X = 1, Y = 2 };
    Console.WriteLine($"{p.X} {p.Y}");
}
```

```nz fragment error="collection initializers"
List<int> l = new List<int> { 1, 2 };
```

- The new object has one owner (3.6).

## 4.10 Array creation

`new T[n]` creates `n` default elements. `new T[] { ... }`, `new[] { ... }` and `T[] a = { ... };` list the elements.

```nz fragment output="3 2 7\n"
int[] a = new int[3];
var b = new[] { 1, 2 };
int[] c = { 7 };
Console.WriteLine($"{a.Length} {b[1]} {c[0]}");
```

```nz fragment output="3 True\n"
var names = new string[3];
Console.WriteLine($"{names.Length} {names[0] == ""}");
```

- The element type needs a default value, so `new Node[3]` for a class `Node` is refused (use `new Node?[3]`); the elements of a `string[]` are `""`.

## 4.11 Collection expressions and spread

`[a, b, c]` creates an array, a `List<T>` or a span argument, from its target type. `..xs` spreads the elements of another collection.

```nz fragment output="3 4 3\n"
int[] a = [1, 2];
int[] b = [..a, 3];
List<int> l = [0, ..b];
Console.WriteLine($"{b.Length} {l.Count} {l[3]}");
```

```nz fragment error="there is no target type for the collection expression"
var xs = [1, 2];
```

- Spreading owned elements is refused (they would get a second owner).

## 4.12 Null-conditional `?.` and `?[]`

`x?.y` and `x?[i]` give `null` when `x` is `null`, and otherwise access the member or element. The result is optional.

```nz fragment output="True True 3\n"
List<int>? l = null;
int? first = l?[0];
string? s = null;
int? n = s?.Length;
string t = "abc";
Console.WriteLine($"{first == null} {n == null} {t?.Length}");
```


## 4.13 Null-coalescing `??` and `??=`

`a ?? b` is `a` when it is not `null`, else `b`. `x ??= v` assigns `v` only when `x` is `null`; as a statement it narrows `x` to non-null.

```nz fragment output="7 5\n"
int? a = null;
int b = a ?? 7;
mut int? c = null;
c ??= 5;
int d = c;
Console.WriteLine($"{b} {d}");
```

- The left side of `??=` must be optional.

## 4.14 Checked unwrap `x!`

`x!` is the value of an optional of a reference type (`string?`, a class, an interface, a collection, a handle, a function value), of type `T`. When `x` is null it throws `NullReferenceException` (`Object reference not set to an instance of an object.`) at the `!`. `x!` is the place `x`: a method call on it borrows `x`, and moving it moves the value out of `x`.

```nz fragment output="3 3\n"
string? s = "abc";
List<string?> l = [s];
Console.WriteLine($"{s!.Length} {l[0]!.Length}");
```

- `!` on an optional value type (`int?`, a struct, an enum) is an error; use `.Value` or `??`.
- `!` on a value that is not optional is a warning and does nothing.
- `x! = v` is an error.
- A parenthesized name before `!` is read as a cast, as `(T)x` is: write `a!`, not `(a)!`.

## 4.15 Arithmetic operators

`+ - * / %`, unary `+` and `-`. `+` also joins strings. Integer division truncates toward zero.

```nz fragment output="2 -2 1 ab1 2.5\n"
Console.WriteLine($"{5 / 2} {-5 / 2} {7 % 3} {"a" + "b" + 1} {10.0 / 4}");
```

- Integer overflow and narrowing are checked (2.16).

## 4.16 Shift and bitwise operators

`<< >> >>>` shift; `& | ^ ~` work bit by bit on integers, and `& | ^` also on `bool` (both sides evaluated). `>>` keeps the sign of a signed type; `>>>` always shifts in zeros. The count is masked to the width of the type.

```nz fragment output="20 15 4294967055 48 241 15 True 1099511627776\n"
mut int x = 10;
x = x << 2 >> 1;
uint u = 0xF0;
long l = 1L << 40;
Console.WriteLine($"{x} {u >>> 4} {~u} {u & 0x30} {u | 1} {u ^ 0xFF} {true ^ false} {l}");
```


## 4.17 Comparison and equality

`< > <= >=` compare numbers and `char`; `==` and `!=` compare numbers, `bool`, `char`, strings (by bytes), enums and optionals. Two arrays or two collections (`List`, `Dictionary`, `HashSet`, `Stack`, `Queue`, `Table`) are not compared with `==` or `!=`: compare `Count` (`Length` of an array), then the elements. `== null` works on an optional collection, and a type with `[#Equals]` compares a list field by its elements.

```nz fragment output="True True False True\n"
Console.WriteLine($"{1 < 2} {"a" == "a"} {'a' == 'b'} {1 == 1.0}");
```

- String comparison is ordinal (it never depends on a culture).

## 4.18 Logical operators

`&&` and `||` evaluate the right side only when needed; `!` negates.

```nz fragment output="False True True\n"
bool a = true;
bool b = false;
Console.WriteLine($"{a && b} {a || b} {!b}");
```


## 4.19 Increment and decrement

`x++`, `x--`, `++x`, `--x` on numbers, `char` and enums.

```nz fragment output="4 2 1\n"
mut int i = 1;
int a = i++ + ++i;
int b = i-- - --i;
Console.WriteLine($"{a} {b} {i}");
```

- Checked, also on small types.

## 4.20 Assignment and compound assignment

`=` assigns and gives the assigned value. `+= -= *= /= %= &= |= ^= <<= >>= >>>= ??=` combine an operator with assignment; the target and its index are evaluated once. All are right-associative.

```nz fragment output="3 1 2 10 1\n"
mut int x = 1;
mut int y = 2;
int z = x = y;
x += y -= 1;
mut int[] a = [9];
mut int i = 0;
a[i++] += 1;
Console.WriteLine($"{x} {y} {z} {a[0]} {i}");
```

- Assigning a class value moves it; the old value of the target is dropped.

## 4.21 Conditional operator `?:`

`c ? a : b` evaluates one of its arms.

```nz fragment output="yes\n"
int x = 3;
Console.WriteLine(x > 2 ? "yes" : "no");
```

Where the type is known, each arm converts to it, as an arm of a `switch` does: `byte b = c ? 1 : 2;`.


## 4.22 `is`

`x is T`, `x is T v` and `x is pattern` test a value against a type or a pattern (section 6) and give a `bool`. A variable declared by the pattern is in scope where the test is true. It only reads the value; `x is ref T v` lends the value for writing and `x is mut T v` makes a variable of its own (6.1).

```nz fragment output="True True 5\n"
int? n = 5;
int x = 7;
Console.WriteLine($"{x is int} {x is > 1 and < 10} {(n is int v ? v : 0)}");
```


## 4.24 Cast expressions

`(T)x` converts explicitly; the rules are in 2.15. A cast binds like a prefix operator.

```nz fragment output="66 3\n"
double d = 3.7;
Console.WriteLine($"{(int)'A' + 1} {(int)d}");
```

- See 2.15.

## 4.25 `switch` expressions

`x switch { pattern => value, ... }` gives the value of the first arm whose pattern matches. Arms are separated by commas, and `_` matches anything. An arm that earlier arms already cover is an error; a `switch` that leaves out a value of a union, `bool`, an optional or a tuple of these is an error. Over another type it is a warning, and an unmatched value stops the program with `SwitchExpressionException`.

```nz fragment output="small\n"
int x = 3;
string s = x switch {
    < 0 => "negative",
    0 => "zero",
    > 0 and < 10 => "small",
    _ => "big",
};
Console.WriteLine(s);
```

```nz fragment warning="does not cover every value"
int x = 7;
string s = x switch { 1 => "a", 2 => "b" };
```


## 4.27 `nameof`

`nameof(x)` is the last name of `x` as a `string` constant.

```nz fragment output="count Length\n"
int count = 1;
string s = "a";
Console.WriteLine($"{nameof(count)} {nameof(s.Length)}");
```


## 4.29 `sizeof`

`sizeof(T)` is the size in bytes of a built-in numeric type, `bool`, `char`, an enum, or (in `unsafe`) a pointer or a struct.

```nz fragment output="4 8 1 4\n"
Console.WriteLine($"{sizeof(int)} {sizeof(double)} {sizeof(bool)} {sizeof(char)}");
```

- `sizeof(char)` is 4 (2.5).

## 4.30 `default`

See 2.14.

- See 2.14.

## 4.31 `checked` and `unchecked` expressions

`checked(e)` and `unchecked(e)` choose the overflow behaviour of the integer operations written inside `e` (2.16).

```nz fragment output="-2147483648 44\n"
int big = int.MaxValue;
Console.WriteLine($"{unchecked(big + 1)} {unchecked((byte)300)}");
```

- The default outside is checked; `/`, `%`, real-to-integer casts and integer-to-`char` casts stay checked inside `unchecked`.

## 4.36 `stackalloc`

`stackalloc T[n]` allocates `n` elements on the stack. Today it initializes a pointer local inside `unsafe`.

```nz output="1\n"
package main;

import std.io.Console;

void Main(string[] args) {
    unsafe {
        int* q = stackalloc int[4];
        q[0] = 1;
        Console.WriteLine($"{q[0]}");
    }
}
```

```nz fragment error="stackalloc can only initialize a pointer local"
Span<int> s = stackalloc int[4];
```

- `stackalloc` initializes only a pointer local, inside `unsafe`; the `Span<int>` form is refused.

## 4.37 Error propagation `?` (NZ only)

`e?` after an expression of type `Result<T, E>` gives the `Ok` value, or returns the `Err` from the function at once. On a `T?` in a function that returns an optional, it returns `null`. It is NZ's own operator.

```nz output="7 -1\n"
package main;

import std.io.Console;
import std.result.{Result, Ok, Err};

Result<int, string> Parse(string s) {
    if (s == "7") {
        return new Ok<int>(7);
    }
    return new Err<string>("bad");
}

Result<int, string> Twice(string s) {
    int v = Parse(s)?;
    return new Ok<int>(v);
}

int Show(Result<int, string> r) => r switch {
    Ok<int> ok => ok.Value,
    Err<string> => -1,
};

void Main(string[] args) {
    Console.WriteLine($"{Show(Twice("7"))} {Show(Twice("x"))}");
}
```

- When the next token can start an expression, `?` is the conditional operator: write `(f()?) - 1`. More in [Error Handling](Error-Handling.md).

# 5. Statements

## 5.1 Blocks and the empty statement

`{ ... }` groups statements and opens a scope.

```nz fragment output="1\n"
{
    int x = 1;
    Console.WriteLine($"{x}");
}
```

~~~nz fragment error="expected an expression, found `;`"
;
~~~

- An opening `{` stays on the same line as its statement (a style rule of NZ).

## 5.2 Declaration and expression statements

A declaration (3.1, 3.4), a local function (5.18) or an expression with an effect (an assignment, a call, `++`, `--`, `new`, `e?`) followed by `;`.

```nz fragment output="2\n"
mut int x = 1;
x++;
Console.WriteLine($"{x}");
```

- `F()?;` is allowed as a statement (the value is discarded).

## 5.3 `if` and `else`

```nz fragment output="two\n"
int x = 2;
if (x == 1) {
    Console.WriteLine("one");
} else if (x == 2) {
    Console.WriteLine("two");
} else {
    Console.WriteLine("other");
}
```

- A test such as `x != null` narrows an optional inside the branch.

## 5.4 `switch` statement

Sections start with one or more `case` labels or `default`, and a section may not fall through to the next one. Labels take every pattern of section 6 and `when` guards. A `switch` over a union, `bool`, an optional of one of these or a tuple of them handles every value or has a `default`. Over any other type (an enum, `int`, `string?`) it may leave values out: nothing runs when no label matches.

```nz fragment output="two or three\n"
int x = 2;
switch (x) {
    case 1:
        Console.WriteLine("one");
        break;
    case 2 or 3:
        Console.WriteLine("two or three");
        break;
    case int n when n > 5:
        Console.WriteLine("big");
        break;
    default:
        Console.WriteLine("other");
        break;
}
```

```nz fragment error="control cannot fall through"
int x = 1;
switch (x) {
    case 1:
        Console.WriteLine("one");
    case 2:
        break;
}
```

~~~nz fragment error="this `switch` must handle every value of `bool`: `false` not handled"
bool ready = args.Length > 0;
switch (ready) {
    case true:
        Console.WriteLine("yes");
        break;
}
~~~


## 5.5 `while`

```nz fragment output="3\n"
mut int j = 0;
while (j < 3) {
    j++;
}
Console.WriteLine($"{j}");
```


## 5.6 `do ... while`

```nz fragment output="2\n"
mut int k = 0;
do {
    k++;
} while (k < 2);
Console.WriteLine($"{k}");
```


## 5.7 `for`

`for (init; condition; step)`; each part may be empty.

```nz fragment output="10\n"
mut int total = 0;
for (int i = 0; i < 5; i++) {
    total += i;
}
for (;;) {
    break;
}
Console.WriteLine($"{total}");
```


## 5.8 `foreach`

`foreach (T x in c)` walks an array, a list, a dictionary, a set or a span. A string is walked through `s.Chars()` or `s.Bytes()`. The collection cannot change during the loop.

```nz fragment output="3\n"
List<int> xs = [1, 2];
mut int total = 0;
foreach (var x in xs) {
    total += x;
}
Console.WriteLine($"{total}");
```

- The loop variable only reads its element, whatever the element's type is; writing to it or to a part of it is an error (NZ4913). The collection is frozen while it is walked.

`foreach (ref var x in c)` lends each element of an array, a `List<T>` or a `Span<T>` for writing, and `foreach (in var x in c)` borrows each one in place for reading. The element type may stand in place of `var`.

```nz fragment output="10 20\n"
mut List<int> xs = [1, 2];
foreach (ref var x in xs) {
    x *= 10;
}
Console.WriteLine($"{xs[0]} {xs[1]}");
```

~~~nz fragment error="`x` is a `foreach` variable, which only reads its element"
mut List<int> xs = [1, 2];
foreach (var x in xs) {
    x *= 10;
}
~~~

- A dictionary and a `Table<T>` have no `ref` loop; walk `d.Keys` or `t.Ids` and change `d[k]` or `t[id]` ([Ownership](Ownership.md#foreach-borrows-its-collection)).

## 5.9 `break` and `continue`

`break` leaves the innermost loop or `switch`; `continue` starts the next iteration. With a label they target an outer loop: `break outer;`, `continue outer;`.

```nz fragment output="20\n"
mut int total = 0;
outer: for (int a = 0; a < 3; a++) {
    for (int b = 0; b < 3; b++) {
        if (b == 1) continue outer;
        if (a == 2) break outer;
        total += 10;
    }
}
Console.WriteLine($"{total}");
```

- Labeled `break` and `continue` are NZ's own way to leave an outer loop.

## 5.10 No `goto`

NZ has no `goto`, `goto case`, `goto default` or labels outside loops. `goto` is refused, ``` `goto` is not part of NZ ```, and a label before a statement that is not a loop is ``a label must be followed by a loop``.

- Leave nested loops with `break` and a condition on the outer loop, a labeled `break` (5.9), or `return` from a small function.
- Clean up with `defer`, `using` or `finally`.
- Write a state machine as a `switch` on the state inside a loop.

## 5.11 `return`

`return;` leaves a `void` function; `return e;` gives its result. Pending `defer` statements and drops run first.

```nz output="-1 4\n"
package main;

import std.io.Console;

int Get(int? v) {
    if (v == null) return -1;
    return v;
}

void Main(string[] args) {
    Console.WriteLine($"{Get(null)} {Get(4)}");
}
```

- An early `return` narrows an optional after the test.

## 5.12 `using`

`using (var x = e) { ... }` owns `x` for the block and drops it at the end, and its `Dispose` runs there, as at every drop (see [Syntax-Declarations 17.7](Syntax-Declarations.md#177-idisposable-and-dispose)). The type of `x` must implement `IDisposable`.

```nz output="in 1\nclose\nend\n"
package main;

import std.io.Console;

class R : IDisposable {
    public int V { get; set; } = 1;
    public void Dispose() { Console.WriteLine("close"); }
}

void Main(string[] args) {
    using (var r = new R()) {
        Console.WriteLine($"in {r.V}");
    }
    Console.WriteLine("end");
}
```

- The forms `using (T x = e)`, `using (e)`, several declarators in one statement, and the declaration `using var x = e;` all work. The `Dispose` runs once, when the value is dropped.
- The type must implement `IDisposable` (also through an optional, or a type parameter whose bound does). Any other type is refused, ``` `using` needs a type that implements `IDisposable`: `R` does not ```, since such a `using` would do nothing at its end.
- The block owns the value, so `using (x) { }` with an existing local moves `x` into the block.

## 5.14 `fixed`

Inside `unsafe`, `fixed (T* p = array) { ... }` gives a pointer to the elements for the block.

```nz output="8\n"
package main;

import std.io.Console;

void Main(string[] args) {
    unsafe {
        int[] arr = [9, 8];
        fixed (int* f = arr) {
            Console.WriteLine($"{f[1]}");
        }
    }
}
```


## 5.15 `defer` (NZ only)

`defer statement;` or `defer { ... }` runs when the enclosing block ends, in reverse order of the `defer` statements, on every way out of the block.

```nz fragment output="body\nsecond\nfirst\n"
{
    defer Console.WriteLine("first");
    defer Console.WriteLine("second");
    Console.WriteLine("body");
}
```


## 5.16 `unsafe`

`unsafe { ... }` turns on pointers, `&`, `fixed`, `stackalloc`, mutable statics and calls into C for the block.

```nz output="1\n"
package main;

import std.io.Console;

static mut int counter = 0;

void Main(string[] args) {
    unsafe {
        counter++;
        Console.WriteLine($"{counter}");
    }
}
```

- A mutable static is only usable inside `unsafe`; types, null safety, overflow checks and the ownership of managed values stay checked inside `unsafe`.

## 5.17 `checked` and `unchecked` blocks

`checked { ... }` and `unchecked { ... }` set the overflow behaviour of the statements inside (2.16).

```nz fragment output="255\n"
mut byte b = 0;
unchecked {
    b--;
}
Console.WriteLine($"{b}");
```

- The default outside is checked.

## 5.18 Local functions

A function declared directly inside a block is visible in that block, before or after its declaration. It reads the variables around it as a read-only borrow for each call.

```nz fragment output="16 6\n"
int factor = 3;
int Square(int v) {
    return v * v;
}
int Times(int v) => v * factor;
Console.WriteLine($"{Square(4)} {Times(2)}");
```

```nz fragment error="must start with an uppercase letter"
int square(int v) {
    return v * v;
}
Console.WriteLine($"{square(2)}");
```

- A local function cannot change the variables it captures. Its name is PascalCase, as every function's is.

## 5.19 `try`, `catch` and `finally`

`try { ... } finally { ... }` works: the `finally` block runs on every way out of the `try` block (its end, `return`, `break`, `continue`, `?`). `throw new E(...)` raises an exception, an object of `Exception` or a class derived from it; `catch (E e)` takes one of class `E`, `catch (E e) when (cond)` only when `cond` holds, and the `finally` block runs after a `catch` block too. Besides `throw`, a `catch` takes integer overflow and division by zero, a failed checked conversion, an index outside an array, a list or a string, `.Value` and `x!` of `null`, a `switch` expression with no matching arm, and the failure of every standard library member (`int.Parse` of text that is no number, `Substring`, a missing `Dictionary` key, `Pop` of an empty `Stack`, a file that is not there). A negative integer made an `Index` and `a?[i]` outside the array raise an exception a `catch` takes as well. A failed `Assert` and `Abort` still stop the program: no `catch` sees them, and a `catch` around them is accepted. An exception nothing catches stops the program too. See [Error Handling](Error-Handling.md#8-exceptions). The no-throw way stays available: `Try`-prefixed members and `Result` with `?`.

```nz output="caught: division by zero\ndone\n"
package main;

import std.io.Console;

int Ratio(int a, int b) => a / b;

void Main(string[] args) {
    try {
        Console.WriteLine(Ratio(1, args.Length));
    } catch (DivideByZeroException e) when (args.Length == 0) {
        Console.WriteLine("caught: " + e.Message);
    } finally {
        Console.WriteLine("done");
    }
}
```

```nz fragment output="a\nb\n"
try {
    Console.WriteLine("a");
} finally {
    Console.WriteLine("b");
}
```

- `throw`, `catch` and `finally` work; a failed `Assert` and `Abort` still stop the program.

## 5.22 Deconstruction statement

`var (a, b) = e;` splits a tuple or a `[#Record] struct` into new variables; `_` discards an element.

```nz fragment output="1 a\n"
var (n, s) = (1, "a");
Console.WriteLine($"{n} {s}");
```

- See 2.11.

# 6. Patterns

Patterns appear after `is`, in `switch` expression arms and in `case` labels.

## 6.1 Type and declaration patterns

`T` tests that a value is a `T` (for an optional: not `null`; for a union: holds the case `T`). `T name` also binds the value.

```nz output="circle 2\nsquare\n"
package main;

import std.io.Console;

union Shape(Circle, Square);
[#Record]
struct Circle(double R);
[#Record]
struct Square(double S);

string Describe(Shape s) => s switch {
    Circle c => $"circle {c.R}",
    Square => "square",
};

void Main(string[] args) {
    Console.WriteLine(Describe(new Circle(2.0)));
    Console.WriteLine(Describe(new Square(3.0)));
}
```

The variable only reads the value it matched. `ref T name` borrows the value for writing, which needs a place that may change. `mut T name` is a variable of its own: a copy, or the value taken over from a variable that is not used again (see [the limits](Ownership.md#what-a-pattern-variable-may-do)). Both words stand after `is`, after `case` and at the start of an arm.

```nz output="6 5\n"
package main;

import std.io.Console;

class Circle { public int R { get; set; } = 2; }
class Square { }

union Shape(Circle, Square);

void Main(string[] args) {
    mut Shape s = new Circle();
    if (s is ref Circle c) {
        c.R = 6;
    }
    int? n = 4;
    if (s is Circle now && n is mut int own) {
        own += 1;
        Console.WriteLine($"{now.R} {own}");
    }
}
```

~~~nz fragment error="`v` is a pattern variable, which only reads the value it matched"
mut int? n = 4;
if (n is int v) {
    v = 5;
}
~~~

- A binding of an owned value borrows it; it does not copy a reference. `mut Circle c` takes the value over. On a class, `T` tests the real class of the object, so an object of a class derived from `T` matches too ([5.9](../05-object-oriented-programming.md#59-inheritance)).

## 6.2 Constant patterns

A literal, `null`, a named constant or an enum member. A member of the enum that is tested may be written without its type: `case Red:`, `c is Red`. On a `T?`, a constant tests the value.

```nz fragment output="null\n"
string? s = null;
switch (s) {
    case null:
        Console.WriteLine("null");
        break;
    case "a":
        Console.WriteLine("a");
        break;
    default:
        Console.WriteLine("other");
        break;
}
```


## 6.3 Relational patterns

`< v`, `<= v`, `> v`, `>= v` on integers, `char`, `float`, `double` and enums.

```nz fragment output="True\n"
char ch = 'x';
Console.WriteLine($"{ch is >= 'a' and <= 'z'}");
```


## 6.4 Logical patterns: `not`, `and`, `or`

`not` binds tighter than `and`, which binds tighter than `or`; parentheses group.

```nz fragment output="a True\n"
int x = 3;
string s = x switch { (> 0 and < 5) or 10 => "a", _ => "b" };
int? n = 5;
Console.WriteLine($"{s} {n is not null}");
```

`x is not T v` declares `v` where the test fails: after `if (v is not int n) { return; }` the variable `n` is in scope and assigned for the rest of the block, and in the `else` branch and the right operand of `||` (not after `&&`). `is not ref T v` and `is not mut T v` declare it as `is ref T v` and `is mut T v` do.

```nz fragment output="2\n"
int? v = 1;
if (v is not int n) {
    return;
}
Console.WriteLine(n + 1);
```

~~~nz fragment error="a variable cannot be declared under `not`"
int? v = 1;
if (v is not int n and not 3) {
    return;
}
~~~

- A variable under `not` is allowed only when the `not` is the whole pattern (`x is not T v`); inside `and`, `or` or parentheses it is an error.

## 6.5 Property patterns

`{ Member: pattern, ... }`, optionally after a type and followed by a name, tests fields of classes, structs and tuples.

```nz output="y-axis 3\n"
package main;

import std.io.Console;

class Point {
    public int X { get; set; } = 0;
    public int Y { get; set; } = 0;
}

void Main(string[] args) {
    var p = new Point { X = 0, Y = 3 };
    string a = p switch {
        { X: 0, Y: > 1 } => "y-axis",
        _ => "other",
    };
    if (p is Point { X: 0 } q) {
        Console.WriteLine($"{a} {q.Y}");
    }
}
```


## 6.6 Positional patterns

`(p1, p2, ...)` matches a tuple or a `[#Record] struct` by position.

```nz output="one 2 match\n"
package main;

import std.io.Console;

[#Record]
struct Pair(int A, int B);

void Main(string[] args) {
    var pr = new Pair(1, 2);
    string b = pr switch { (1, var y) => $"one {y}", _ => "no" };
    var t = (1, "a");
    string c = t switch { (1, "a") => "match", _ => "no" };
    Console.WriteLine($"{b} {c}");
}
```

- Works on tuples and `[#Record] struct`s; a user `Deconstruct` method is not used.

## 6.7 `var` pattern

`var x` matches any value and binds it for reading. `ref var x` borrows the part for writing, and `mut var x` makes a variable of its own.

```nz fragment output="one 2\n"
var t = (1, 2);
string s = t switch { (1, var y) => $"one {y}", _ => "no" };
Console.WriteLine(s);
```

```nz fragment output="7\n"
mut var t = (1, 2);
if (t is (1, ref var y)) {
    y = 7;
}
Console.WriteLine(t.Item2);
```


## 6.8 Discard pattern

`_` matches anything without binding.

```nz fragment output="other\n"
int x = 9;
Console.WriteLine(x switch { 1 => "one", _ => "other" });
```


## 6.10 `when` guards

`pattern when condition` adds a condition to a `switch` arm or a `case` label.

```nz fragment output="big\n"
int x = 12;
string s = x switch {
    int n when n > 10 => "big",
    _ => "small",
};
Console.WriteLine(s);
```


## 6.11 Exhaustiveness

The compiler computes which values a `switch` covers, and the message names an example of a missing one. An arm that earlier arms cover is an error.

- In a `switch` expression, a missing value of a closed type (a union, `bool`, an optional, or a tuple of these) is an error. Of any other type it is a warning.
- In a `switch` statement without `default`, a missing value is an error over a union, `bool`, an optional of one of these or a tuple of them. Over any other type there is no message.
- After a null check (`if (s != null)`), null needs no arm.

On an enum, a `switch` expression without `_` warns, since an enum can hold values that have no name. A `switch` over a union that names every case needs no `_`.

```nz fragment error="already handled by an earlier arm"
int x = 3;
string s = x switch { > 0 => "positive", 1 => "one", _ => "other" };
```

~~~nz warning="this `switch` does not cover every value of `Color`"
package main;

enum Color { Red, Green, Blue }

void Main(string[] args) {
    Color c = Color.Green;
    string s = c switch { Color.Red => "r", Color.Green => "g" };
}
~~~

- A non-exhaustive `switch` expression is an error over a closed type and a warning over any other. An arm already covered is an error. String and floating-point constants never complete a `switch`, so such a `switch` needs `_`.

# 7. Index

| Construct | Section |
|---|---|
| Source files | 1.1 |
| Comments, documentation comments | 1.2 |
| Identifiers | 1.3 |
| Keywords | 1.4 |
| Integer literals | 1.5 |
| Real literals | 1.6 |
| Character literals | 1.7 |
| String literals | 1.8 |
| Verbatim string literals | 1.9 |
| Raw string literals | 1.10 |
| Interpolated strings | 1.11 |
| UTF-8 literals `u8` | 1.12 |
| `true`, `false`, `null` | 1.13 |
| Operators and punctuators | 1.14 |
| Precedence and associativity | 1.15 |
| Integer types | 2.1 |
| `nint`, `nuint` | 2.2 |
| `float`, `double` | 2.3 |
| `bool` | 2.4 |
| `char` | 2.5 |
| `string` | 2.6 |
| Optional types `T?` | 2.7 |
| Arrays | 2.8 |
| Spans | 2.9 |
| `Index` and `Range` | 2.10 |
| Tuples | 2.11 |
| Pointers | 2.12 |
| Default values | 2.14 |
| Conversions and casts | 2.15 |
| Checked arithmetic | 2.16 |
| Local variables and `var` | 3.1 |
| Definite assignment | 3.2 |
| Scope | 3.3 |
| `const` | 3.4 |
| Moves | 3.6 |
| Simple names, parentheses, `this` | 4.1 |
| Member access | 4.2 |
| Invocation | 4.3 |
| `ref`, `in`, `out` arguments | 4.4 |
| Named and default arguments | 4.5 |
| `params` | 4.6 |
| Element access, `^` | 4.7 |
| Ranges `..` | 4.8 |
| `new`, object initializers | 4.9 |
| Array creation | 4.10 |
| Collection expressions, spread | 4.11 |
| `?.`, `?[]` | 4.12 |
| `??`, `??=` | 4.13 |
| Checked unwrap `x!` | 4.14 |
| Arithmetic operators | 4.15 |
| Shift and bitwise operators | 4.16 |
| Comparison and equality | 4.17 |
| Logical operators | 4.18 |
| Increment and decrement | 4.19 |
| Assignment, compound assignment | 4.20 |
| Conditional `?:` | 4.21 |
| `is` | 4.22 |
| Cast expressions | 4.24 |
| `switch` expressions | 4.25 |
| `nameof` | 4.27 |
| `sizeof` | 4.29 |
| `default` | 4.30 |
| `checked`, `unchecked` expressions | 4.31 |
| `stackalloc` | 4.36 |
| Error propagation `?` | 4.37 |
| Blocks, empty statement | 5.1 |
| Declaration and expression statements | 5.2 |
| `if`, `else` | 5.3 |
| `switch` statement | 5.4 |
| `while` | 5.5 |
| `do ... while` | 5.6 |
| `for` | 5.7 |
| `foreach` | 5.8 |
| `break`, `continue`, labels | 5.9 |
| no `goto` | 5.10 |
| `return` | 5.11 |
| `using` | 5.12 |
| `fixed` | 5.14 |
| `defer` | 5.15 |
| `unsafe` | 5.16 |
| `checked`, `unchecked` blocks | 5.17 |
| Local functions | 5.18 |
| Deconstruction statement | 5.22 |
| Type and declaration patterns | 6.1 |
| Constant patterns | 6.2 |
| Relational patterns | 6.3 |
| `not`, `and`, `or` | 6.4 |
| Property patterns | 6.5 |
| Positional patterns | 6.6 |
| `var` pattern | 6.7 |
| Discard `_` | 6.8 |
| `when` guards | 6.10 |
| Exhaustiveness | 6.11 |

# Not available yet

These constructs are not available in NZ:

- `dynamic`
- `with` expressions
- Anonymous methods (`delegate (int x) { ... }`)
- `lock`
- `yield`
- List patterns

The compiler refuses them:

**`dynamic`**

~~~nz fragment error="unknown type `dynamic`"
dynamic o = 1;
~~~

`object` is the top type of class objects, without boxing, so `object o = 1;` is refused with a message that names `Box<T>` (see [24.2 Reflection](../24-reflection-and-meta-programming.md#242-reflection)).

**`as`** takes a class out of an `object` only (24.2); on any other value it is refused:

~~~nz error="`as` takes a class out of an `object`, not out of a value of type `A?`"
package main;

class A { public int X { get; set; } = 0; }

void Main(string[] args) {
    A? a = new A();
    A? b = a as A;
}
~~~

**`with` expressions**

~~~nz error="expected `;`"
package main;

[#Record]
struct P(int X, int Y);

void Main(string[] args) {
    P p = new P(1, 2);
    var q = p with { Y = 5 };
}
~~~

**Anonymous methods**

~~~nz fragment error="`delegate` is a reserved word and cannot be used as a name"
Func<int, int> f = delegate (int x) { return x; };
~~~

**Lambdas** are available; they are listed here because anonymous methods are not. Lambdas are written `x => e`, `(int x, int y) => { ... }`, `int (int x) => e` (an explicit result type, `void` included), `static x => e`, `move x => e` (the closure owns what it captures), and may be cast to a function type, `(Func<int, int>)(x => x + 1)`. The function types are `Func<..., R>` and `Action<...>` (called through a shared borrow), `FuncMut<..., R>` and `ActionMut<...>` (may change what they capture), and `FuncOnce<..., R>` and `ActionOnce<...>` (called once). A lambda that is kept (stored, returned, or passed to a function that keeps it) must be written `move`; see [Closures borrow or own what they capture](Ownership.md#closures-borrow-or-own-what-they-capture):

~~~nz fragment error="this lambda borrows `step` and is kept"
int step = 2;
mut List<Func<int, int>> handlers = [];
handlers.Add(x => x + step);
~~~

**`lock`**

~~~nz fragment error="`lock` is reserved and is not a statement"
lock (args) { }
~~~

**`yield`**

~~~nz error="`yield` is reserved"
package main;

import std.collections.List;

List<int> Numbers() {
    yield return 1;
}

void Main(string[] args) { }
~~~

**List patterns**

```nz fragment error="expected a pattern"
int[] a = [1, 2, 3];
bool b = a is [1, .., 3];
```

# Not supported

NZ does not support these constructs:

- Query expressions (LINQ)
- Anonymous types
