# NZ on one page

NZ is a small, safe and clear language for tools and native programs. It is a personal study, and experimental.

This page states the rules you need to write correct NZ code, in the order a program meets them. Each rule links to the page that explains it in full. Every code block here is checked by the compiler. A rule marked **(being built)** is decided but not in the released compiler yet; its block shows the form that works both today and after.

## 1. A program

A program is a folder of `.nz` files. Each file starts with its `package` line, then its imports, then declarations. The entry point is `Main`, with or without `string[] args`, returning `void`, `int`, `async Task` or `async Task<int>`.

```nz output="Hello, NZ\n"
package main;

import std.io.Console;

void Main(string[] args) {
    Console.WriteLine("Hello, NZ");
}
```

- Statements end with `;`, blocks use braces, comments are `//` and `/* */`.
- `nzc run <folder>` (or `nzc run` in a project) builds and runs, `nzc check` only checks, `nzc test` runs `[Test]` functions, `nzc fmt` sets the layout, and `nzc explain NZ1234` explains a diagnostic code.

## 2. Values and variables

- Types: `int`, `long`, `double`, `bool`, `char`, `string`, `byte`, arrays `T[]`, optionals `T?`, tuples `(int, string)`, and the library collections `List<T>`, `Dictionary<TKey, TValue>`, `HashSet<T>`.
- A local is **immutable** unless it is declared `mut`. `var` infers the type. `const` is a compile-time constant.
- Integer overflow, division by zero and an index outside an array raise an exception; they never wrap silently. One that nothing catches stops the program.
- Strings are text values; `$"..."` interpolates.

```nz output="6 a,b\n"
package main;

import std.io.Console;
import std.collections.List;

void Main() {
    int a = 1;
    mut int sum = a;
    sum += 5;
    mut var names = new List<string>();
    names.Add("a");
    names.Add("b");
    Console.WriteLine($"{sum} {names[0]},{names[1]}");
}
```

## 3. Null safety

`null` is valid only for an optional type `T?`. A `T?` must be checked (`!= null`, `is`, `?.`, `??`) before it is used as a `T`; `x!` unwraps and throws `NullReferenceException` if it is `null`.

```nz output="5 0\n"
package main;

import std.io.Console;

int Len(string? s) => s?.Length ?? 0;

void Main() {
    Console.WriteLine($"{Len("hello")} {Len(null)}");
}
```

## 4. Types

- `class`: an object with one owner, moved by assignment (section 6). `struct`: a value stored in place, also moved by assignment; `[#Copy]` above a struct or union of plain data makes it copy. `[#Record] class` and `[#Record] struct`: records, types whose values are their identity, with `==` and `ToString()` written by the macro. `interface`, `enum`, `union` (a value that holds one of its case types: `union Token(int, Plus);`) and generics `<T>` work as expected.
- Constructors are written with the type's name; object initializers `new P { X = 1 }` set properties and public fields.
- A property shows data: `public int Count => count;` or `public int Count { get; set; }`. An interface declares methods and properties (`int Count { get; }`).
- `object` holds any class object and has no members: test the type with `is` or `switch`.
- User code declares one form of each name: no two methods with one name and different parameters. Only the standard library has several forms (`Console.WriteLine`).
- A method that changes its object is written `mut` when it is public, virtual, override, abstract, extern or in an interface; the caller's variable must then be `mut` too.

```nz output="Circle 3\n2\n"
package main;

import std.io.Console;

public interface IShape {
    string Name();
}

public class Circle : IShape {
    private int radius;
    public Circle(int radius) { this.radius = radius; }
    public string Name() => "Circle";
    public int Radius => radius;
}

public struct Plus { }

public union Token(int, Plus);

public class Counter {
    private int n;
    public int Count => n;
    public mut void Add() { n += 1; }
}

int Value(in Token t) => t switch {
    int v => v,
    Plus => 0,
};

void Main() {
    var c = new Circle(3);
    Console.WriteLine($"{c.Name()} {c.Radius}");
    mut var k = new Counter();
    k.Add();
    k.Add();
    Token t = new Plus();
    Console.WriteLine(k.Count + Value(in t));
}
```

## 5. Names and access

