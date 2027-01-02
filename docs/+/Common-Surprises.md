# Common Surprises

NZ code uses a plain brace syntax with classes, structs, interfaces and generics, and much of it reads the way it looks. This page lists the places where a familiar-looking line does not do what a reader may expect, the ones an author or an agent hits first. Each entry gives the NZ rule, its reason, and what to write instead. Every block is checked by the test suite: `error` blocks fail with the message shown, and the fix blocks pass `nzc check` (or are built and run, where they have an `output`).

A refusal that says **not supported yet** (`"kind": "not_supported_yet"` in `nzc check --format json`) is a gap in the compiler, not a rule of the language; see [Compiler](Compiler.md#diagnostics-for-tools). Every other message is a rule: change the program. `nzc explain NZ1234` prints what a code means. This page describes what the compiler does today; decisions that will change some of these rows are listed in the [Design Charter](Design-Charter.md).

| If you write | NZ | Write instead |
|---|---|---|
| `var b = a;` for a class, expecting two names for one object | a class instance has one owner: `var b = a;` moves it and `a` cannot be used afterwards | pass it with `in` to lend it, or use `Shared<T>` ([1](#1-assignment-moves-an-owned-value), [2](#2-lend-with-in-instead-of-sharing-a-reference)) |
| a method that stores a parameter in a field | an `in` parameter is borrowed from the caller, and a class field cannot keep a borrow | take the parameter by value and move it in, or keep the borrow in a `ref struct` ([3](#3-only-a-ref-struct-keeps-a-borrow)) |
| the first letter of a name to set access (`Count` public, `count` private) | access is set by `public` and `private`; with no keyword a member is private | write `public` on what other types use ([4](#4-access-is-set-by-a-keyword-not-by-the-first-letter)) |
| `string s = null;` | a non-optional type never holds `null` | `string? s = null;` ([5](#5-null-is-for-optional-types-only)) |
| `int x;` with the value given later | a local must be given a value when it is declared | `int x = 0;` ([6](#6-a-local-must-have-a-value)) |
| `a as B`, `(B)a` on a class value | `as` and a downcast take a class out of an `object` only; on a base class value they are refused | `if (a is B b) { ... }` ([7](#7-as-and-downcasts)) |
| `public override string ToString()` | refused: there is no base class `object` with a `ToString` to override | a method of your own name, `string Describe()` ([8](#8-override-tostring-is-refused)) |
| LINQ: `list.Where(x => x > 1)` | no LINQ in the language; it may come later as a separate library | a `foreach` loop ([9](#9-no-linq)) |
| two variables share one object | one owner at a time; share on purpose with `Shared<T>` (one thread) or `Arc<T>` (threads) | `new Shared<Box>(box)` ([10](#10-shared-and-arc-handles)) |
| `Func<string,int> f = int.Parse;` | a library member as a value is **not supported yet** | a lambda ([11](#11-library-members-as-values)) |
| `r.Dispose();`, then `r` used again | the call ends `r` as a move does; `Dispose` still runs once, and a later use of `r` is a use of a moved value | call it last, or leave the scope, or `using var r = ...` ([12](#12-dispose-runs-by-itself)) |
| a finalizer `~T()` | an error: NZ has no finalizers, and `Dispose` is the one destructor | put the cleanup in `Dispose` ([12](#12-dispose-runs-by-itself)) |
| `static int N;` in `Box<T>` | a static member of a generic type is **not supported yet** | put it in a non-generic class ([13](#13-statics-in-generic-types)) |
| a function next to top-level statements that reads their locals | the statements are the body of `Main`; a function of the file is a package function and does not see their locals | pass the value as a parameter ([14](#14-top-level-statements-are-the-body-of-main)) |
| `Show(a)` for an `in` parameter | the marker is required at the call for `ref`, `in` and `out` parameters you declare; a call without it is an error that says what to write | `Show(in a)`, `Bump(ref n)` ([15](#15-ref-in-and-out-are-written-at-the-call)) |
| `Fill(a)` for a `Span<T>` parameter | the function can write the elements of `a`, so the call says `ref` and `a` is `mut` | `Fill(ref a)`, or declare the parameter `ReadOnlySpan<T>` when it only reads ([15](#15-ref-in-and-out-are-written-at-the-call)) |
| `out` parameters: `TryParse(s, out int n)` | the same forms (`out x`, `out int n`, `out var n`, `out _`); `out int n` is refused where the call may not run (after `&&`, `\|\|` or `??`, in an arm of `?:` or `switch`), and is **not supported yet** in a loop condition, a `for` step, a `case` guard and a field initializer | declare `int n = 0;` first and write `out n` ([16](#16-out-parameters)) |
| `int @class = 1;`, `var @out = 0;` (a keyword as a name with `@`) | a keyword is never a name, and NZ has no `@` identifiers; this includes `out`, `as`, `typeof` and the built-in type names such as `int` and `string` | choose another name ([17](#17-a-keyword-is-never-a-name)) |
| `var b = a;` for any struct, expecting a copy | a struct moves, also when it holds only numbers; `[#Copy]` above its declaration says that it copies | lend it with `in`, mark a struct of plain data `[#Copy]`, or copy it with `.Clone()` ([18](#18-a-struct-moves-unless-it-says-copy)) |
| objects that point at each other through references | an object has one owner, so objects cannot own each other | keep them in a `Table<T>` and link them by `Id<T>` ([19](#19-graphs-with-tablet-and-idt)) |
| two methods with one name and different parameters | refused: a name is declared once in its scope | a generic method or a default parameter ([20](#20-no-overloading)) |
| `dynamic d = 1;` | no `dynamic` | a generic, an interface or a union ([21](#21-no-dynamic)) |
| `object o = 5;` | `object` holds class objects only; a value is never boxed | `object o = new Box<int>(5);` ([22](#22-object-holds-class-objects-only-and-has-no-members)) |
| `o.ToString()`, `o.GetType()` on an `object` | `object` has no members, and no value has `GetType()` | `o is C c ? c.ToString() : "?"`, `typeof(C).Name` ([22](#22-object-holds-class-objects-only-and-has-no-members)) |
| `$@"C:\{dir}"`, `@$"..."` (a verbatim string with holes) | a verbatim string `@"..."` cannot be interpolated | `$"C:\\{dir}"`, or a verbatim string in a hole ([23](#23-a-verbatim-string-is-not-interpolated)) |
| `s!` on a null `s`, expecting the error at a later use | `!` checks where it is written: `s!` on a null value throws `NullReferenceException` there; on `int?` it is an error | check with `!= null`, or read `.Value` of a value type ([24](#24-x-checks-where-it-is-written)) |
| `foreach (var c in list) c.N = 5;`, expecting the object in the list to change | a `foreach` variable only reads its element, also when the element is a class object | `foreach (ref var c in list) c.N = 5;` ([25](#25-change-needs-mut)) |
| `if (a is B b) b.N = 5;`, expecting the tested object to change | a pattern variable only reads the value it matched | `if (a is ref B b) b.N = 5;` ([25](#25-change-needs-mut)) |
| `var x = F(ref a); x = 9;`, expecting the place `F` returns to change | a variable without `ref` or `in` owns its value, so `x` is a copy | `ref var x = ref F(ref a);`, or `mut int x = F(ref a);` for a copy that changes ([25](#25-change-needs-mut)) |
| `int n = 0; n += 1;`, `list.Add(x)` on a plain `var` | a variable, a parameter and the object of a public method are read-only unless written `mut` | `mut int n = 0;`, `mut var list = ...`, `mut void Add()` ([25](#25-change-needs-mut)) |

## 1. Assignment moves an owned value

A class instance has one owner, so `var b = a;` hands it over to `b`, and `a` cannot be used afterwards. Two names never hold one object by accident:

~~~nz error="use of moved value `a`"
package main;

import std.io.Console;

class Box { public int V { get; set; } }

void Main(string[] args) {
    Box a = new Box();
    var b = a;
    Console.WriteLine(a.V);
}
~~~

Use `b` from then on, or lend the object (next entry). Numbers, `bool`, `char`, enums and strings are copied, never moved, and so is a struct written `[#Copy]` ([18](#18-a-struct-moves-unless-it-says-copy)).

## 2. Lend with `in` instead of sharing a reference

A parameter marked `in` borrows the object for the call and gives it back; the caller keeps using it. Without `in` the call takes the object, as an assignment does. The call writes `in` too (entry 15).

```nz output="1\n1\n"
package main;

import std.io.Console;

class Box { public int V { get; set; } = 1; }

void Show(in Box b) { Console.WriteLine(b.V); }

void Main(string[] args) {
    Box a = new Box();
    Show(in a);
    Show(in a);
}
```

## 3. Only a `ref struct` keeps a borrow

The borrow of an `in` parameter belongs to the caller. A class cannot keep it in a field, because the object could outlive the loan:

~~~nz error="cannot move out of `in` parameter `b`"
package main;

class Box { public int V { get; set; } }

class Holder {
    Box? held;
    public mut void Set(in Box b) { this.held = b; }
}

void Main(string[] args) { }
~~~

Take the parameter by value, so that the caller hands the object over (`public void Set(Box b)`), or store a `Shared<T>` handle (entry 10). To keep a borrow for a while without owning the object, hold it in a field of a `ref struct`: the compiler checks that the struct is not used after what it borrows (see [Ownership](Ownership.md)).

```nz output="7\n"
package main;

import std.io.Console;

class Box { public int V { get; set; } }

ref struct Holder {
    public in Box held;
}

void Main(string[] args) {
    var b = new Box { V = 7 };
    var h = new Holder { held = in b };
    Console.WriteLine(h.held.V);
}
```

## 4. Access is set by a keyword, not by the first letter

Access says which code may name a declaration. `public` lets any code name it. `private` keeps a member inside its type. With no keyword, a member (field, method, property, constructor) is private, and a top-level declaration (type, function, delegate, alias) is visible inside its package only. The first letter of a name does not change access: the case of a name follows its kind (see the [Style Guide](Style-Guide.md#1-names)), so `Read` with no keyword is a private method.

Write `public` on every member that another type uses, as below.

~~~nz error="count"
package main;

class Counter {
    private int count;
    public int Count => count;
}

void Main(string[] args) {
    Counter c = new Counter();
    int a = c.Count;
    int b = c.count;
}
~~~

`c.Count` is allowed: the property is `public`. `c.count` is refused: the field is `private` to `Counter`.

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

`as` and a downcast `(B)o` take a class out of an `object` ([24.2](../24-reflection-and-meta-programming.md#object)); on a value of a base class they are refused:

~~~nz error="`as` takes a class out of an `object`, not out of a value of type `A`"
package main;

class A { }
class B : A { }

void Main(string[] args) {
    A a = new B();
    var b = a as B;
}
~~~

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

A class has no base class with a `ToString` to override, so an `override` of it is refused:

~~~nz error="`P.ToString` overrides nothing"
package main;

class P {
    public int X { get; set; }
    public override string ToString() { return "p"; }
}

void Main(string[] args) { }
~~~

Write `[#Format]` before the class for a generated `ToString()`, or write `string ToString()` yourself and implement `IFormattable` ([Ownership](Ownership.md#equality-hashes-and-text-equals-hash-format)); an interpolation hole, a `+` with a string and `Console.WriteLine` then use it. So does `ToString()` of an `object` that holds the class ([24.2](../24-reflection-and-meta-programming.md#object)): `object` is not a base class, and no `override` is written. Without either, a class value has no text form, and `nzc check` refuses it in an interpolation hole or in a `+` with a string (``` `P` has no text form: give it `[#Format]`, or implement `IFormattable` with a `ToString()` method ```), so write a method with a name of your own and interpolate what it returns:

```nz output="P(3)\n"
package main;

import std.io.Console;

class P {
    public int X { get; set; } = 3;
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
    mut var l = new List<int>();
    l.Add(1);
    l.Add(2);
    l.Add(3);
    mut var big = new List<int>();
    foreach (int x in l) {
        if (x > 1) { big.Add(x); }
    }
    foreach (int x in big) { Console.Write(x + " "); }
    Console.WriteLine("");
}
```

LINQ may come later as a separate library, outside the language.

## 10. Shared and Arc handles

When two variables must really hold one object, say so with a handle from `std.memory`: `Shared<T>` for one thread, `Arc<T>` across threads. Copying the handle shares the object; the last handle frees it. A handle reaches its object for reading only, so `t.V = 3` through a `Shared<Box>` is an error (NZ2872); a part that changes sits in a `Cell<T>` (plain data) or a `RefCell<T>` (anything else):

```nz output="3\n"
package main;

import std.io.Console;
import std.memory.Cell;
import std.memory.Shared;

class Box { public Cell<int> V { get; set; } = new Cell<int>(0); }

void Main(string[] args) {
    Shared<Box> s = new Shared<Box>(new Box());
    Shared<Box> t = s;
    t.V.Set(3);
    Console.WriteLine(s.V.Get());
}
```

See [Ownership](Ownership.md#shared-objects).

## 11. Library members as values

A method group of a library member (`int.Parse`) cannot be used as a function value yet:

~~~nz error="not supported yet: the library member `int.Parse` as a value"
package main;

void Main(string[] args) {
    Func<string, int> f = int.Parse;
}
~~~

Write a lambda: `Func<string, int> f = (string s) => int.Parse(s);`.

## 12. `Dispose` runs by itself

The value is dropped, and `Dispose` runs, when its owner goes out of scope (see [the chapter on memory](../15-memory-management.md)). Calling `r.Dispose()` by hand ends `r` early, as a move does: `Dispose` runs there, once, and the end of the scope drops nothing more. So `r` cannot be used after the call:

~~~nz error="use of moved value `r`"
package main;

import std.io.Console;

class R : IDisposable {
    public void Dispose() { Console.WriteLine("closed"); }
}

void Main(string[] args) {
    R r = new R();
    r.Dispose();
    r.Dispose();
}
~~~

Only the owner can end a value early: `Dispose` on a field, an element, an `in` or `ref` parameter, `this`, or the object of a `Shared<T>` or `Arc<T>` is an error.

There are no finalizers. `Dispose` is the one destructor, and a `~T()` is an error:

~~~nz error="NZ has no finalizers"
package main;

class R {
    ~R() { }
}

void Main(string[] args) { }
~~~

## 13. Statics in generic types

~~~nz error="not supported yet: a static member of a generic type"
package main;

class G<T> {
    static int n;
}

void Main(string[] args) { }
~~~

Keep the static in a class that is not generic.

## 14. Top-level statements are the body of `Main`

Statements written at the top of a file are the body of the program's `Main`, with `args` for the arguments and `return n;` for the exit status. A file without a `package` line is a script that `nzc app.nz` runs (see [20.1](../20-module-system-and-visibility.md#scripts)). A function declared in the same file is still a function of the package: it does not see the locals of the statements, so a name it reads from them is an error:

~~~nz error="`total` is a local of the top-level statements, which a function cannot see"
import std.io.Console;

int total = 5;
Report();

void Report() {
    Console.WriteLine(total);
}
~~~

Pass the value as a parameter:

```nz output="5\n"
import std.io.Console;

int total = 5;
Report(total);

void Report(int total) {
    Console.WriteLine(total);
}
```

The statements come before the type declarations of their file, only one file of a program has them, and a program with them has no written `Main`.

## 15. `ref`, `in` and `out` are written at the call

A call writes `ref`, `in` and `out` for a parameter the program declares, so a reader of the call sees what the callee may do with the variable. A call without the marker is an error that names the fix:

~~~nz error="argument 1 of `Show` is an `in` parameter, so the call must say so"
package main;

import std.io.Console;

class Box { public int V { get; set; } = 1; }

void Show(in Box b) { Console.WriteLine(b.V); }

void Main(string[] args) {
    Box a = new Box();
    Show(a);
}
~~~

A marker the parameter does not have is refused the same way. A `Span<T>` parameter can write what it views, so an array handed to it takes `ref`: `Fill(ref a)`; for a `ReadOnlySpan<T>` parameter it takes `in`: `Sum(in a)`. This holds for the standard library too: `Array.Sort(ref a)`. For an `in` parameter of the standard library the marker may be written or left out (`Encoding.UTF8.GetString(in b)` or `GetString(b)`); a string or a number takes none (`a.CompareTo(b)`). The receiver of an extension method and the operands of an operator never take one.

## 16. `out` parameters

The callee must assign an `out` parameter on every path that returns, and the call may declare the variable:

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

A variable declared with `out int n` is in scope for the rest of the block, so it must hold a value wherever it can be read. Where the call may not run, NZ refuses the declaration itself, so the error points at its cause and not at a later read:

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

A keyword never names a variable, parameter, field, method, type, package or label, and NZ has no `@` form that turns a keyword into a name (`int @class = 1;`). This includes the words NZ reserves for later features, such as `typeof` and `delegate`, `out` outside a call, and the built-in type names (`int`, `string`, `bool`, ...). A word reserved today cannot break a program when its feature arrives. Contextual keywords such as `value`, `get`, `when` and `record` stay names.

~~~nz error="`out` is a reserved word and cannot be used as a name"
package main;

void Main(string[] args) {
    int out = 1;
}
~~~

~~~nz error="`class` is a reserved word and cannot be used as a name"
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

## 18. A struct moves unless it says `[#Copy]`

Assigning a struct moves it, whatever its fields are:

~~~nz error="use of moved value `a`"
package main;

import std.io.Console;

struct Point {
    public int x;
    public int y;
}

void Main(string[] args) {
    Point a = new Point { x = 1, y = 2 };
    Point b = a;
    Console.WriteLine($"{a.x} {b.x}");
}
~~~

A point is no more than its two numbers, so copying it is right. The macro `[#Copy]` above the declaration says so:

```nz output="1 2\n"
package main;

import std.io.Console;

[#Copy]
struct Point {
    public int x;
    public int y;
}

void Main(string[] args) {
    mut Point a = new Point();
    a.x = 1;
    mut Point b = a;
    b.x = 2;
    Console.WriteLine($"{a.x} {b.x}");
}
```

A struct that holds a string, a collection, a class object or a handle, or that implements `IDisposable`, cannot be `[#Copy]` and always moves:

~~~nz error="use of moved value `a`"
package main;

import std.io.Console;
import std.collections.List;

struct Bag { public List<int> items = new List<int>(); }

void Main(string[] args) {
    Bag a = new Bag();
    Bag b = a;
    Console.WriteLine(a.items.Count);
}
~~~

A generic struct written `[#Copy]` is decided for each use: `Pair<int>` copies, `Pair<List<int>>` and `Pair<string>` move. More is in [Ownership: Copying and moving](Ownership.md#copying-and-moving-copy). For an explicit copy of a type that moves, write `[#Clone]` before it and call `.Clone()`:

```nz output="b a\n"
package main;

import std.io.Console;

[#Clone]
struct Tag { public string name = ""; }

void Main(string[] args) {
    Tag a = new Tag { name = "a" };
    mut Tag b = a.Clone();
    b.name = "b";
    Console.WriteLine($"{b.name} {a.name}");
}
```

A tuple is cloneable when its elements are, and so are `Result<T, E>`, `Ok<T>` and `Err<E>` ([Ownership: Copies and `Clone()`](Ownership.md#copies-and-clone)).

## 19. Graphs with `Table<T>` and `Id<T>`

Each object has one owner, so two objects cannot own each other. Put the objects in a `Table<T>` from `std.collections`, which owns them all, and let them refer to each other by `Id<T>`, a plain value that owns nothing:

```nz output="Bob\nAnn\n"
package main;

import std.io.Console;
import std.collections.Table;
import std.collections.Id;

public class Person {
    public string Name { get; set; }
    public Id<Person> Friend { get; set; }
    public Person(string name) { this.Name = name; }
}

void Main(string[] args) {
    mut var people = new Table<Person>();
    Id<Person> ann = people.Add(new Person("Ann"));
    Id<Person> bob = people.Add(new Person("Bob"));
    people[ann].Friend = bob;
    people[bob].Friend = ann;
    Console.WriteLine(people[people[ann].Friend].Name);
    Console.WriteLine(people[people[bob].Friend].Name);
}
```

An id whose element was removed is stale, and using it throws `InvalidOperationException`. See [15.11 Tables and ids](../15-memory-management.md#1511-tables-and-ids-tablet-idt).

## 20. No overloading

A name is declared once in its scope, so a call always names one function, and a second `Area` with other parameters is refused:

~~~nz error="duplicate declaration of `Area`"
package main;

int Area(int side) { return side * side; }
int Area(int w, int h) { return w * h; }

void Main(string[] args) { }
~~~

Inside a class the message is ``duplicate member `Area` in `Shape` ``. A default parameter or a generic method covers most uses:

```nz output="9\n10\n9\nb\n"
package main;

import std.io.Console;

int Area(int w, int h = 0) {
    if (h == 0) { return w * w; }
    return w * h;
}

T Larger<T>(T a, T b) where T : IComparable<T> {
    return a.CompareTo(b) >= 0 ? a : b;
}

void Main(string[] args) {
    Console.WriteLine(Area(3));
    Console.WriteLine(Area(2, 5));
    Console.WriteLine(Larger(4, 9));
    Console.WriteLine(Larger("a", "b"));
}
```

A limited form of overloading may come later.

## 21. No `dynamic`

NZ checks every type when it compiles, and has no `dynamic`:

~~~nz error="unknown type `dynamic`"
package main;

void Main(string[] args) {
    dynamic d = 1;
}
~~~

Use a generic, an interface, or a union of the types a value may have.

## 22. `object` holds class objects only, and has no members

`object` is the type of any class object. A class or interface value converts to it by a move. A number or a struct never converts to `object`: NZ does not box values.

~~~nz fragment error="cannot convert `int` to `object`"
object o = 5;
~~~

Put the value in a `Box<T>`, which is a class:

```nz output="C\nint\n"
package main;

import std.io.Console;

class C { }

void Main(string[] args) {
    object o = new C();
    object n = new Box<int>(5);
    if (o is C) {
        Console.WriteLine(typeof(C).Name);
    }
    Console.WriteLine(typeof(int).Name);
}
```

`object` has no members at all: no `ToString()`, `Equals`, `GetHashCode()` or `GetType()`, so nothing runs behind a call the code does not show. Take the class out with `is`, `as` or a `switch`, then use the class's own members. No value has `GetType()`; `typeof(C).Name` names a type.

~~~nz error="`object` has no members, so it has no `ToString`"
package main;

class C { }

void Main(string[] args) {
    object o = new C();
    string s = o.ToString();
}
~~~

`typeof` is described in [24.2 Reflection](../24-reflection-and-meta-programming.md#242-reflection), `delegate` and `event` in [Syntax: Lambdas, delegates and events](Syntax-Declarations.md#10-lambdas-delegates-and-events), and `goto` in [1.6.2 Loops](../01-basic-operators-control-flow.md#no-goto). None of these words can be a name (entry 17).

## 23. A verbatim string is not interpolated

A verbatim string `@"..."` keeps its text as written: a backslash is a plain character, `""` stands for one `"`, and `{` and `}` are plain characters. It has no holes, so `$@"..."` and `@$"..."` are errors:

~~~nz error="verbatim strings cannot be interpolated"
package main;

import std.io.Console;

void Main(string[] args) {
    string dir = "logs";
    Console.WriteLine($@"C:\{dir}\today.txt");
}
~~~

Write an interpolated string, with `\\` for each backslash, or put the verbatim part inside a hole:

```nz output="C:\\logs\\today.txt\nC:\\logs\\today.txt\n"
package main;

import std.io.Console;

void Main(string[] args) {
    string dir = "logs";
    Console.WriteLine($"C:\\{dir}\\today.txt");
    Console.WriteLine($"{@"C:\"}{dir}{@"\today.txt"}");
}
```

## 24. `x!` checks where it is written

`x!` reads an optional of a reference type as its value. The check runs at the `!`: when `x` is null, `x!` throws `NullReferenceException` at once, also when the value is only passed on.

```nz output="Object reference not set to an instance of an object.\n"
package main;

import std.io.Console;

void Show(string s) { Console.WriteLine(s); }

void Main(string[] args) {
    string? name = null;
    try {
        Show(name!);
    } catch (NullReferenceException e) {
        Console.WriteLine(e.Message);
    }
}
```

On an optional value type `!` is an error; read `.Value` or use `??`:

~~~nz error="`!` is not available on `int?`"
package main;

void Main(string[] args) {
    int? n = 3;
    int m = n!;
}
~~~

## 25. Change needs `mut`

A variable is read-only unless it is declared `mut`, so assigning it again, or calling a method that changes it, is an error that says what to write:

~~~nz error="cannot assign twice to `count`, which is not `mut`"
package main;

void Main(string[] args) {
    int count = 0;
    count += 1;
}
~~~

~~~nz error="cannot borrow `items` for writing: `items` is not `mut` (`Add` changes it)"
package main;

import std.collections.List;

void Main(string[] args) {
    var items = new List<int>();
    items.Add(1);
}
~~~

The same holds for the rest of the program: a by-value parameter is assigned only when it is written `mut int x`; a field is written through a mutable path (a `mut` variable, a `ref` parameter, `this` in a `mut` method); a public or `protected` method that changes its object is declared `mut void M()` (a method only its type can name needs no `mut`: the compiler sees from its body that it changes its object), and a `get` accessor may not change its object; a static that is assigned is `static mut`. A `for` header variable is mutable without the word. A `foreach` variable, a pattern variable and a variable declared with `in` only read; `foreach (ref var x in xs)`, `p is ref Cat c` and `ref var x = ref a[0];` lend the value for writing. A `mut` that nothing needs is a warning. [Ownership: Changing a value](Ownership.md#changing-a-value-mut) has the full rules.

```nz output="2 1\n"
package main;

import std.io.Console;
import std.collections.List;

class Tally {
    int n;
    public int Count => n;
    public mut void Add() { n += 1; }
}

void Main(string[] args) {
    mut var items = new List<int>();
    items.Add(1);
    items.Add(2);
    mut var t = new Tally();
    t.Add();
    Console.WriteLine($"{items.Count} {t.Count}");
}
```
