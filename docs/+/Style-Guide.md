# Style Guide

A style guide is a set of choices that a language leaves open: how to name things, how to lay out code, where to write comments, and which of several correct forms to prefer. Code that follows one style reads the same whoever wrote it, so a reader spends attention on what the code does and not on how it is spelled. This page gives the style of NZ code: the style of this guide, of the examples of the compiler and of the standard library.

Some choices are not left open. The casing of each kind of name is a rule, and `nzc fmt` sets the whole layout (see [Compiler](Compiler.md)). Those parts are rules the tools apply; this page explains them and adds the choices the tools leave to the writer. Every example on this page is formatted by `nzc fmt` and accepted by `nzc check`.

## 1. Names

A name tells the reader what a thing is. NZ sets who can see a declaration by keyword, not by the name: `public` lets any code name it, `private` keeps it inside its type, and with no keyword a member is private and a top-level declaration is visible inside its package (see [20.3](../20-module-system-and-visibility.md#203-access-modifiers)). The case of a name follows its kind, and the compiler checks it:

| What | Form | Examples |
|---|---|---|
| Types: classes, structs, interfaces, enums, unions, records, delegates, aliases | PascalCase | `Counter`, `HttpRequest` |
| Interfaces | `I` and PascalCase | `IShape`, `ISource` |
| Type parameters | `T`, or `T` and a word | `T`, `TKey`, `TValue` |
| Enum members | PascalCase | `Color.Red` |
| Functions, methods and properties, public or not | PascalCase | `Add`, `Count`, `ReadAll` |
| Constants | PascalCase | `Max`, `DefaultPort` |
| Events, local functions | PascalCase | `Changed`, `Twice` |
| Fields and statics | camelCase | `count`, `lineCount` |
| Local variables and parameters | camelCase | `total`, `lineCount` |
| Packages | lowercase words | `package app.net;` |
| Files | lowercase words with `_`, `.nz` | `http_client.nz` |

The compiler checks the case of every name but packages and files, and each refusal names the spelling to write (see [20.3](../20-module-system-and-visibility.md#203-access-modifiers)). The case sets no access: that is `public` or `private`.

- A field of a class is data of its type, never read from outside: a public property shows it (`public int Count => count;`). So a field and its property never clash.
- A name is a word or a few words, without `_` between them: `lineCount`, not `line_count`. A leading `_` adds nothing to a name, so it is not used.
- A short name fits a short scope: `i` in a loop of three lines, `lineCount` in a function of thirty.
- An abbreviation is written as a word: `HttpRequest` and `jsonText`, not `HTTPRequest`.
- A method that returns `bool` reads as a question: `IsEmpty`, `HasKey`, `CanRead`.
- A method that returns `bool` and gives its result through `out` starts with `Try`: `TryParse`, `TryReadAllText`.
- A keyword is never a name; the compiler refuses one (NZ0480).
- A function or method has one form: two declarations of one name in one scope are refused (only the standard library has several forms of a name, such as `Console.WriteLine`). Names say how two functions differ: `ReadText` and `ReadBytes`.

```nz
package main;

import std.io.Console;

const int Max = 3;

public interface IShape {
    double Area();
}

public class Square : IShape {
    double side;

    public Square(double side) {
        this.side = side;
    }

    public double Side => side;

    public double Area() {
        return side * side;
    }
}

void Main(string[] args) {
    var square = new Square(2.0);
    for (int i = 0; i < Max; i++) {
        Console.WriteLine($"{square.Area()}");
    }
}
```

### File and folder names

A file is named in lowercase, with `_` between words: `counter.nz`, `http_client.nz`. Its tests stand next to it in a file that ends in `_test`: `http_client_test.nz`. A folder is named in lowercase too, since its name is the name of the package. `Package.nz` is the one name with a capital.

This is a convention: `nzc` accepts any file name. It gives one warning, NZ3059, when two `.nz` files or two folders in one folder have names that differ only in case, such as `Client.nz` and `client.nz`: on macOS and Windows they are one file, so one of the two is lost there. Lowercase names never meet it.

## 2. Layout

Layout is the space between the tokens: line breaks, indentation and spaces. NZ has one official layout, and `nzc fmt` writes it; it is not configurable. Run `nzc fmt` on a file before it is shared, and `nzc fmt --check` in a build to refuse a file that is not formatted. The formatter changes only spaces and line breaks, never a token or a comment, so the program stays the same.

The main points of that layout, which the formatter applies:

- Indentation is 4 spaces per level, never tabs.
- An opening brace `{` stays at the end of the line of what it opens: `class A {`, `if (x) {`, `} else {`.
- One statement per line. A block that holds two or more statements is written over several lines, with `}` on a line of its own; a block of one short statement may stay on one line: `{ return x; }`.
- Lines are at most 100 characters. A longer line is broken by the formatter: before each operator of a long chain, or after the opening bracket of a long argument list, one element per line.
- One space on each side of a binary operator, an assignment and `=>`; one space after a comma and after `if`, `while`, `for`, `foreach`, `switch` and `catch`; no space inside `( )` and `[ ]`, and none between a name and its `(`, `[` or `<`.
- Blank lines are kept, at most one in a row.

The formatter keeps the line breaks a statement already has, so some layout is still chosen by the writer:

- A blank line separates groups: the imports from the declarations, one method from the next, the steps of a long function.
- A call with many arguments may be written one argument per line, and stays so.
- The order in a file is: the `package` line, the imports, then the declarations. A program with `Main` puts `Main` last, after the functions and types it uses.

```nz
package main;

import std.collections.List;
import std.io.Console;

int Sum(List<int> values) {
    mut int total = 0;
    foreach (var v in values) {
        total += v;
    }
    return total;
}

void Main(string[] args) {
    List<int> values = [1, 2, 3];
    if (values.Count > 0) {
        Console.WriteLine($"{Sum(values)}");
    } else {
        Console.WriteLine("empty");
    }
}
```

## 3. Comments

A comment is for what the code cannot say: why it does something, what a value means, what a caller must know. Code that needs a comment to say *what* it does is often better rewritten with clearer names.

- `//` is a plain comment, on its own line or after code. `/* */` is kept for a comment inside a line.
- `///` before a declaration is its documentation comment, written in Markdown (see [0.3](../00-introduction.md#03-characteristics-rules-and-naming)). Every visible type and member gets one: what it is or does, in one sentence first, then what a caller must know (what it throws, what it borrows, what it gives back).
- A documentation comment stands before the attributes and the modifiers, and no blank line separates it from its declaration (a blank line detaches it, and the compiler warns).
- A comment is a sentence: a capital letter first, a full stop at the end when it has more than one clause.
- A comment that is no longer true is worse than none: change the comment with the code.

```nz
package main;

import std.io.Console;

/// A temperature in degrees Celsius.
public class Celsius {
    double degrees;

    /// Makes a temperature of `degrees` degrees.
    public Celsius(double degrees) {
        this.degrees = degrees;
    }

    /// The same temperature in degrees Fahrenheit.
    public double ToFahrenheit() {
        return degrees * 9.0 / 5.0 + 32.0;
    }
}

void Main(string[] args) {
    var boiling = new Celsius(100.0);
    // 212 is the boiling point of water at sea level.
    Console.WriteLine($"{boiling.ToFahrenheit()}");
}
```

## 4. Ownership

Every value in NZ has one owner, and the value is freed when its owner goes out of scope (see [Ownership and Borrowing](Ownership.md)). The compiler checks the rules; style decides which of the allowed forms a program uses. The aim is code whose ownership a reader sees at once: who keeps a value, who only reads it, who changes it.

- **Borrow to read, move to keep.** A function that only reads a value takes it `in`; a function that changes the caller's value takes it `ref`; a function that keeps the value (stores it in a field or a list) takes it by value, and the caller gives it up. Prefer `in` to a by-value parameter that the function only reads: the caller keeps its value and nothing is copied.
- **`mut` only where a value changes.** A local, a parameter or a static is read-only unless it is written `mut`; a method that changes its object can be called only on a value that may change. Write `mut` where it is needed and nowhere else; the compiler warns about a `mut` on a variable that never changes.
- **`ref` only where a value is changed in its place.** A plain `foreach` variable, pattern variable or `var` reads. Write `foreach (ref var x in xs)`, `p is ref Cat c` or `ref var x = ref a[0];` only when the code below changes the value, so that the word points at the change.
- **Copy on purpose.** Write `[#Copy]` above a struct only when a second value is as good as the first: a point, a key, an amount (see [Copying and moving](Ownership.md#copying-and-moving-copy)). `Clone()` makes a copy that the code shows. Write it only where two independent values are wanted; a borrow is the usual answer.
- **Share explicitly.** One owner is the default. When data must have several owners, the type says so: `Shared<T>` on one thread, `Arc<T>` for read-only data shared between threads (see [Shared objects](Ownership.md#shared-objects)). A `Cell<T>` or `RefCell<T>` inside a shared object is for the one part that changes.
- **Clean up by scope.** A value that holds a resource implements `IDisposable` and is declared with `using`, so it is released when its scope ends. `defer` is for a step that is not tied to one value.
- **Small closures borrow.** A lambda that runs while the code around it waits borrows what it uses. A lambda that outlives its scope (one that is stored or returned) is written `move` and owns what it captures.

```nz output="0\n1\n"
package main;

import std.collections.List;
import std.io.Console;

/// Reads the list: borrows it for reading.
void Show(in List<int> values) {
    Console.WriteLine($"{values.Count}");
}

/// Changes the caller's list: borrows it for writing.
void Grow(ref List<int> values) {
    values.Add(1);
}

void Main(string[] args) {
    mut List<int> values = [];
    Show(in values);
    Grow(ref values);
    Show(in values);
}
```

## 5. Errors

A program meets two kinds of failure: a bug (a broken promise in the code, such as an index outside an array) and an expected failure (a file that does not exist, text that is not a number). NZ reports both by exceptions and gives the caller a way to test first (see [Error Handling](Error-Handling.md)). Style decides which form a function offers and how a caller reacts.

- **A bug stops the program.** Check a promise with `Assert`, not with an exception a caller could catch and ignore. Do not catch the errors of the language (an overflow, an index out of range) to go on: fix the code that caused them.
- **An expected failure has a `Try` form.** A member that can fail comes in two forms, as in the standard library: the member that throws, and `bool TryX(...)`, which returns `false` instead and gives any value through `out` (`int.TryParse(text, out int n)`, `File.TryReadAllText(path, out string text)`). A caller that expects the failure calls the `Try` form; a caller for whom the failure is a surprise calls the form that throws.
- **Throw an exception that names the problem.** Throw a specific class (`ArgumentException`, `InvalidOperationException`, or a class of the program derived from `Exception`) with a message that says what was wrong and with which value.
- **Catch what you handle, where you handle it.** A `catch` names the class it handles and does something about it; a `catch` that only hides the error is not written. A `catch` with `when` takes only the case it handles.
- **`Result<T, E>` is an opt-in library type.** It is not in scope by default: a file that uses it imports it (`import std.result.{Result, Ok, Err};`). Use it for a program's own functions whose errors the caller passes on with `?`; the standard library itself never returns one.
- **`finally` and `using` run cleanup** when an exception passes through, so the code that releases a resource is written once.

```nz output="not a number: x\n42\n"
package main;

import std.io.Console;

void Show(string text) {
    if (int.TryParse(text, out int n)) {
        Console.WriteLine($"{n}");
    } else {
        Console.WriteLine($"not a number: {text}");
    }
}

void Main(string[] args) {
    Show("x");
    Show("42");
}
```

```nz output="caught: count is negative: -1\n"
package main;

import std.io.Console;

int Checked(int count) {
    if (count < 0) {
        throw new ArgumentException($"count is negative: {count}");
    }
    return count;
}

void Main(string[] args) {
    try {
        Checked(-1);
    } catch (ArgumentException e) {
        Console.WriteLine($"caught: {e.Message}");
    }
}
```

## 6. Choosing between forms

Where the language has two forms for one thing, this guide uses one:

- `var` when the type is plain from the right side (`var list = new List<int>();`), the type when it is not (`int n = Count();`).
- A collection expression (`List<int> values = [1, 2, 3];`) rather than an empty collection filled by calls.
- An expression body `=>` for a function of one expression; a block for anything longer.
- String interpolation `$"{a} and {b}"` rather than `+` between strings.
- A `switch` expression for a value chosen by cases; a `switch` statement for actions.
- A pattern `is T t` rather than a test followed by a cast.

[Guides](../README.md#guides)