The case of a name follows its kind and the compiler checks it: types, methods, properties, constants and enum members are PascalCase (`Counter`, `Add`, `Count`); fields, statics, locals and parameters are camelCase (`count`, `lineCount`), except the parameters of a `[#Record]` type, which are its public fields and are PascalCase; interfaces start with `I`; packages are lowercase.

Access is set by a keyword, never by the first letter.

- `public`: any code may name it. `private`: only code inside the same type.
- No keyword: a member (field, method, property, constructor) is private; a top-level declaration (type, function) is visible inside its package only.
- A field of a class is private; a public property exposes it (a public class field is an error). A struct or record may have public fields. `Box<T>.value` and the `value` of a lock guard are the two public class fields, in the standard library.
- A public declaration may not name a type that is not public in its signature. This holds in every package.
- Names that `import c` brings in keep their C spelling, and all of them are public.

## 6. Ownership and borrowing

Every value has one **owner**, the variable or field that holds it. When the owner's scope ends, the value is dropped and freed at once, in a fixed order. Numbers, `bool`, `char`, enums, strings and types written `[#Copy]` are copied; every other value (class objects, lists, structs, unions) **moves**:

- `var b = a;` moves `a` into `b`; `a` cannot be used afterwards. Passing a value to a parameter without a modifier moves it too.
- `in x` lends `x` for reading, `ref x` lends it for writing, `out x` lets the call give it its first value. The modifier is written at the parameter and at the call. An array handed to a `ReadOnlySpan<T>` parameter takes `in` too, `Sum(in a)`, and one handed to a `Span<T>` parameter `ref`, `Fill(ref a)`, since the function may write its elements. A call of a function value is no exception: `f(x)` moves `x`, `f(in x)` lends it.
- **Without `in` or `ref` nothing is borrowed, except by a loop or pattern variable, which only reads.** So `var x = xs[0];` copies the element, and is an error when the element moves: `in var x = in xs[0];` borrows it.
- `ref` lends a part for writing: `foreach (ref var x in xs)`, `if (p is ref Cat c)`, `ref var x = ref a[0];`. `p is mut Cat c` takes the value over into a variable of its own.
- **One writer or many readers:** while a `ref` borrow lives, nothing else may use the value; while `in` borrows live, nobody may change it.
- A borrow cannot outlive its owner. A class field cannot keep a borrow; only a `ref struct` can.
- `[#Copy]` before a struct or union of plain data says that it is copied. `[#Clone]` before a type gives it a `Clone()` method for an explicit copy.

```nz output="3 4\n"
package main;

import std.io.Console;
import std.collections.List;

int Count(in List<int> xs) => xs.Count;

void AddOne(ref List<int> xs) {
    xs.Add(1);
}

void Main() {
    mut var a = new List<int>();
    a.Add(1);
    a.Add(2);
    AddOne(ref a);
    var b = a;
    mut var c = b;
    c.Add(9);
    Console.WriteLine($"{Count(in c) - 1} {c.Count}");
}
```

```nz error="moved"
package main;

import std.collections.List;

void Main() {
    var a = new List<int>();
    var b = a;
    int n = a.Count;
}
```

**Sharing.** When one object needs several owners, write it: `Shared<T>` counts its holders on one thread, `Arc<T>` across threads (read-only inside); assigning a handle copies it and adds a holder. `WeakReference<T>` breaks a cycle. A value changed through a shared path lives in a `Cell<T>` or `RefCell<T>`. These are in `std.memory`.

**Cleanup.** A type that frees a resource implements `IDisposable`; `using var f = ...;` or the end of the owner's scope calls `Dispose()`. `defer stmt;` runs at the end of the block. An `Arena` owns everything moved into it and drops it all at the end of its block.

**Closures.** A lambda borrows what it captures. A `move` lambda owns what it captures, so the code around it can no longer use those values.

## 7. Errors

There are two kinds of errors.

1. **Program errors** are bugs: overflow, division by zero, an index outside an array, `x!` on `null`. They raise an exception, or stop the program; one that nothing catches prints `nz: <message>` on standard error and exits with code 1.
2. **Failures a program expects** (a missing file, text that is not a number) are **exceptions**: `throw`, and `try` / `catch` / `finally`. A library member that can fail has a second form `bool TryX(..., out T value)` that returns `false` instead of throwing.

