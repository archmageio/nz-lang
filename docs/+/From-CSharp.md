# NZ for people who know C#

NZ code (C# style) reads like C#, and most C# you write compiles as it is. This page lists the places where it does not, the ones an author or an agent trained on C# hits first. Each entry says what C# does, what NZ does, and what to write instead. Every block is checked by the test suite: `error` blocks fail with the message shown, and the fix blocks pass `nzc check` (or are built and run, where they have an `output`).

A refusal that says **not supported yet** (`"kind": "not_supported_yet"` in `nzc check --format json`) is a gap in the compiler, not a rule of the language; see [Compiler](Compiler.md#diagnostics-for-tools). Every other message is a rule: change the program. `nzc explain NZ1234` prints what a code means. This page describes what the compiler does today; decisions that will change some of these rows (a root type `object`, immutable variables with `mut`) are listed in the [Design Charter](Design-Charter.md).

| C# | NZ | Write instead |
|---|---|---|
| `var b = a;` for a class: two references to one object | a class instance has one owner: `var b = a;` moves it and `a` cannot be used afterwards | pass it with `in` to lend it, or use `Shared<T>` ([1](#1-assignment-moves-an-owned-value), [2](#2-lend-with-in-instead-of-sharing-a-reference)) |
| a method stores any reference it is given | an `in` parameter is only borrowed for the call and cannot be stored | take the parameter by value and move it in ([3](#3-no-stored-borrows)) |
| a member without a modifier is private | the first letter decides: `Count` is public, `count` is private | spell the name for the access you mean ([4](#4-the-first-letter-sets-the-access)) |
| `string s = null;` compiles (nullable reference types only warn) | a non-optional type never holds `null` | `string? s = null;` ([5](#5-null-is-for-optional-types-only)) |
| `int x;` then use: error CS0165 only after use | a local must be given a value when it is declared | `int x = 0;` ([6](#6-a-local-must-have-a-value)) |
| `a as B`, `(B)a` | no `as`; a cast between classes that is not an upcast is refused | `if (a is B b) { ... }` ([7](#7-as-and-downcasts)) |
| `public override string ToString()` | refused: there is no base class `object` with a `ToString` to override | a method of your own name, `string Describe()` ([8](#8-override-tostring-is-refused)) |
| LINQ: `list.Where(x => x > 1)` | no LINQ | a `foreach` loop ([9](#9-no-linq)) |
| two variables share one object | one owner at a time; share on purpose with `Shared<T>` (one thread) or `Arc<T>` (threads) | `new Shared<Box>(box)` ([10](#10-shared-and-arc-handles)) |
| `Func<string,int> f = int.Parse;` | a library member as a value is **not supported yet** | a lambda ([11](#11-library-members-as-values)) |
| `r.Dispose();` | refused (**not supported yet**): `Dispose` runs when the value is dropped | leave the scope, or `using var r = ...` ([12](#12-dispose-runs-by-itself)) |
| `static int N;` in `Box<T>` | a static member of a generic type is **not supported yet** | put it in a non-generic class ([13](#13-statics-in-generic-types)) |
| top-level statements | not supported: every program has `void Main(string[] args)` | write `Main` ([14](#14-no-top-level-statements)) |
| `Show(a)` for an `in` parameter (C# lets the call leave out `in`) | the marker is required at the call for `ref`, `in` and `out` parameters you declare; a call without it is an error that says what to write | `Show(in a)`, `Bump(ref n)` ([15](#15-ref-in-and-out-are-written-at-the-call)) |
| `out` parameters: `TryParse(s, out int n)` | the same forms (`out x`, `out int n`, `out var n`, `out _`); `out int n` is refused where the call may not run (after `&&`, `\|\|` or `??`, in an arm of `?:` or `switch`), and is **not supported yet** in a loop condition, a `for` step, a `case` guard and a field initializer | declare `int n = 0;` first and write `out n` ([16](#16-out-parameters)) |
| `int @class = 1;`, `var @out = 0;` (a keyword as a name with `@`) | every C# keyword is reserved and is never a name, and NZ has no `@` identifiers; this includes `out`, `as`, `typeof` and the built-in type names such as `int` and `string` | choose another name ([17](#17-a-keyword-is-never-a-name)) |

## 1. Assignment moves an owned value

C# copies the reference, so `a` and `b` name one object. In NZ a class instance has one owner, and `var b = a;` hands it over:

~~~nz error="use of moved value `a`"
package main;

import std.io.Console;

class Box { public int V; }

void Main(string[] args) {
    Box a = new Box();
    var b = a;
    Console.WriteLine(a.V);
}
~~~

Use `b` from then on, or lend the object (next entry). Numbers, `bool`, `char` and structs made of them are copied, never moved.

## 2. Lend with `in` instead of sharing a reference

A parameter marked `in` borrows the object for the call and gives it back; the caller keeps using it. Without `in` the call takes the object, as an assignment does. The call writes `in` too (entry 15).

```nz output="1\n1\n"
package main;

import std.io.Console;

class Box { public int V = 1; }

void Show(in Box b) { Console.WriteLine(b.V); }

void Main(string[] args) {
    Box a = new Box();
    Show(in a);
    Show(in a);
}
```

## 3. No stored borrows

A borrow lasts for the call. A method cannot keep an `in` parameter in a field, because the field would outlive the loan:

~~~nz error="cannot move out of `in` parameter `b`"
package main;

class Box { public int V; }

class Holder {
    Box? held;
    public void Set(in Box b) { this.held = b; }
}

void Main(string[] args) { }
~~~

Take the parameter by value, so that the caller hands the object over (`public void Set(Box b)`), or store a `Shared<T>` handle (entry 10).

## 4. The first letter sets the access

In C# a member without a modifier is private. In NZ a name that starts with an uppercase letter is public and one that starts with a lowercase letter is private, whatever else is written:

~~~nz error="member `count` is local to `Counter`"
package main;

class Counter {
    int Count;
    int count;
}

void Main(string[] args) {
    Counter c = new Counter();
    int a = c.Count;
    int b = c.count;
}
~~~

`c.Count` is allowed. Marking an uppercase name `private`, or a lowercase one `public`, is a warning or an error that tells you to rename it.

## 5. `null` is for optional types only

~~~nz error="cannot assign `null` to `string`"
package main;

void Main(string[] args) {
    string s = null;
}
~~~

Write `string? s = null;`. A `T?` has to be checked (`!= null`, `is`, `?.`, `??`) before it is used as a `T`: see [Null Safety](Null-Safety.md).

## 6. A local must have a value

~~~nz error="variable `x` must be initialized"
package main;

void Main(string[] args) {
    int x;
    int y = x;
}
~~~

Write `int x = 0;`.

## 7. `as` and downcasts

NZ has no `as` operator, and a cast from a base class to a derived class is refused:

```nz error="expected Semi, found Ident(\"as\")"
package main;

class A { }
class B : A { }

void Main(string[] args) {
    A a = new B();
    var b = a as B;
}
```

~~~nz error="cannot cast `A` to `B`"
package main;

class A { }
class B : A { }

void Main(string[] args) {
    A a = new B();
    B b = (B)a;
}
~~~

Test and bind in one step with `is`; `b` borrows the object and is known inside the `if`:

```nz output="b\n"
package main;

import std.io.Console;

class A { }
class B : A { }

void Main(string[] args) {
    A a = new B();
    if (a is B b) { Console.WriteLine("b"); }
}
```

## 8. `override ToString()` is refused

A class has no base class with a `ToString` to override, so the C# habit fails:

~~~nz error="`P.ToString` overrides nothing"
package main;

class P {
    public int X;
    public override string ToString() { return "p"; }
}

void Main(string[] args) { }
~~~

Write a method with a name of your own and call it where you need the text. An interpolation hole holding a class value is not supported yet either (`nzc build` stops with `codegen: converting `P` to a string is not yet supported`, code NZ9001), so interpolate what the method returns:

```nz output="P(3)\n"
package main;

import std.io.Console;

class P {
    public int X = 3;
    public string Describe() { return $"P({X})"; }
}

void Main(string[] args) {
    P p = new P();
    Console.WriteLine(p.Describe());
}
```

## 9. No LINQ

There are no `Where`, `Select` or `OrderBy` on collections (the extension methods of `System.Linq` do not exist):

~~~nz error="`List<int>` has no member `Where`"
package main;

import std.collections.List;

void Main(string[] args) {
    var l = new List<int>();
    var e = l.Where((int x) => x > 1);
}
~~~

Write the loop:

```nz output="2 3 \n"
package main;

import std.io.Console;
import std.collections.List;

void Main(string[] args) {
    var l = new List<int>();
    l.Add(1);
    l.Add(2);
    l.Add(3);
    var big = new List<int>();
    foreach (int x in l) {
        if (x > 1) { big.Add(x); }
    }
    foreach (int x in big) { Console.Write(x + " "); }
    Console.WriteLine("");
}
```

## 10. Shared and Arc handles

When two variables must really hold one object, say so with a handle from `std.memory`: `Shared<T>` for one thread, `Arc<T>` across threads. Copying the handle shares the object; the last handle frees it.

```nz output="3\n"
package main;

import std.io.Console;
import std.memory.Shared;

class Box { public int V; }

void Main(string[] args) {
    Shared<Box> s = new Shared<Box>(new Box());
    Shared<Box> t = s;
    t.V = 3;
    Console.WriteLine(s.V);
}
```

See [Ownership](Ownership.md#shared-objects).

## 11. Library members as values

A method group of a library member (`int.Parse`) cannot be used as a function value yet:

~~~nz error="not supported yet: the library member `int.Parse` as a value; use a lambda"
package main;

void Main(string[] args) {
    Func<string, int> f = int.Parse;
}
~~~

Write a lambda: `Func<string, int> f = (string s) => int.Parse(s);`.

## 12. `Dispose` runs by itself

~~~nz error="calling `Dispose` is not supported yet: it runs by itself when the value is dropped"
package main;

class R : IDisposable {
    void Dispose() { }
}

void Main(string[] args) {
    R r = new R();
    r.Dispose();
}
~~~

The value is dropped, and `Dispose` runs, when its owner goes out of scope (see [the chapter on memory](../15-memory-management.md)).

## 13. Statics in generic types

~~~nz error="not supported yet: a static member of a generic type"
package main;

class G<T> {
    static int N;
}

void Main(string[] args) { }
~~~

Keep the static in a class that is not generic.

## 14. No top-level statements

Every program has a function `void Main(string[] args)`. A statement outside any function is a syntax error:

```nz error="a function needs a return type"
package main;

Console.WriteLine("x");
```

## 15. `ref`, `in` and `out` are written at the call

C# requires `ref` and `out` at the call and lets a call leave out `in`. NZ requires all three for a parameter the program declares, so a reader of the call sees what the callee may do with the variable. A call without the marker is an error that names the fix:

~~~nz error="argument 1 of `Show` is an `in` parameter, so the call must say so; write `Show(in a)`"
package main;

import std.io.Console;

class Box { public int V = 1; }

void Show(in Box b) { Console.WriteLine(b.V); }

void Main(string[] args) {
    Box a = new Box();
    Show(a);
}
~~~

A marker the parameter does not have is refused the same way. Members of the standard library take no `in` marker (`a.CompareTo(b)`), and the receiver of an extension method and the operands of an operator never take one.

## 16. `out` parameters

`out` works as in C#: the callee must assign the parameter on every path that returns, and the call may declare the variable:

```nz output="3\n0\n"
package main;

import std.io.Console;

bool TryLength(string s, out int value) {
    if (s.Length == 0) {
        value = 0;
        return false;
    }
    value = s.Length;
    return true;
}

void Main(string[] args) {
    if (TryLength("abc", out int n)) {
        Console.WriteLine(n);
    }
    TryLength("", out var m);
    Console.WriteLine(m);
}
```

A variable declared with `out int n` is in scope for the rest of the block, so it must hold a value wherever it can be read. Where the call may not run, C# accepts the declaration and refuses a later read; NZ refuses the declaration:

~~~nz error="`out int n` is declared where the call may not run"
package main;

bool TryLength(string s, out int value) {
    value = s.Length;
    return true;
}

void Main(string[] args) {
    bool ok = args.Length > 0 && TryLength(args[0], out int n);
}
~~~

Declare the variable first (`int n = 0;`) and write `out n`.

## 17. A keyword is never a name

C# lets `@` turn a keyword into a name (`int @class = 1;`), and some C# keywords that NZ does not use yet, such as `out` outside a call, would read as names. In NZ every C# keyword is reserved: none of them names a variable, parameter, field, method, type, package or label, with or without `@`. The built-in type names that are C# keywords (`int`, `string`, `bool`, ...) are reserved the same way. Contextual keywords such as `value`, `get`, `when` and `record` stay names, as in C#.

~~~nz error="`out` is a C# keyword and cannot be used as a name; NZ has no `@` identifiers"
package main;

void Main(string[] args) {
    int out = 1;
}
~~~

~~~nz error="`class` is a C# keyword and cannot be used as a name; NZ has no `@` identifiers"
package main;

void Main(string[] args) {
    int @class = 1;
}
~~~

Choose another name:

```nz
package main;

void Main(string[] args) {
    int result = 1;
}
```
