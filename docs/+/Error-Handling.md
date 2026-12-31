# Error Handling

This guide explains what NZ code does when something goes wrong, today. Read it to judge what is right and what is wrong. Every section describes what the compiler does now.

Every statement is checked by tests:

- Every `nz` block runs through the docs test (see [Compiler](Compiler.md)): a block with `output="..."` is built and run and must print exactly that; a block with `error="..."` must be refused with that message.
- A block that stops the program cannot be an `output` block, because the docs test wants exit code 0. These blocks carry `stderr="..."` (and sometimes `exit="..."` and `stdout="..."`). A second test builds and runs them and compares what the program printed on standard error, its exit code and its standard output with the text in the block.
- Three rows of the table in section 2 are marked with a dagger. They need a huge memory size, so no test runs them. They were run by hand.

## 1. Overview

NZ has two kinds of errors.

1. **Program errors** are bugs: an integer that overflows, a division by zero, an index outside an array, a failed `Assert`. Most of them raise an exception, and so does `throw`; a `try` with a `catch` can take it (section 8). One that nothing catches stops the program at once: it writes one line to standard error, `nz: <message>`, and exits with code 1. A few still stop the program even inside a `try`: `Abort`, a failed `Assert`, a borrow conflict of a `RefCell<T>`, a stack overflow and running out of memory (section 8).
2. **Failures the program can meet while it runs** (a missing file, text that is not a number) have one main channel: exceptions. A member that fails throws, and a `try` with a `catch` takes it (section 8). When the caller expects the failure and wants no exception, the member has a second form, `bool TryX(...)`: it does the same work and returns `false` instead of throwing, with its value, if it has one, in an `out` parameter (`bool File.TryReadAllText(path, out string text)`, section 5). The standard library offers these two forms only. `Result<T, E>` is an optional library type for a program's own functions: a value that holds either `Ok` with the value or `Err` with the error, read with `switch` or passed on with the `?` operator (section 4). It lives in the package `std.result`, and a file that uses it imports it.

A third thing looks like an error but is not one: a mistake the compiler can see. Using a `T?` without a check, assigning `null` to a `string`, or a constant that overflows is refused before the program runs:

```nz fragment error="possibly null"
string? s = args.Length > 5 ? "x" : null;
Console.WriteLine(s.Length);
```

~~~nz fragment error="cannot assign `null` to `string`"
string s = null;
~~~

~~~nz fragment error="constant expression overflows `int`"
int n = 2147483647 + 1;
~~~

## 2. Program errors that stop the program

The errors of this section stop the program when nothing catches them; section 8 says which ones a `catch` can take. When the program stops, standard output is flushed first, so what was printed before the stop is not lost. Then `nz: <message>` and a newline go to standard error, and the process exits with code 1. No cleanup runs: owned values are not dropped and `defer` statements do not run (section 6).

The message has one of two shapes:

- **A language error** has no exception name: `nz: integer overflow`. The language itself found the problem.
- **A standard library error** carries the name of the exception type and the exception's standard message: `nz: KeyNotFoundException: The given key 'x' was not present in the dictionary.` The text after `nz: ` is `<ExceptionName>: <message>`.

In the examples a value is read from `args.Length` (which is 0) so the compiler cannot compute the result itself and refuse it earlier.

### Errors of the language

| Error | Printed on standard error | Example | Exit code |
|---|---|---|---|
| Integer overflow in `+`, `-`, `*` or unary `-` | `nz: integer overflow` | `int n = big + args.Length + 1;` with `big` = 2147483647 | 1 |
| The smallest value divided by `-1` | `nz: integer overflow` | `m / d` with `m` = int.MinValue and `d` = -1 | 1 |
| Division or remainder by zero | `nz: division by zero` | `10 / z`, `10 % z` with `z` = 0 | 1 |
| A value that does not fit the target of a cast | ``nz: value does not fit in `byte` `` (names the target type) | `(byte)big` with `big` = 300 | 1 |
| A value that does not fit after `+=`, `++` and the like | ``nz: value does not fit in `byte` `` | `byte b = 250; b += 10;` | 1 |
| A real that is not a number or too big, cast to an integer | ``nz: value does not fit in `int` `` | `(int)(1.0 / z)` with `z` = 0 | 1 |
| A number cast into an enum outside the enum's underlying type | ``nz: value does not fit in `Level` `` (names the enum) | `(Level)n` with `n` = 300 and `enum Level : byte` | 1 |
| An array or list index outside the collection | `nz: index out of range` | `xs[3]` on an array of 3, `l[1]` on a list of 1 | 1 |
| A negative array length | `nz: negative array length` | `new int[n]` with `n` = -1 | 1 |
| `Value` of an optional that holds `null` | `nz: InvalidOperationException: Nullable object must have a value.` | `n.Value` on an `int?` that is `null` | 1 |
| `x!` of an optional that holds `null` | `nz: NullReferenceException: Object reference not set to an instance of an object.` | `s!.Length` on a `string?` that is `null` | 1 |
| A `switch` expression where no arm matches | `nz: SwitchExpressionException: Non-exhaustive switch expression failed to match its input.` | `x switch { 1 => "a", 2 => "b" }` with `x` = 3 | 1 |
| A `RefCell<T>` changed while it is borrowed | `nz: RefCell changed while it is borrowed` | adding to the list of a `RefCell<List<int>>` through `BorrowMut()` while a `foreach` walks it through `Borrow()` | 1 |
| Not enough memory (dagger) | `nz: out of memory` | `new long[2000000000]` on a machine that refuses 16 GB | 1 |
| A string longer than 2,147,483,647 bytes made by an operator (dagger) | `nz: string too long` | `s = s + s` 31 times | 1 |
| A string longer than 1,073,741,791 bytes made by a library member, or a list larger than memory allows (dagger) | `nz: out of memory: Insufficient memory to continue the execution of the program.` | `"ab".PadLeft(1073741800)` | 1 |
| Calls nested too deep (a stack overflow) | `nz: stack overflow` | a function that calls itself forever; on Linux and macOS (on Windows the process ends without the line) | 1 |
| `Abort(message)` | `nz: <message>` | section 3 | 1 |
| A failed `Assert(c, message)` | `nz: assertion failed: <message>` | section 3 | 1 |