```nz output="bad: abc\n42\n"
package main;

import std.io.Console;

int ParsePositive(string s) {
    if (!int.TryParse(s, out int n)) {
        throw new FormatException($"bad: {s}");
    }
    return n;
}

void Main() {
    try {
        ParsePositive("abc");
    } catch (FormatException e) {
        Console.WriteLine(e.Message);
    }
    Console.WriteLine(ParsePositive("42"));
}
```

- `Result<T, E>` with `Ok` and `Err` is an opt-in library type: `import std.result.{Result, Ok, Err};`. Postfix `e?` returns the `Err` at once, or `null` from a function that returns an optional.
- An implicit drop whose `Dispose` throws stops the program; an explicit `x.Dispose()` call throws like any call.

## 8. Async

- `async` before the result type makes a function return `Task` or `Task<T>`. `await` runs a task to its end and gives its result. `async Task Main` is an entry point.
- `Task.Delay(ms)`, `Task.Yield()`, `Task.Join(a, b)`, `Task.WhenAll`, `Task.WhenAny` and `Task.Timeout` are in `std.async`.
- `Task.Spawn(task)` runs a task beside the caller and gives a `TaskHandle<T>`: `await h` takes its result, `h.Cancel()` cancels it. A spawned task may not borrow.
- `await` only in an `async` function or top-level statements; never in `catch`, `finally`, `defer` or `unsafe`. There is no `.Result` and no `.Wait()`. A lock guard cannot be held across an `await`.

```nz output="3\n"
package main;

import std.io.Console;
import std.async.Task;

async Task<int> Add(int a, int b) {
    await Task.Yield();
    return a + b;
}

async Task Main() {
    Console.WriteLine(await Add(1, 2));
}
```

## 9. Threads

- `Thread.Spawn(move () => ...)` (in `std.threading`) starts a thread and gives a `ThreadHandle<T>`; `Join()` waits and gives the result. `Thread.Start` runs a lambda with no result.
- The lambda is `move`: captured values move into the thread. The compiler checks that each can go to another thread: `Shared<T>`, borrows, function values and tasks cannot.
- Data that several threads change lives in a `Mutex<T>` or `RwLock<T>`, shared through `Arc<T>`. `Lock()` gives a guard; the value is reached through the guard's `value`, and the lock is released when the guard is dropped.
- The goal of these rules: outside `unsafe` code, a program that compiles has no data race. Holes in the checks have been found and fixed before, and there may be more.

```nz output="8000\n"
package main;

import std.io.Console;
import std.threading.Thread;
import std.threading.Mutex;
import std.memory.Arc;

void Main() {
    var total = new Arc<Mutex<int>>(new Mutex<int>(0));
    var a = total;
    var b = total;
    var t1 = Thread.Start(move () => {
        for (int i = 0; i < 4000; i++) { mut var g = a.Lock(); g.value += 1; }
    });
    var t2 = Thread.Start(move () => {
        for (int i = 0; i < 4000; i++) { mut var g = b.Lock(); g.value += 1; }
    });
    t1.Join();
    t2.Join();
    var g = total.Lock();
    Console.WriteLine(g.value);
}
```

## 10. Packages and imports

- A package is a folder; every `.nz` file directly in it declares the same `package name;`. A subfolder is another package.
- `import geo.Point;` imports one name, `import geo.{Point, Origin};` several, `import geo.Point as P;` renames, `import geo.*;` takes every public name. `import geo;` alone is an error. Packages cannot import each other in a circle.
- The standard library is imported the same way: `std.io.Console`, `std.collections.List`, `std.async.Task`.
- A project with dependencies or a `src` folder has a `Package.nz` manifest at its root, read without being run.

## 11. C and unsafe code

- `import c "header.h";` makes the declarations of a C header usable; `[Link("name")]` before it links a library. `extern` declares one C function by hand.
- A call to a C function, pointer use and `static mut` are written inside `unsafe { }`, where the author keeps the code correct.
- C strings are UTF-8 literals: `"text"u8`.

```nz output="4\n"
package main;

import c "math.h";
import std.io.Console;

void Main() {
    unsafe {
        Console.WriteLine(sqrt(16.0));
    }
}
```

## Where to read more

The [language guide](../README.md) covers each topic in full; [Ownership](Ownership.md), [Error Handling](Error-Handling.md), [Null Safety](Null-Safety.md), [Common Surprises](Common-Surprises.md) and the [Style Guide](Style-Guide.md) are the next pages to read.