Running out of memory is one of these stops, whatever runs out: a list that cannot grow, a string that cannot be built, an object that cannot be allocated. No `catch` takes it, and its line names no exception class: a stop is not an exception, so only what a `catch` can take has an exception class. The class `OutOfMemoryException` exists for one failure a program can expect and handle: `Alloc` of an [arena](../15-memory-management.md#1513-arenas-arena) past the limit given to `new Arena(limit)`, which throws it. A `catch (OutOfMemoryException)` around code that has no such `Alloc` (and no `throw` of its own) never runs, and the compiler says so with a warning:

~~~nz warning="this `catch` never runs: nothing in its `try` block raises `OutOfMemoryException`"
package main;

import std.io.Console;

void Main(string[] args) {
    try {
        string s = "ab".PadLeft(10 + args.Length);
        Console.WriteLine(s.Length);
    } catch (OutOfMemoryException e) {
        Console.WriteLine("no memory");
    }
}
~~~

The programs for the rows. First the arithmetic ones:

```nz fragment stderr="nz: integer overflow"
int big = 2147483647;
int n = big + args.Length + 1;
Console.WriteLine($"{n}");
```

```nz fragment stderr="nz: integer overflow"
int m = -2147483647 - 1 + args.Length;
int d = -1 - args.Length;
Console.WriteLine($"{m / d}");
```

```nz fragment stderr="nz: division by zero"
int z = args.Length;
Console.WriteLine($"{10 / z}");
```

```nz fragment stderr="nz: division by zero"
int z = args.Length;
Console.WriteLine($"{10 % z}");
```

Casts and narrowing:

~~~nz fragment stderr="nz: value does not fit in `byte`"
int big = 300 + args.Length;
byte b = (byte)big;
Console.WriteLine($"{b}");
~~~

~~~nz fragment stderr="nz: value does not fit in `byte`"
mut byte b = 250;
b += 10;
Console.WriteLine($"{b}");
~~~

~~~nz fragment stderr="nz: value does not fit in `int`"
double z = args.Length;
Console.WriteLine($"{1.0 / z}");
int n = (int)(1.0 / z);
~~~

~~~nz stderr="nz: value does not fit in `Level`"
package main;

import std.io.Console;

enum Level : byte { Low, High }

void Main(string[] args) {
    int n = 300 + args.Length;
    Level l = (Level)n;
    Console.WriteLine($"{l}");
}
~~~

Indexes and lengths. The stop comes after the first line was printed, and that line is not lost:

```nz fragment stderr="nz: index out of range" stdout="before\n"
int[] xs = new int[3];
Console.WriteLine("before");
Console.WriteLine($"{xs[3 + args.Length]}");
```

```nz fragment stderr="nz: index out of range"
mut var l = new List<int>();
l.Add(1);
Console.WriteLine($"{l[1 + args.Length]}");
```

```nz fragment stderr="nz: negative array length"
int n = -1 - args.Length;
int[] xs = new int[n];
Console.WriteLine($"{xs.Length}");
```

Optionals, `switch` and shared objects:

```nz fragment stderr="nz: InvalidOperationException: Nullable object must have a value."
int? n = args.Length > 5 ? 1 : null;
Console.WriteLine($"{n.Value}");
```

```nz fragment stderr="nz: NullReferenceException: Object reference not set to an instance of an object."
string? s = args.Length > 5 ? "x" : null;
Console.WriteLine($"{s!.Length}");
```

The compiler warns about a `switch` expression that does not cover every value of an `int`, and the program stops when it runs:

```nz fragment warning="does not cover every value" stderr="nz: SwitchExpressionException: Non-exhaustive switch expression failed to match its input."
int x = 3 + args.Length;
string s = x switch { 1 => "a", 2 => "b" };
Console.WriteLine(s);
```

```nz stderr="nz: RefCell changed while it is borrowed" stdout="1\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.RefCell;
import std.memory.Shared;

class Node {
    public RefCell<List<int>> Items { get; set; } = new RefCell<List<int>>(new List<int>());
}

void Main(string[] args) {
    var a = new Shared<Node>(new Node());
    var b = a;
    a.Items.BorrowMut().Add(1);
    foreach (var x in a.Items.Borrow()) {
        Console.WriteLine($"{x}");
        b.Items.BorrowMut().Add(2);
    }
}
```

The other `RefCell<T>` messages (`nz: RefCell borrowed for writing while it is borrowed for reading` and `nz: RefCell borrowed for reading while it is borrowed for writing`) are in [Ownership](Ownership.md#changing-a-value-through-a-read-only-path-cellt-and-refcellt).

### Errors of the standard library

A standard library member that fails throws an exception (section 8 says how a `catch` takes it). When nothing catches it, it stops the program with `nz: <ExceptionName>: <the exception's standard message>`. Messages that name a path name the full path. These rows were run:

| Call | Printed on standard error |
|---|---|
| `d["x"]` on a `Dictionary` without that key | `nz: KeyNotFoundException: The given key 'x' was not present in the dictionary.` |
| `d.Add("x", 2)` when `"x"` is there | `nz: ArgumentException: An item with the same key has already been added. Key: x` |
| `int.Parse("abc")` | `nz: FormatException: The input string 'abc' was not in a correct format.` |
| `int.Parse("99999999999")` | `nz: OverflowException: Value was either too large or too small for an Int32.` |
| `Math.Abs(int.MinValue)` | `nz: OverflowException: Negating the minimum value of a twos complement number is invalid.` |
| `"abc".Substring(5)` | `nz: ArgumentOutOfRangeException: startIndex cannot be larger than length of string. (Parameter 'startIndex')` |
| `list.RemoveAt(9)` on an empty list | `nz: ArgumentOutOfRangeException: Index was out of range. Must be non-negative and less than the size of the collection. (Parameter 'index')` |
| `"abc"[5]` | `nz: IndexOutOfRangeException: Index was outside the bounds of the array.` |
| `File.ReadAllText("/no-such-file-nz.txt")` | `nz: FileNotFoundException: Could not find file '/no-such-file-nz.txt'.` |

Notice that the index of an array or list stops with the language's own `nz: index out of range`, and the index of a string with `IndexOutOfRangeException`.

```nz stderr="nz: KeyNotFoundException: The given key 'x' was not present in the dictionary."
package main;

import std.io.Console;
import std.collections.Dictionary;

void Main(string[] args) {
    var d = new Dictionary<string, int>();
    Console.WriteLine($"{d["x"]}");
}
```

```nz stderr="nz: ArgumentException: An item with the same key has already been added. Key: x"
package main;

import std.collections.Dictionary;

void Main(string[] args) {
    mut var d = new Dictionary<string, int>();
    d.Add("x", 1);
    d.Add("x", 2);
}
```

```nz fragment stderr="nz: FormatException: The input string 'abc' was not in a correct format."
Console.WriteLine($"{int.Parse("abc")}");
```

```nz fragment stderr="nz: OverflowException: Value was either too large or too small for an Int32."
Console.WriteLine($"{int.Parse("99999999999")}");
```

```nz fragment stderr="nz: ArgumentOutOfRangeException: startIndex cannot be larger than length of string. (Parameter 'startIndex')"
string s = "abc";
Console.WriteLine(s.Substring(5 + args.Length));
```

```nz fragment stderr="nz: ArgumentOutOfRangeException: Index was out of range. Must be non-negative and less than the size of the collection. (Parameter 'index')"
mut var l = new List<int>();
l.RemoveAt(9);
```

```nz fragment stderr="nz: IndexOutOfRangeException: Index was outside the bounds of the array."
string s = "abc";
Console.WriteLine($"{s[5 + args.Length]}");
```

A stack overflow is no exception: the `catch` below never runs, and what the program printed before is written out. A program that needs a deeper stack asks for one with `StackSize` in `Package.nz` or `--stack-size` (see Appendix B of the guide).

```nz stderr="nz: stack overflow" stdout="start\n"
package main;

import std.io.Console;

int Down(int n) => Down(n + 1) + 1;

void Main(string[] args) {
    Console.WriteLine("start");
    try {
        Console.WriteLine(Down(0));
    } catch (Exception e) {
        Console.WriteLine("never");
    }
}
```

```nz stderr="nz: FileNotFoundException: Could not find file '/no-such-file-nz.txt'."
package main;

import std.io.File;

void Main(string[] args) {
    string text = File.ReadAllText("/no-such-file-nz.txt");
}
```

```nz stderr="nz: OverflowException: Negating the minimum value of a twos complement number is invalid."
package main;

import std.io.Console;
import std.Math;

void Main(string[] args) {
    int m = -2147483647 - 1 + args.Length;
    Console.WriteLine($"{Math.Abs(m)}");
}
```

### Arithmetic is checked, `unchecked` turns it off

Arithmetic and casts are checked unless the code is written inside `unchecked`:

```nz output="44 -2147483648\n"
package main;

import std.io.Console;

void Main(string[] args) {
    int big = 300 + args.Length;
    byte b = unchecked((byte)big);
    int a = 2147483647 + args.Length;
    int c = unchecked(a + 1);
    Console.WriteLine($"{b} {c}");
}
```

`checked(...)` is accepted too and means the default, so `checked(a + 1)` with `a` = 2147483647 stops with `nz: integer overflow`.

Real numbers never stop on division by zero. `1.0 / z` with `z` = 0.0 is `Infinity` (the cast of that to `int` is the stop in the table).

### What `Main` can return

`Main` returns `void`, `int`, `async Task` or `async Task<int>`. A program that returns from `void Main` or `async Task Main` exits with 0. `int Main` and `async Task<int> Main` exit with the number they return. Any other return type is refused. `Environment.Exit(code)` ends the program at once with `code`, flushing standard output, and like `Abort` it runs no cleanup.

```nz stderr="" exit="3" stdout="exiting 3\n"
package main;

import std.io.Console;

int Main(string[] args) {
    Console.WriteLine("exiting 3");
    return 3;
}
```

```nz stderr="" exit="4"
package main;

import std.Environment;

void Main(string[] args) {
    Environment.Exit(4);
}
```

~~~nz error="entry point `Main` must be"
package main;

import std.result.{Result, Ok};

Result<int, string> Main(string[] args) {
    return new Ok<int>(1);
}
~~~

A program error is never returned from `Main`: the exit code of a stop is always 1. Use `int Main` for any other exit code.

## 3. Abort and Assert

`Abort` and `Assert` are built-in functions. They need no `import`.

- `Abort(message)` stops the program with `nz: <message>`.
- `Assert(condition, message)` does nothing when the condition is true. When it is false it stops the program with `nz: assertion failed: <message>`.

Both exit with code 1. The message of `Assert` is evaluated only when the condition is false. Use `Assert` for a promise that must hold (a bug if it does not) and `Abort` when the program reaches a place it must never reach. For a failure the caller could handle, return a `Result` (section 4).

```nz stderr="nz: stop here" stdout="start\n"
package main;

import std.io.Console;

void Main(string[] args) {
    Console.WriteLine("start");
    Abort("stop here");
}
```

```nz stderr="nz: assertion failed: need more arguments"
package main;

void Main(string[] args) {
    Assert(args.Length > 5, "need more arguments");
}
```

`Abort` never returns, so a function that returns a value may end with `Abort(...)` and have no `return`. `Abort` and `Assert` are calls with no value, so `var x = Abort("m");` is an error. The guide (section [6.1](../06-exceptions-and-error-handling.md#61-creating-errors)) lists the current limits of how the compiler treats code after `Abort`.

## 4. Result, Ok, Err and the `?` operator

`Result<T, E>` is a library type a program may use for its own functions: it holds either `Ok<T>` with the value or `Err<E>` with the error. The standard library does not use it (it throws, or offers a `Try` form, sections 5 and 8). `Result`, `Ok` and `Err` are declared in NZ code in the package `std.result`, so a file imports them, by name (`import std.result.{Result, Ok, Err};`) or with `import std.result.*;`:

```nz-api
public union Result<T, E>(Ok<T>, Err<E>);
[#Record]
public struct Ok<T>(T Value);
[#Record]
public struct Err<E>(E Error);
```

`E` can be any type: a `string`, a number, a struct, a class of your own. `new Ok<int>(1)` and `new Err<string>("text")` convert to `Result<int, string>` where one is expected, for example in a `return`. Read a result with `switch`, as with any union (the `switch` statement and the `switch` expression):

~~~nz output="value 1\nerror: cannot read `two`\n2\n"
package main;

import std.io.Console;
import std.collections.List;
import std.result.{Result, Ok, Err};

Result<int, string> Parse(string s) {
    if (s == "one") {
        return new Ok<int>(1);
    }
    return new Err<string>($"cannot read `{s}`");
}

void Main(string[] args) {
    mut var inputs = new List<string>();
    inputs.Add("one");
    inputs.Add("two");
    foreach (var s in inputs) {
        switch (Parse(s)) {
            case Ok<int> ok:
                Console.WriteLine($"value {ok.Value}");
                break;
            case Err<string> err:
                Console.WriteLine($"error: {err.Error}");
                break;
        }
    }
    string text = Parse("one") switch {
        Ok<int> ok => $"{ok.Value + 1}",
        Err<string> err => err.Error,
    };
    Console.WriteLine(text);
}
~~~

A file that names `Result`, `Ok` or `Err` without importing them is refused, and the message names the import:

~~~nz error="unknown type `Result`"
package main;

Result<int, string> Half(int n) {
    return n % 2 == 0 ? n / 2 : -1;
}

void Main() {
}
~~~

A `switch` that forgets a case is an error. A `Result` is an ordinary value: it is not a stop and nothing forces you to look at it. A discarded `Result` is dropped at the end of its statement (section 6).

### Passing an error on with `?`

Writing `?` after an expression means: if this is an error, leave the function with that error now. On a `Result<T, E>`, `?` gives the `Ok` value, or makes the enclosing function return the `Err`. On a `T?`, `?` gives the value, or makes the function return `null`. On a `T?` it is not an error channel: `null` means "no value", and `?` passes the absence on, so it needs no import.

```nz output="digits 1234\nbad character at 2 in 12x4\n"
package main;

import std.io.Console;
import std.result.{Result, Ok, Err};

class ParseError {
    public string Text { get; set; } = "";
    public int Position { get; set; }
}

Result<int, ParseError> ParseDigit(string text, int position) {
    char c = text.CharAt(position);
    if (c < '0' || c > '9') {
        mut var e = new ParseError();
        e.Text = text;
        e.Position = position;
        return new Err<ParseError>(e);
    }
    return new Ok<int>((int)c - (int)'0');
}

Result<int, ParseError> Number(string text) {
    mut int number = 0;
    for (int i = 0; i < text.Length; i++) {
        int digit = ParseDigit(text, i)?;
        number = number * 10 + digit;
    }
    return new Ok<int>(number);
}

string Show(Result<int, ParseError> r) => r switch {
    Ok<int> ok => $"digits {ok.Value}",
    Err<ParseError> e => $"bad character at {e.Error.Position} in {e.Error.Text}",
};

void Main(string[] args) {
    Console.WriteLine(Show(Number("1234")));
    Console.WriteLine(Show(Number("12x4")));
}
```

`?` on an optional works the same way, and on a `string?` too. The function must return an optional:

```nz output="2 -1 -1\n3 -1\n"
package main;

import std.io.Console;

int? Half(int n) {
    if (n % 2 != 0) {
        return null;
    }
    return n / 2;
}

int? Quarter(int n) {
    int h = Half(n)?;
    int q = Half(h)?;
    return q;
}

string? Name(int id) {
    if (id == 1) {
        return "one";
    }
    return null;
}

int? NameLength(int id) {
    string s = Name(id)?;
    return s.Length;
}

void Main(string[] args) {
    Console.WriteLine($"{Quarter(8) ?? -1} {Quarter(6) ?? -1} {Quarter(3) ?? -1}");
    Console.WriteLine($"{NameLength(1) ?? -1} {NameLength(2) ?? -1}");
}
```

### `?` as a statement and in loops

`?` may be a whole statement. `Check()?;` runs the call, leaves the function if it is an error, and throws the `Ok` value away. This suits a `Result<bool, E>` whose `Ok` value carries nothing. In a loop, the error leaves the function, not just the loop:

```nz output="valid 3\ninvalid: negative\n"
package main;

import std.io.Console;
import std.result.{Result, Ok, Err};

Result<bool, string> Check(int n) {
    if (n < 0) {
        return new Err<string>("negative");
    }
    return new Ok<bool>(true);
}

Result<int, string> Validate(int[] values) {
    foreach (var v in values) {
        Check(v)?;
    }
    return new Ok<int>(values.Length);
}

string Show(Result<int, string> r) => r switch {
    Ok<int> ok => $"valid {ok.Value}",
    Err<string> e => $"invalid: {e.Error}",
};

void Main(string[] args) {
    Console.WriteLine(Show(Validate(new int[] { 1, 2, 3 })));
    Console.WriteLine(Show(Validate(new int[] { 1, -2, 3 })));
}
```

Only `?` can be a statement this way. `Check();` alone keeps its `Result` as a discarded value and does not look at it.

### What `?` accepts, and its limits

- **The operand** is a `Result<T, E>` (the built-in one) or a `T?` (an optional: `int?`, `string?`, an optional object, and so on). Anything else is an error.
- **The function** that holds the `?` must return a matching type. For a `Result<T, E>` operand, the function returns a `Result` whose error type is exactly `E`; the success types may differ. There is no conversion between error types. For a `T?` operand, the function returns an optional (any `U?`). A `Result` operand in a function that returns an optional, or the other way round, is an error.
- **`Main` cannot use `?`**, because `Main` returns neither a `Result` nor an optional.
- **`?` cannot stand inside a `defer`**, nor in a field, constant or static initializer.
- **`?` can stand anywhere an expression can**: in an argument, a condition, an arm of `?:`, `??`, `&&`, `||` or `switch`, in an interpolation hole and in a loop header. In a local function it leaves that local function.
- **Reading `?` next to the conditional operator.** After an expression, a `?` followed by a token that can start an expression is the conditional operator `c ? a : b`. So `f()? - 1` is a conditional (and an error without its `:`). Write `(f()?) - 1` to pass the error on and then subtract.
- **`x?` does not make `x` non-null afterwards.**

Each limit is checked:

~~~nz error="`?` on a `Result` needs the function to return a `Result`"
package main;

import std.result.{Result, Ok};

Result<int, string> F() {
    return new Ok<int>(1);
}

void Main(string[] args) {
    int n = F()?;
}
~~~

~~~nz error="`?` cannot be used inside `defer`"
package main;

import std.result.{Result, Ok};

Result<int, string> F() {
    return new Ok<int>(1);
}

Result<int, string> G() {
    defer F()?;
    return new Ok<int>(1);
}

void Main(string[] args) {
}
~~~

~~~nz error="`?` on a `Result` needs the function to return a `Result`"
package main;

import std.result.{Result, Ok};

Result<int, string> F() {
    return new Ok<int>(1);
}

int? G() {
    int n = F()?;
    return n;
}

void Main(string[] args) {
}
~~~

~~~nz error="`?` needs a `Result` or an optional value"
package main;

void G() {
    int n = 5;
    int m = n?;
}

void Main(string[] args) {
}
~~~

~~~nz error="the error type `int` of this `?` differs from `string`"
package main;

import std.result.{Result, Ok, Err};

Result<int, int> Code() {
    return new Err<int>(1);
}

Result<int, string> Run() {
    int n = Code()?;
    return new Ok<int>(n);
}

void Main(string[] args) {
}
~~~

```nz error="(f()?)"
package main;

import std.result.{Result, Ok};

Result<int, string> Get() {
    return new Ok<int>(3);
}

Result<int, string> Less() {
    int n = Get()? - 1;
    return new Ok<int>(n);
}

void Main(string[] args) {
}
```

## 5. The `Try` forms with `out`

The members of the standard library throw an exception when they fail (section 8). Many also have a `Try` form that does the same work and returns `false` instead of throwing. A member that reads a value takes the same arguments and gives the value in an `out` parameter; a member that writes or deletes takes the same arguments and gives nothing else:

| Member | Same work as |
|---|---|
| `bool File.TryReadAllText(path, out string text)` | `File.ReadAllText` |
| `bool File.TryReadAllLines(path, out string[] lines)` | `File.ReadAllLines` |
| `bool File.TryReadAllBytes(path, out byte[] bytes)` | `File.ReadAllBytes` |
| `bool Directory.TryGetFiles(path, out string[] files)`, `(path, searchPattern, out files)` | `Directory.GetFiles` |
| `bool File.TryWriteAllText(path, contents)`, `File.TryAppendAllText(path, contents)` | `File.WriteAllText`, `File.AppendAllText` |
| `bool File.TryWriteAllBytes(path, bytes)` | `File.WriteAllBytes` |
| `bool File.TryDelete(path)` | `File.Delete` |
| `bool Directory.TryCreateDirectory(path)` | `Directory.CreateDirectory` |
| `bool Directory.TryDelete(path)`, `(path, recursive)` | `Directory.Delete` |
| `bool Process.TryStart()` | `Process.Start` |
| `bool DateTime.TryParse(text, out DateTime value)` | `DateTime.Parse` |
| `bool int.TryParse(text, out int value)`, and the same for every number type | `int.Parse` |
| `bool Regex.TryCreate(pattern, options, out Regex? regex)` | `new Regex(pattern, options)` |
| `bool ArgumentParser.TryParse(in args, out ParsedArguments? parsed, out string error)` | `ArgumentParser.Parse` |
| `bool d.TryGetValue(key, out V value)` | `d[key]` |
| `bool stack.TryPop(out T item)`, `stack.TryPeek(out T item)` | `stack.Pop()`, `stack.Peek()` |
| `bool queue.TryDequeue(out T item)`, `queue.TryPeek(out T item)` | `queue.Dequeue()`, `queue.Peek()` |
| `bool T.TryFromJson(json, out T? value)` (a type with `[#Json]`) | `T.FromJson(json)` |

When a `Try` form returns `false`, its `out` value is empty (zero, an empty string or array, or `null`), never undefined, so it is safe to drop. A collection's `Try` members therefore need an element or value type that has such a value: for a class, use an optional type (`Queue<Job?>`). The failure itself is not kept: a program that needs to know why catches the exception of the throwing member instead.

The `Try` members that returned `Result<T, IOError>` were removed, and with them `IOError` and `IOErrorKind`: the library reports failures by exceptions and the `Try` forms only. A call written in the old form is refused with a message that names the form to write:

~~~nz error="`File.TryReadAllText(path)` returned a `Result` and was removed"
package main;

import std.io.File;

void Main() {
    var r = File.TryReadAllText("notes.txt");
}
~~~

A function of your own can still return a `Result` and pass it on with `?`:

```nz output="no such file\nok 5\n"
package main;

import std.io.Console;
import std.io.File;
import std.result.{Result, Ok, Err};

Result<int, string> Count(string path) {
    if (!File.TryReadAllText(path, out string text)) {
        return new Err<string>("no such file");
    }
    return new Ok<int>(text.Length);
}

Result<int, string> RoundTrip() {
    File.WriteAllText("nz-error-guide-tmp.txt", "hello");
    int n = Count("nz-error-guide-tmp.txt")?;
    File.Delete("nz-error-guide-tmp.txt");
    return new Ok<int>(n);
}

string Describe(Result<int, string> r) => r switch {
    Ok<int> ok => $"ok {ok.Value}",
    Err<string> e => e.Error,
};

void Main(string[] args) {
    Console.WriteLine(Describe(Count("no-such-file-nz-guide.txt")));
    Console.WriteLine(Describe(RoundTrip()));
}
```

## 6. How errors interact with ownership

NZ frees memory by ownership: a value is dropped when its owner leaves scope. Errors keep this rule in the two cases:

- **A `?` that finds an error leaves the function exactly as `return` would.** Every local variable that owns something and every `defer` of every open scope is dropped or run, innermost scope first, and so is what the half-built statement holds. Nothing leaks. The details are in [Ownership: `?` leaves the function like `return`](Ownership.md#-leaves-the-function-like-return).
- **A `finally` block runs on every way out of its `try` block**: the end of the block, `return`, `break`, `continue` and `?`. See "`try` and `finally`" below.
- **A stop does not clean up.** `Abort`, a failed `Assert` and every runtime error end the process on the spot. Owned values are not dropped, `defer` statements do not run, and the `NZ_ALLOC_REPORT=1` report of live objects is not printed. The operating system takes the memory back when the process ends.

The first program fails in the middle of a loop, and the count of live objects is back to what it was:

```nz output="sum 10\nbad character at 2 in 12x4\nlive objects: 0\n"
package main;

import std.io.Console;
import std.collections.List;
import std.diag.Diag;
import std.result.{Result, Ok, Err};

class Reading {
    public int Value { get; set; }
}

class ParseError {
    public string Text { get; set; } = "";
    public int Position { get; set; }
}

Result<int, ParseError> ParseDigit(string text, int position) {
    char c = text.CharAt(position);
    if (c < '0' || c > '9') {
        mut var e = new ParseError();
        e.Text = text;
        e.Position = position;
        return new Err<ParseError>(e);
    }
    return new Ok<int>((int)c - (int)'0');
}

Result<int, ParseError> SumDigits(string text) {
    mut var seen = new List<Reading>();
    mut int total = 0;
    for (int i = 0; i < text.Length; i++) {
        mut var r = new Reading();
        r.Value = ParseDigit(text, i)?;
        total += r.Value;
        seen.Add(r);
    }
    return new Ok<int>(total);
}

string Show(Result<int, ParseError> r) => r switch {
    Ok<int> ok => $"sum {ok.Value}",
    Err<ParseError> e => $"bad character at {e.Error.Position} in {e.Error.Text}",
};

void Main(string[] args) {
    long start = Diag.LiveObjects();
    Console.WriteLine(Show(SumDigits("1234")));
    Console.WriteLine(Show(SumDigits("12x4")));
    Console.WriteLine($"live objects: {Diag.LiveObjects() - start}");
}
```

In `SumDigits("12x4")` the list `seen` holds two `Reading` objects, and the third, `r`, was just made, when `?` leaves. All three are freed, and so is the list.

The error value is moved out, not copied: the `ParseError` made by `ParseDigit` is the same object the caller reads in `Show`, and it is freed when the caller's `Result` is.

A `Result` you do not look at is also dropped. The `Ok` payload or the `Err` payload is freed at the end of the statement:

```nz output="live objects: 0\n"
package main;

import std.io.Console;
import std.diag.Diag;
import std.result.{Result, Ok, Err};

class Box {
    int n = 1;
}

Result<Box, string> Make(bool ok) {
    if (ok) {
        return new Ok<Box>(new Box());
    }
    return new Err<string>("no");
}

void Main(string[] args) {
    long start = Diag.LiveObjects();
    Make(true);
    Make(false);
    Console.WriteLine($"live objects: {Diag.LiveObjects() - start}");
}
```

The second program shows the other side. After a stop, `defer` does not run and the object is not dropped:

```nz stderr="nz: stopping" stdout=""
package main;

import std.io.Console;

class Box {
    int n = 1;
}

void Main(string[] args) {
    Box b = new Box();
    defer Console.WriteLine("deferred");
    Abort("stopping");
}
```

Nothing named `deferred` is printed.

### `try` and `finally`

`try { ... } finally { ... }` works. The `finally` block runs after the `try` block on every way out of it: when the block ends, and at a `return`, `break`, `continue` or `?` inside it. The `defer` statements and drops of the scopes inside the `try` block run first, then the `finally` block, then those of the scopes outside it: one reverse order, as `defer` has.

```nz output="work\nnot found\ncleanup\n-1\n"
package main;
import std.io.Console;

int Find(string key) {
    try {
        Console.WriteLine("work");
        if (key != "a") {
            Console.WriteLine("not found");
            return -1;
        }
        return 1;
    } finally {
        Console.WriteLine("cleanup");
    }
}

void Main(string[] args) {
    Console.WriteLine(Find("b"));
}
```

A `return` computes its value before the `finally` block runs, so the `finally` block cannot change what is returned:

```nz output="finally sets 2\n1\n"
package main;
import std.io.Console;

int Value() {
    mut int x = 1;
    try {
        return x;
    } finally {
        x = 2;
        Console.WriteLine($"finally sets {x}");
    }
}

void Main(string[] args) {
    Console.WriteLine(Value());
}
```

Control cannot leave a `finally` block: `return`, `?`, and a `break` or `continue` to a loop outside it are errors. Loops and `break` inside it are fine.

~~~nz fragment error="control cannot leave a `finally` block"
try {
    Console.WriteLine("a");
} finally {
    return;
}
~~~

The compiler follows the paths that reach a `finally` block: the end of the `try` block, each `return`, `break` and `continue` that leaves it, and each call or check inside it that may throw. A value moved on one of them is moved in the `finally` block on that path. Here `Keep` cannot throw, so the only path gives `b` a new value first:

```nz output="0\n"
package main;
import std.io.Console;

class Box { public int N { get; set; } }
void Keep(Box b) { }

void Main(string[] args) {
    mut var b = new Box();
    try {
        Keep(b);
        b = new Box();
    } finally {
        Console.WriteLine(b.N);
    }
}
```

An error inside the `try` block that no `catch` of it takes is still a stop: the program ends at once, and the `finally` block does not run. When a `catch` takes the exception, the `finally` block runs after the `catch` block (section 8).

## 7. Notes

| Topic | NZ |
|---|---|
| A failed `int.Parse` | throws `FormatException` with the message shown in section 2 |
| Missing dictionary key | throws `KeyNotFoundException` with the message shown in section 2 |
| `Nullable<T>.Value` of `null` | throws `InvalidOperationException: Nullable object must have a value.` |
| `x!` of `null` | throws `NullReferenceException: Object reference not set to an instance of an object.` |
| Division of reals by zero | `Infinity` or `NaN` |
| `switch` expression with no matching arm | throws `SwitchExpressionException` |
| `unchecked(...)` | wraps around |
| Exit code of `Main` | `int Main` and `async Task<int> Main` return the process exit code; `void Main` and `async Task Main` give 0 |
| Constant that overflows, constant divided by zero | a compile-time error |
| `try`, `catch`, `finally`, `throw` | all work (sections 6 and 8); a `catch` takes what `throw`, the run-time checks and the standard library members raise, except a failed `Assert` (section 8) |
| `Exception` and its classes | `Exception` and the classes derived from it exist; a program throws and catches them, and declares its own (section 8) |
| An uncaught error | prints one line, `nz: <message>` or `nz: <ExceptionName>: <message>`, and exits with 1 |
| Cleanup when an error ends the program | no cleanup: no drop, no `defer` (section 6) |
| Integer overflow | throws `OverflowException` unless `unchecked` |
| A cast to a narrower integer | throws `OverflowException` when the value does not fit, unless `unchecked` |
| Division by zero of integers | `nz: division by zero` |
| Index outside an array | `nz: index out of range` |
| Index outside a `List<T>` | `nz: index out of range` |
| `null` | no `null` in a non-optional type: `string s = null;` is an error; `T?` is an optional that the compiler makes you check before use |
| Using a null reference | cannot happen for a non-optional; an unchecked `T?` is refused when compiling (only `Nullable` `.Value` can stop, as above) |
| No-throw form of a failing call | `bool File.TryReadAllText(path, out string text)` and the other `Try` forms (section 5) |
| `File.ReadAllText` of a missing file | throws `FileNotFoundException` (sections 2 and 8) |
| `?` operator | `x?` leaves the function with the error |
| `int.TryParse(s, out int n)` | returns whether `s` is a number; `n` is the number, or 0 when it is not (the same for every number type) |
| Checking a promise | `Assert` is built in and always on; `Abort` stops the program with a message |
| `Main` with another return type | `Main` is `void`, `int`, `async Task` or `async Task<int>`; a `Result` cannot be returned |

```nz fragment
throw new Exception("x");
```

~~~nz fragment error="cannot assign `null` to `Exception`"
Exception e = null;
~~~

## 8. Exceptions

`throw` raises an exception: an object of the class `Exception` or of a class derived from it (`ArgumentException`, `InvalidOperationException`, `IOException` and the others, or one the program declares). `try` with `catch` takes it, `catch (E e) when (...)` takes it only when the condition holds, and `finally` runs after the `try` block and after a `catch` block. An exception that nothing catches stops the program with `nz: <ExceptionName>: <message>` and exit code 1, and the `finally` blocks on the way do not run.

```nz output="caught: count is negative\ndone\n"
package main;

import std.io.Console;

public class CountException : Exception {
    public CountException(string message) : base(message) { }
}

void Check(int count) {
    if (count < 0) {
        throw new CountException("count is negative");
    }
}

void Main(string[] args) {
    try {
        Check(-1);
    } catch (CountException e) {
        Console.WriteLine("caught: " + e.Message);
    } finally {
        Console.WriteLine("done");
    }
}
```

**What a `catch` can take.** Besides `throw`, these program errors raise an exception a `catch` takes, with the message section 2 shows:

| Error | Exception |
|---|---|
| integer overflow, and a checked conversion that does not fit | `OverflowException` |
| integer division or remainder by zero | `DivideByZeroException` |
| an index outside an array or a `List<T>` | `IndexOutOfRangeException` |
| `.Value` of an optional that holds `null` | `InvalidOperationException` |
| `x!` of an optional that holds `null` | `NullReferenceException` |
| a `switch` expression where no arm matches | `SwitchExpressionException` |
| `int.Parse` of text that is no number | `FormatException` |
| `File.ReadAllText` of a missing file | `FileNotFoundException` (a missing folder: `DirectoryNotFoundException`) |
| another member of `File`, `Directory` or `Process` that fails | `IOException`, `UnauthorizedAccessException`, `ArgumentException`, `InvalidOperationException` (chapter 22 of the guide) |
| `DateTime.Parse` of text that is no date | `FormatException` |
| `Substring`, `IndexOf`, `PadLeft`, `PadRight` with a position or length outside the string or inside a character, `s[a..b]`, `^n` and `CharAt` | `ArgumentOutOfRangeException`; `s[i]` and `CharAt` outside the string: `IndexOutOfRangeException` |
| a `StringComparison` that NZ does not support, `Replace("", ...)` | `NotSupportedException`, `ArgumentException` |
| `d[key]` of a missing key; `d.Add(key, value)` of a key that is there | `KeyNotFoundException`; `ArgumentException` |
| `List<T>.RemoveAt` or `Insert` outside the list; a negative capacity | `ArgumentOutOfRangeException` |
| `Pop` or `Peek` of an empty `Stack<T>`, `Dequeue` or `Peek` of an empty `Queue<T>` | `InvalidOperationException` |
| `Math.Abs(int.MinValue)`, `Math.Clamp` with `min > max`, `Math.Sign(NaN)`, `Math.Round(x, 20)` | `OverflowException`, `ArgumentException`, `ArithmeticException`, `ArgumentOutOfRangeException` |
| `Encoding.UTF8.GetString` and `BitConverter` outside the bytes | `ArgumentOutOfRangeException`, `ArgumentException` |
| `new T[n]` with a negative `n` | `OverflowException` |

```nz output="overflow: integer overflow\nindex: index out of range\nvalue: Nullable object must have a value.\nparse: The input string 'x' was not in a correct format.\n"
package main;

import std.io.Console;

void Main(string[] args) {
    mut int big = int.MaxValue;
    try {
        big = big + 1;
    } catch (OverflowException e) {
        Console.WriteLine("overflow: " + e.Message);
    }
    int[] numbers = [1, 2];
    int at = args.Length + 5;
    try {
        Console.WriteLine(numbers[at]);
    } catch (IndexOutOfRangeException e) {
        Console.WriteLine("index: " + e.Message);
    }
    int? none = null;
    try {
        Console.WriteLine(none.Value);
    } catch (InvalidOperationException e) {
        Console.WriteLine("value: " + e.Message);
    }
    try {
        Console.WriteLine(int.Parse("x"));
    } catch (Exception e) {
        Console.WriteLine("parse: " + e.Message);
    }
}
```

```nz output="ArgumentOutOfRangeException: startIndex cannot be larger than length of string. (Parameter 'startIndex')\nKeyNotFoundException: The given key 'x' was not present in the dictionary.\nInvalidOperationException: Stack empty.\n"
package main;

import std.io.Console;
import std.collections.Dictionary;
import std.collections.Stack;

void Main(string[] args) {
    string s = "abc";
    try {
        Console.WriteLine(s.Substring(5));
    } catch (ArgumentException e) {
        Console.WriteLine($"{e.ClassName()}: {e.Message}");
    }
    var d = new Dictionary<string, int>();
    try {
        Console.WriteLine(d["x"]);
    } catch (Exception e) {
        Console.WriteLine($"{e.ClassName()}: {e.Message}");
    }
    mut var stack = new Stack<int>();
    try {
        Console.WriteLine(stack.Pop());
    } catch (InvalidOperationException e) {
        Console.WriteLine($"{e.ClassName()}: {e.Message}");
    }
}
```

**What still stops the program.** A stop is not an exception: it has no exception class, and its line names none (`nz: assertion failed: ...`, `nz: out of memory: ...`). An exception class names only what a `catch` can take. A failed `Assert` and `Abort` stop the program as section 3 shows, even inside a `try`: no `catch` sees them, and a `catch` around them is accepted. There is no `AssertionException` to catch. It takes the exceptions the rest of the `try` block raises. A borrow conflict of a `RefCell<T>`, a stack overflow and running out of memory stop the program in the same way. Every other run-time check raises an exception a `catch` takes, also a negative integer made an `Index` (`Index i = n;`, an assignment, a `foreach` variable, an argument) and `a?[i]` outside the array or list:

```nz output="ArgumentOutOfRangeException: Non-negative number required. (Parameter 'value')\nIndexOutOfRangeException\n"
package main;

import std.io.Console;
import std.collections.List;

void Main(string[] args) {
    int n = args.Length - 1;
    try {
        Index i = n;
        Console.WriteLine($"{i}");
    } catch (ArgumentOutOfRangeException e) {
        Console.WriteLine($"{e.ClassName()}: {e.Message}");
    }
    List<int>? list = new List<int>();
    try {
        Console.WriteLine(list?[3] ?? -1);
    } catch (IndexOutOfRangeException e) {
        Console.WriteLine(e.ClassName());
    }
}
```

A program can also check first, or use a no-throw form: `d.TryGetValue(k, out V v)`, `int.TryParse(s, out int n)`, and the other `Try` forms with `out` (section 5).

```nz output="missing\n"
package main;

import std.io.Console;
import std.io.File;

void Main(string[] args) {
    if (File.TryReadAllText("/no-such-file-nz.txt", out string text)) {
        Console.WriteLine(text);
    } else {
        Console.WriteLine("missing");
    }
}
```
