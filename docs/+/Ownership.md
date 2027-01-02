# Ownership and Borrowing

This page describes what the compiler enforces today. Every block below is checked by the test suite; blocks with an `output` are built and run.

## One owner

A `class` object, a `List<T>` and an array each have exactly one owner: a local variable, a parameter, a field, or a list element. Assigning one to another place, or passing it to a parameter with no modifier, **moves** it. The old owner cannot be used again until it is given a new value:

```nz error="moved"
package main;

import std.io.Console;

class Box {
    public int N { get; set; }
}

void Main(string[] args) {
    var a = new Box();
    var b = a;
    Console.WriteLine($"{a.N}");
}
```

The message points at the use and at the move (`a moved here`). A move in only one branch makes the variable "maybe moved" afterwards, and a move inside a loop body is an error unless the variable gets a new value before the next iteration.

Numbers, `bool`, `char`, enums and strings are copied, not moved. A struct or a union moves too, unless its declaration says [`[#Copy]`](#copying-and-moving-copy).

## Changing a value: `mut`

A variable, a parameter and the object a method runs on can only be read, unless the program says it changes them with `mut`. The word goes before the type or `var`. A value that is never changed needs no `mut`, and most values are never changed after they are made.

### Variables

A variable without `mut` keeps the value it was declared with. NZ has no declaration without a value, so any later assignment, compound assignment, `++`, `--` or `out x` is a second one, and is refused:

~~~nz error="cannot assign twice to `total`, which is not `mut`"
package main;

void Main(string[] args) {
    int total = 0;
    total += 5;
}
~~~

With `mut` the variable can be assigned again. `mut var (a, b) = t;` makes every name of a deconstruction mutable, and `out mut var x` (or `out mut int x`) declares a mutable variable in an argument:

```nz output="5 3 4 43\n"
package main;

import std.io.Console;

void Answer(out int v) {
    v = 42;
}

void Main(string[] args) {
    mut int total = 0;
    total += 5;
    mut var (a, b) = (1, 2);
    a += 2;
    b *= 2;
    Answer(out mut var n);
    n += 1;
    Console.WriteLine($"{total} {a} {b} {n}");
}
```

A variable of a `for` header is mutable without `mut`, since the loop changes it; `mut` may still be written there. A `foreach` variable names the element of the current turn and only reads it: `mut` on it is refused. Write `foreach (ref var x in xs)` to change the elements themselves (see [`foreach` borrows its collection](#foreach-borrows-its-collection)), or copy the element into a `mut` local when only the loop body needs the changed value.

A pattern variable, a `using` variable and a `catch` variable take `mut` the same way: `x is mut int n`, `mut Dog d => ...` in a `switch` arm, `case mut string s:`, `using (mut var w = ...)` (every name of that `using`), `catch (mut Exception e)`. A pattern variable with `mut` is a variable of its own, within the limits below [the table of the three forms](#what-a-pattern-variable-may-do): a change of it does not reach the value that was tested. `ref` in the same place lends that value for writing (see [What a pattern variable may do](#what-a-pattern-variable-may-do)).

```nz output="11\n"
package main;

import std.io.Console;

void Main(string[] args) {
    int? found = 10;
    if (found is mut int n) {
        n += 1;
        Console.WriteLine(n);
    }
}
```

### Fields and elements: a mutable path

A field takes no `mut`. A field or an element can be written when the path to it is mutable: it starts at a `mut` variable, a `for` header variable, a `ref` or `out` parameter, a variable declared with `ref` (a local, a `foreach` variable or a pattern variable), or `this` in a method that may change its object (below). The same holds for a method that changes what it is called on, such as `List<T>.Add`: the variable that holds the list must be `mut`. A plain `foreach` variable, a pattern variable with neither `ref` nor `mut`, and a `var` that keeps a borrow only read, so no path to a change starts there.

~~~nz error="cannot assign to `p.x`: `p` is not `mut`"
package main;

struct Point {
    public int x;
    public int y;
}

void Main(string[] args) {
    Point p = new Point();
    p.x = 1;
}
~~~

~~~nz error="cannot borrow `names` for writing: `names` is not `mut` (`Add` changes it)"
package main;

import std.collections.List;

void Main(string[] args) {
    var names = new List<string>();
    names.Add("a");
}
~~~

A field written through a pointer or a span is not part of the variable that holds the pointer or span, so that variable needs no `mut` for it: those lend storage held elsewhere. The same holds for a write, a `mut` method or a `set` accessor reached through the `BorrowMut()` of a [`RefCell<T>`](#changing-a-value-through-a-read-only-path-cellt-and-refcellt), also one held by a `Shared<T>` handle: the call changes the value in the cell, not the variable, and a `mut` written only for it is warning NZ2733. Nothing changes through a `Shared<T>` handle itself (see [Shared objects](#shared-objects)).

### Parameters

A parameter passed by value is read-only, like a variable: `void F(mut int x)` lets the function assign its own copy, and a lambda parameter takes `mut` the same way, `(mut int x) => ...`. A `ref` or `out` parameter can always be written: that is what it is for. An `in` parameter is a read-only borrow and cannot take `mut`.

~~~nz error="cannot assign twice to `x`, which is not `mut`"
package main;

int Twice(int x) {
    x = x * 2;
    return x;
}

void Main(string[] args) { }
~~~

### Methods that change their object

A method that changes the object it runs on is written `mut`: its receiver is borrowed for writing. Without `mut` the method only reads its object. Constructors, `set` and `init` accessors and `Dispose` change their object without the word. A `mut` method can only be called on a mutable path, so the caller's variable is `mut` too:

~~~nz error="cannot assign to `n`: `this` is not `mut`"
package main;

class Counter {
    int n;
    public void Add() { n += 1; }
}

void Main(string[] args) { }
~~~

```nz output="2\n"
package main;

import std.io.Console;

class Counter {
    int n;
    public int Count => n;
    public mut void Add() { n += 1; }
}

void Main(string[] args) {
    mut var c = new Counter();
    c.Add();
    c.Add();
    Console.WriteLine(c.Count);
}
```

The compiler can also find this out by itself. Mutation inference means it reads a method's body to learn whether the method changes its object. It does so only for a method that only its own type can name: an instance method with a body that is not `public` or `protected`, and not `virtual`, `override` or `abstract`. Such a method may leave out `mut`. When its body changes the object, directly or by calling another such method that does (through recursion too), it is a changing method exactly as if `mut` were written: callers need a mutable path, and the editor shows it as `mut`. A method that only reads stays read-only. Writing `mut` on such a method is still allowed. A public, `protected`, `virtual`, `override`, `abstract` or interface method always writes `mut`, so the API of a type shows which calls change the object, and a change inside a body never changes what code in another package may do.

```nz output="3\n"
package main;

import std.io.Console;

class Counter {
    int n;
    void Bump() { n += 1; }
    void BumpTwice() { Bump(); Bump(); }
    public int Count => n;
    public mut void Add() { BumpTwice(); Bump(); }
}

void Main(string[] args) {
    mut var c = new Counter();
    c.Add();
    Console.WriteLine(c.Count);
}
```

A read-only method still cannot call an inferred changing method on its own object:

~~~nz error="cannot borrow `this` for writing: `this` is not `mut` (`Bump` changes it)"
package main;

class Counter {
    int n;
    void Bump() { n += 1; }
    public int Count() { Bump(); return n; }
}

void Main(string[] args) { }
~~~

An interface member says it in its signature (`mut void Reset();`). `mut` on a static method, a top-level function, a local function, a constructor or a property is refused: none of them has an object to change.

A `get` accessor only reads its object. A getter that changes it, for example to fill a cache on the first read, is refused; write it as a `mut` method instead:

~~~nz error="cannot assign to `n`: `this` is not `mut`"
package main;

class Counter {
    int n;
    public int Count {
        get {
            n += 1;
            return n;
        }
    }
}

void Main(string[] args) { }
~~~

### Statics

A static that the program assigns is declared `static mut`, at the top level or as a static field. Writing a static still needs `unsafe` (see [Statics](#statics)).

### A `mut` that changes nothing

`mut` on a variable or parameter that is never changed is a warning, so that `mut` always marks what does change. For `mut var (a, b)`, one name that changes is enough.

~~~nz warning="variable `limit` is declared `mut` but never changed"
package main;

import std.io.Console;

void Main(string[] args) {
    mut int limit = 3;
    Console.WriteLine(limit);
}
~~~

## Copying and moving: `[#Copy]`

Numbers, `bool`, `char`, enums, pointers, strings and handles are copied when they are assigned, passed to a parameter without a modifier or returned, and the old name stays usable. Every struct and every union **moves**, whatever it holds, unless its declaration says that it copies. The macro `[#Copy]`, on a line of its own above the declaration, says so:

```nz output="1 7\n3 4\n"
package main;

import std.io.Console;

[#Copy]
struct Point {
    public int x;
    public int y;
}

struct Meter {
    public int start;
    public int end;
}

void Main(string[] args) {
    Point a = new Point { x = 1, y = 2 };
    mut Point b = a;
    b.x = 7;
    Console.WriteLine($"{a.x} {b.x}");
    Meter m = new Meter { start = 3, end = 4 };
    Meter n = m;
    Console.WriteLine($"{n.start} {n.end}");
}
```

`b` is a copy of `a`, and both can be used. `m` has moved into `n`, so a later use of `m` is an error, even though a `Meter` holds only two numbers. The help of the error names the type and the mark that would allow it: write `[#Copy]` above `struct Meter` if a `Meter` is meant to be copied.

~~~nz error="use of moved value `m`"
package main;

import std.io.Console;

struct Meter {
    public int start;
    public int end;
}

void Main(string[] args) {
    Meter m = new Meter { start = 3, end = 4 };
    Meter n = m;
    Console.WriteLine($"{m.start} {n.end}");
}
~~~

So the declaration answers the question, and adding a string to a struct does not change what an assignment of it means.

### When to write `[#Copy]`

- Write it when a value is no more than what it holds: a point, a size, a colour, an amount, a key, a place in a text. A second one is as good as the first.
- Leave it out when a value stands for one thing: a meter, a counter, the state of a game, a set of options. A copy that changes on its own would be a mistake there, and the compiler then finds it.
- Leave it out for a large struct, so that no copy of it happens unseen.

Many programs need no mark, because most uses do not take the value over. A field is read and changed where the value lies, `in` lends it for reading and `ref` for writing, an operator lends both operands (`a + a`), and a `foreach` variable, a pattern variable and a lambda reach the value where it is stored:

```nz output="6 6\n12\n24\n"
package main;

import std.io.Console;
import std.collections.List;

struct Size {
    public int width;
    public int height;
}

int Area(in Size s) => s.width * s.height;

void Double(ref Size s) {
    s.height *= 2;
}

void Main(string[] args) {
    mut Size a = new Size { width = 2, height = 3 };
    Console.WriteLine($"{Area(in a)} {Area(in a)}");
    Double(ref a);
    Console.WriteLine(Area(in a));
    mut List<Size> all = [];
    all.Add(a);
    all[0].width += 2;
    foreach (var s in all) {
        Console.WriteLine(Area(in s));
    }
}
```

Some uses need a value that copies: a `Dictionary` key and a `HashSet` element, the value of a `Cell<T>`, and the library members that give a copy of what a collection keeps, such as `Peek`, `Find`, `TryGetValue` and `ToArray`.

### What may be marked

`[#Copy]` stands before a struct, a union or a `[#Record] struct`. Each field, and each case of a union, must copy as plain data: a number, `bool`, `char`, `decimal`, an enum, a pointer, an `Id<T>`, another `[#Copy]` type, or an optional or a tuple of these. A string, a handle, a function value, a list, an array, a class object and a cell do not. The first field that stops the mark is named (NZ4918):

~~~nz error="`Person` cannot be `[#Copy]`: its field `name` is a `string`"
package main;

[#Copy]
struct Person {
    public int age;
    public string name;
}

void Main(string[] args) { }
~~~

Take the mark away there, and write [`[#Clone]`](#copies-and-clone) when an explicit copy is wanted. When the field is a struct of plain data without the mark, the help says to mark that struct too. In a union, mark the case types and the union:

```nz output="5 5 0\n"
package main;

import std.io.Console;

[#Copy]
struct Move { public int steps; }

[#Copy]
struct Stop { }

[#Copy]
union Order(Move, Stop);

int Steps(Order o) => o switch {
    Move m => m.steps,
    Stop => 0,
};

void Main(string[] args) {
    Order a = new Move { steps = 5 };
    Order b = a;
    Console.WriteLine($"{Steps(a)} {Steps(b)} {Steps(new Stop())}");
}
```

The mark is refused (NZ4919) on a class, whose object has one owner, on a struct that implements `IDisposable`, whose `Dispose` runs once, and on a `ref struct`, which holds borrows and copies when all its fields do. `[#Copy]` adds no method: `Clone()` comes from `[#Clone]`, and a type may have both.

In the standard library, `TimeSpan`, `DateTime`, `Type`, `Ok<T>`, `Err<E>` and `Result<T, E>` are `[#Copy]`. `Cell<T>`, `RefCell<T>`, `Stopwatch` and tasks move. Every struct that `import c` brings in is `[#Copy]`, as C copies it.

### Generic types, tuples and optionals

On a generic type the mark says that a value copies when its type arguments do. `Pair<int>` below copies and `Pair<string>` moves, since a copy of a string counts one more holder and is not plain data. Without the mark, every `Pair<T>` moves.

```nz output="1 1 a\n"
package main;

import std.io.Console;

[#Copy]
struct Pair<T> {
    public T left;
    public T right;

    public Pair(T left, T right) {
        this.left = left;
        this.right = right;
    }
}

void Main(string[] args) {
    Pair<int> a = new Pair<int>(1, 2);
    Pair<int> b = a;
    Pair<string> s = new Pair<string>("a", "b");
    Pair<string> t = s;
    Console.WriteLine($"{a.left} {b.left} {t.left}");
}
```

~~~nz error="use of moved value `s`"
package main;

import std.io.Console;

[#Copy]
struct Pair<T> {
    public T left;
    public T right;

    public Pair(T left, T right) {
        this.left = left;
        this.right = right;
    }
}

void Main(string[] args) {
    Pair<string> s = new Pair<string>("a", "b");
    Pair<string> t = s;
    Console.WriteLine($"{s.left} {t.left}");
}
~~~

Inside a generic function a value of type `T`, and so a `Pair<T>`, always moves, whatever the caller uses ([Generics](#generics)). A tuple and an optional have no declaration to mark: they copy when what they hold does.

### What the errors say

| Error | What to do |
|---|---|
| use of moved value `a` (NZ2073) | lend `a` with `in` or `ref` where it was passed, use the new owner, or mark the type |
| cannot move out of a collection element, a loop variable, an `in` parameter, `this` (NZ2035, NZ2037, NZ2031, NZ2032) | read the part you need (`l[0].x`), keep a borrow (`in var p = in l[0];`), take the element out of a list (`TakeAt`), or mark the type |
| `Peek`, `Find`, `TryGetValue` or `ToArray` would give a copy (NZ1944, NZ2646, NZ1229, NZ1233) | take the value out (`Pop`, `Dequeue`), use the indexer, or mark the type |
| a `Dictionary` key of type `K`, which does not copy (NZ4494) | mark `K`, next to `[#Equals]` and `[#Hash]` |
| `Cell<P>` holds plain data only (NZ4620) | mark `P` when it holds plain data only |
| `F` takes a parameter of type `P` by value (NZ4331) | declare the parameter `in P` and pass a lambda that lends it, or mark `P` |

When the type holds plain data only, the help of each of these names the type to mark. It does not name one when a field keeps the type from being `[#Copy]`: then lend the value, move it, or call `.Clone()`.

NZ4331 appears where a function is used as a value. A function value lends each argument that moves, so a function that takes such an argument over cannot be one:

~~~nz error="`Area` takes a parameter of type `Size` by value"
package main;

struct Size {
    public int width;
    public int height;
}

int Area(Size s) => s.width * s.height;

void Main(string[] args) {
    Func<Size, int> f = Area;
}
~~~

With `in`, a lambda lends the value on, and the caller keeps it:

```nz output="6 6\n"
package main;

import std.io.Console;

struct Size {
    public int width;
    public int height;
}

int Area(in Size s) => s.width * s.height;

void Main(string[] args) {
    Func<Size, int> f = s => Area(in s);
    Size a = new Size { width = 2, height = 3 };
    Console.WriteLine($"{f(a)} {f(a)}");
}
```

### Moving an older program over

A program that relied on structs of plain data being copied needs a decision for each such type. `nzc check` names each place, and the help names the type. Decide for each type:

1. If the function only reads the value, declare the parameter `in` and write `in` at the call. If it changes the caller's value, use `ref`.
2. If the old name is not needed, use the new owner, or take the value out of its collection.
3. If copies are meant, write `[#Copy]` above the type. The structs in its fields need it too.

Then check again, since a later error can hide behind the first ones. The mark only decides which programs are accepted: a program that is accepted both with and without it does the same in both cases.

### Large copies

Nothing at the place of a copy shows it. From 256 bytes on, a copy of a `[#Copy]` struct that already has a place (a variable, a field, an element) by a declaration, an assignment or an argument passed by value is a warning (NZ2736), which names the size; so is `return` of a field or of an `in` parameter, an arm of `?:` that is such a place, and an element of an array, collection or tuple literal that is one (`[a, b]`, `(a, 1)`). An argument of a library member (`list.Add(a)`) gets a hint of its own, as its parameter cannot be changed. `return x;` of a variable the function owns is not, since `x` ends there, and neither is a value made on the spot (`new`, a call). A `foreach` over an array, a view, a `List<T>` or a `Table<T>` whose elements are structs of plain data of that size is a warning too, marked or not (NZ4840), since its variable gets the bytes of each element. An `in` parameter borrows the value instead of copying it:

~~~nz warning="this argument copies `Block` whole, at least 256 bytes"
package main;

import std.io.Console;

[#Copy]
struct Block {
    public long a0;
    public long a1;
    public long a2;
    public long a3;
    public long a4;
    public long a5;
    public long a6;
    public long a7;
    public long a8;
    public long a9;
    public long a10;
    public long a11;
    public long a12;
    public long a13;
    public long a14;
    public long a15;
    public long a16;
    public long a17;
    public long a18;
    public long a19;
    public long a20;
    public long a21;
    public long a22;
    public long a23;
    public long a24;
    public long a25;
    public long a26;
    public long a27;
    public long a28;
    public long a29;
    public long a30;
    public long a31;
}

long First(Block b) {
    return b.a0;
}

long Last(in Block b) {
    return b.a31;
}

void Main(string[] args) {
    Block b = new Block();
    Console.WriteLine(First(b) + Last(in b));
}
~~~

## Copies and `Clone()`

A value that moves can still be copied where the code says so. For such an explicit copy, write the macro `[#Clone]` on its own line before a class, struct, union or record: the compiler gives the type a method `Clone()` that returns a new value owning copies of everything the original owns. Plain data is copied; a string, a function value or a `Shared<T>` or `Arc<T>` handle gets one more count, so a cloned handle shares the same object; a list, an array, an object and a struct or union that owns something is cloned in turn. The original is only read.

```nz output="hi there 2 3 changed x\n"
package main;

import std.io.Console;
import std.collections.List;

[#Clone]
class Token {
    public string Text { get; set; } = "";
    public List<string> Spans { get; set; } = new List<string>();
}

void Main(string[] args) {
    mut var a = new Token();
    a.Text = "hi";
    a.Spans.Add("x");
    a.Spans.Add("y");
    mut var b = a.Clone();
    b.Text = "there";
    b.Spans.Add("z");
    a.Spans[0] = "changed";
    Console.WriteLine($"{a.Text} {b.Text} {a.Spans.Count} {b.Spans.Count} {a.Spans[0]} {b.Spans[0]}");
}
```

Every stored field (every case of a union) must itself be `Clone`: plain data, a string, a handle, a function value, an optional, tuple, array or `List<T>` of such values, a type with `[#Clone]`, or a type that writes its own `Clone()` by implementing `ICloneable<T>` (`class Counter : ICloneable<Counter> { public Counter Clone() { ... } }`). A field of a generic type parameter is accepted, and each instance is checked where `Clone()` is called: `Box<string>.Clone()` is fine, `Box<C>.Clone()` is refused when `C` is not `Clone`. A field that is not `Clone` is refused at the macro:

~~~nz error="cannot derive `Clone` for `Tree`: field `Root` of type `Node` is not `Clone`"
package main;

class Node {
    public int Value { get; set; }
}

[#Clone]
class Tree {
    public Node Root { get; set; } = new Node();
}

void Main(string[] args) { }
~~~

A tuple has a `Clone()` when its elements are `Clone`: `t.Clone()` clones each element. In the standard library, `Result<T, E>`, `Ok<T>` and `Err<E>` have `[#Clone]`, so they are cloneable when their type arguments are.

```nz output="b a failed\n"
package main;

import std.io.Console;
import std.result.{Result, Err};

[#Clone]
struct Name { public string text = ""; }

void Main(string[] args) {
    (Name, int) a = (new Name { text = "a" }, 1);
    mut var b = a.Clone();
    b.Item1.text = "b";
    Result<int, string> r = new Err<string>("failed");
    Result<int, string> copy = r.Clone();
    string shown = copy is Err<string> e ? e.Error : "ok";
    Console.WriteLine($"{b.Item1.text} {a.Item1.text} {shown}");
}
```

`[#Clone]` does not change what an assignment means: without `[#Copy]` the type still moves. A type with `[#Clone]` may also list `ICloneable<T>`, so that generic code with `where T : ICloneable<T>` and interface values can call its `Clone()`. A clone of a structure of any depth (a chain of a million objects through a field of their own class) needs only a bounded C stack: the generated code does not recurse into objects, lists and arrays, it works through a list of what is left to clone. Not supported yet: `[#Clone]` on a class with a base class or derived classes, and a dictionary, set, queue, stack or table field in a type with `[#Clone]`.

## Equality, hashes and text: `[#Equals]`, `[#Hash]`, `[#Format]`

Three more macros write members from the fields of a class, struct, union or record, at compile time: nothing is looked up while the program runs. They combine with each other and with `[#Clone]`, each on a line of its own before the type. The macro `[#Record]` ([Records](Syntax-Declarations.md#33-records-record)) writes the work of `[#Equals]` and `[#Format]` itself, together with the constructor from its parameters, and takes `[#Hash]` beside it.

- `[#Equals]` writes `Equals(in T other)` and the operators `==` and `!=`. Two values are equal when every stored field is equal, in declaration order; two union values when they hold the same case and its values are equal. A string compares by its text, a `decimal` by its value (`1.0m` equals `1.00m`), an optional when both are null or both hold equal values, and a list, an array or a tuple element by element. A real number compares as `==` does, except that `NaN` equals `NaN`, so that a value is always equal to itself. With `[#Equals]` a class compares by value; a class without it keeps comparing by identity (the same object).
- `[#Hash]` writes `GetHashCode()`, which mixes the hashes of the same fields. It needs `[#Equals]` on the same type (a record and a union have equality already), so equal values always have equal hashes. The hash of a string, like the hash of a dictionary key, depends on a seed chosen when the program starts, so a hash is the same within one run but may differ between runs.
- `[#Format]` writes `ToString()`. A struct, class or record gives its name and its public fields, `Point { X = 1, Y = 2 }`; a field that is not public is left out, and a type without public fields gives `Empty { }`. A string is written as it is, without quotes, a null optional as nothing, a list or an array as `[1, 2]`, a tuple as `(1, x)`, and a union as the text of the case it holds. An interpolation `$"{p}"`, a `+` with a string and `Console.WriteLine(p)` use it.

```nz output="True False True\nPoint { x = 1, y = 2 }\nLine { From = Point { x = 1, y = 2 }, To = Point { x = 3, y = 4 }, Label = a \"b\" }\n2 one\n"
package main;

import std.io.Console;
import std.collections.Dictionary;

[#Copy]
[#Equals]
[#Hash]
[#Format]
struct Point {
    public int x;
    public int y;
}

[#Equals]
[#Format]
class Line {
    public Point From { get; init; } = new Point();
    public Point To { get; init; } = new Point();
    public string Label { get; init; } = "";
}

void Main(string[] args) {
    Point p = new Point { x = 1, y = 2 };
    Point q = new Point { x = 1, y = 2 };
    Line a = new Line { From = p, To = new Point { x = 3, y = 4 }, Label = "a \"b\"" };
    Line b = new Line { From = q, To = new Point { x = 3, y = 4 }, Label = "a \"b\"" };
    Console.WriteLine($"{p == q} {p != q} {a == b}");
    Console.WriteLine(p);
    Console.WriteLine(a);
    mut Dictionary<Point, string> names = new Dictionary<Point, string>();
    names[p] = "one";
    names[new Point { x = 3, y = 4 }] = "two";
    Console.WriteLine($"{names.Count} {names[q]}");
}
```

A type with `[#Copy]`, `[#Equals]` and `[#Hash]` can be a `Dictionary` key and a `HashSet` element, and a type with `[#Equals]` can be found in a `List<T>` with `Contains`, `IndexOf` and `Remove`. The table keeps a copy of each key it stores, so a key type without `[#Copy]` is refused (NZ4494):

~~~nz error="a `Dictionary` key of type `Spot`, which does not copy"
package main;

import std.collections.Dictionary;

[#Equals]
[#Hash]
struct Spot {
    public int row;
    public int column;
}

void Main(string[] args) {
    var names = new Dictionary<Spot, string>();
}
~~~

A type that holds a string, an object, a list or an array cannot be `[#Copy]`, so it is no key: use a `string` or an id for the key instead.

Each field must have what the macro needs: the values above, or a type that has the macro too. A type may also write the member itself and implement `IEquatable<T>` (`bool Equals(in T other)`) or `IFormattable` (`string ToString()`); a macro then calls it for a field of that type, and `IFormattable` is enough for `$"{x}"` and `Console.WriteLine(x)`. A generated hash needs fields with `[#Hash]`. A field that does not have it is refused at the macro, with its name:

~~~nz error="cannot derive `Equals` for `Order`: field `customer` of type `Customer` is not `Equals`"
package main;

class Customer {
    string name = "";
}

[#Equals]
class Order {
    Customer customer = new Customer();
    int count;
}

void Main(string[] args) { }
~~~

`[#Format]` checks only the public fields, as only they are written. `[#Hash]` without `[#Equals]` is refused with a message that names the fix, and a type that has a macro write a member and also writes it (`Equals`, `==`, `GetHashCode` or `ToString`) is refused: one of them must go. A generic type is checked for each instance where it is used, as for `Clone()`: `Pair<int> == Pair<int>` is fine, `Pair<C>` with a class `C` that is not `Equals` is refused at the `==`. Comparing, hashing or writing a structure of any depth needs only a bounded C stack, as a clone does. `[#Equals]` of plain data also works in a program built with `--no-runtime`; `[#Hash]` and `[#Format]` need the runtime. Not supported yet: these macros on a class with a base class or derived classes, and a hash or text of a function value, a handle, a pointer or an `Id<T>`. JSON comes from `[#Json]`, below.

## JSON: `[#Json]`

`[#Json]` writes the JSON form of a class, struct, union or record at compile time, from its fields: nothing is looked up while the program runs, and a value is read straight into its fields, without a tree in between. It combines with the other macros, each on its own line. It adds four members:

- `string ToJson()`: the compact JSON text of the value, with no spaces.
- `void WriteJson(ref StringBuilder builder)`: the same text appended to a builder, without making a string for it.
- `static T FromJson(string json)`: the value of a JSON text. Bad input throws `FormatException`, whose message names the error and its place, such as: missing field `Y` at line 1, column 1 (byte 0).
- `static bool TryFromJson(string json, out T? value)`: whether the text was read, with the value in `value`, or null for bad input.

A struct, class or record is a JSON object of its public fields, under their names as written (`Name` stays `Name`), in declaration order. A field that is not public is never written or read. The values are written as follows:

- integers, `float` and `double` as numbers; a real number as its shortest text that reads back to the same value. `NaN` and the infinities have no JSON form: writing one throws `ArgumentException`.
- `decimal` as a number with its exact digits (`1.50`).
- `bool` as `true` or `false`, a `string` as a JSON string, a `char` as a string of one character.
- an enum as the name of its member, `"Green"`; a value without a name throws `ArgumentException`.
- a null optional as `null`; a `List<T>` or an array as `[...]`; a `Dictionary<string, T>` as an object, in the order the keys were added; a `Box<T>` as its value.
- a union as an object with one member named by the case's type: `{"Point":{"X":1,"Y":2}}`, `{"int":7}`.

```nz output="{\"Name\":\"svc\",\"Port\":8080,\"Tags\":[\"a\",\"b\"],\"Mode\":\"High\",\"Timeout\":null,\"Ratio\":0.25}\nsvc 8080 2\n{\"Name\":\"default\",\"Port\":1,\"Tags\":[],\"Mode\":\"Low\",\"Timeout\":30,\"Ratio\":0.5}\n"
package main;

import std.io.Console;
import std.collections.List;

enum Level { Low, High }

[#Json]
class Config {
    public string Name { get; set; } = "default";
    public int Port { get; set; }
    public List<string> Tags { get; set; } = new List<string>();
    public Level Mode { get; set; } = Level.Low;
    public int? Timeout { get; set; }
    public double Ratio { get; set; } = 0.5;
}

void Main(string[] args) {
    mut Config c = new Config { Name = "svc", Port = 8080, Mode = Level.High, Ratio = 0.25 };
    c.Tags.Add("a");
    c.Tags.Add("b");
    string text = c.ToJson();
    Console.WriteLine(text);
    Config back = Config.FromJson(text);
    Console.WriteLine($"{back.Name} {back.Port} {back.Tags.Count}");
    Config d = Config.FromJson("{ \"Port\": 1, \"Timeout\": 30, \"Other\": [true, null] }");
    Console.WriteLine(d.ToJson());
}
```

Reading follows the JSON standard strictly: no comments, no trailing commas, no `NaN`, the escapes of the standard (a `\u` surrogate pair becomes one character), no raw control characters in a string, no byte order mark, and nothing but white space after the value. A field the type does not have is skipped, a field written twice is an error, and so is a missing field, unless it has an initializer (it keeps the initializer's value) or is optional (it is null). An integer field takes a number without a fraction or an exponent, within its type's range; a `decimal` field keeps up to 28 digits after the point and rounds the rest, as `decimal.Parse` does. Arrays and objects nest at most 512 levels deep in a text that is read, so a hostile text cannot exhaust the stack; writing has no such limit.

~~~nz output="number out of range for `byte` at line 1, column 15 (byte 14)\nnot read\n"
package main;

import std.io.Console;

[#Json]
struct Pixel {
    public byte r;
    public byte g;
}

void Main(string[] args) {
    try {
        Pixel p = Pixel.FromJson("{\"r\": 1, \"g\": 300}");
    } catch (FormatException e) {
        Console.WriteLine(e.Message);
    }
    Console.WriteLine(Pixel.TryFromJson("{\"R\": 1}", out Pixel? q) ? "read" : "not read");
}
~~~

Each public field must have a JSON form: the values above, or a type with `[#Json]`. A field without one is refused at the macro, with its name; so is a dictionary whose keys are not strings, as the names of a JSON object are strings. A field that is not public needs a value without JSON: an initializer, or a type whose zero is a value (a number, `bool`, `char`, an enum, `decimal`, `string`, an optional, or a struct of them). Reading runs no constructor, and an object that was read to its end runs its `Dispose` like any other.

~~~nz error="cannot derive `Json` for `Line`: field `Ends` of type `(int, int)` is not `Json`"
package main;

[#Json]
class Line {
    public (int, int) Ends { get; set; } = (1, 2);
}

void Main(string[] args) { }
~~~

A generic type is checked for each instance where it is used, as for the other macros. A type with `[#Json]` that declares one of its four members is refused. `[#Json]` needs the runtime, so a program built with `--no-runtime` cannot use it. Not supported yet: `[#Json]` on a class with a base class or derived classes, tuples, sets and the other collections, and a name for a field other than its own.

## Moving out of a field

A field can be moved out of a variable the function owns: the variable is then **partly moved**. Its other fields stay usable, and when it is dropped only what is left is freed; the variable as a whole, and the moved field, cannot be used until the field gets a new value. A field can also be taken out of a value just returned (`Make().I`, `Find()?.I`): what is left of that value is freed at the end of the statement.

```nz output="3 0\n"
package main;

import std.io.Console;

class Inner {
    public int N { get; set; }
}

class Outer {
    public Inner I { get; set; } = new Inner();
    public Inner J { get; set; } = new Inner();
}

void Main(string[] args) {
    mut Outer o = new Outer();
    o.I.N = 3;
    Inner i = o.I;
    Console.WriteLine($"{i.N} {o.J.N}");
}
```

A field of `this` can be moved out by a method that changes its object (`mut`), and a field of a `ref` parameter, or the whole value behind it, by any function, when the function puts a value back: the caller still owns the object and gets it back whole. The place must hold a value again before every `return`, and before anything that may throw, since an exception hands the object back to the caller too. Until then the object cannot be used as a whole:

```nz output="3 2 True\n"
package main;

import std.io.Console;

class Node {
    public int Value { get; set; }
    public Node? Next { get; set; }
}

class Stack {
    public Node? Head { get; set; }

    public mut void Push(int v) {
        mut Node n = new Node { Value = v };
        n.Next = Head;
        Head = n;
    }

    public mut Node? Pop() {
        Node? top = Head;
        Head = null;
        if (top is Node t) {
            mut Node n = t;
            Head = n.Next;
            n.Next = null;
            return n;
        }
        return null;
    }
}

void Main(string[] args) {
    mut Stack s = new Stack();
    s.Push(1);
    s.Push(2);
    s.Push(3);
    Node? top = s.Pop();
    Console.WriteLine($"{top?.Value} {s.Head?.Value} {top?.Next == null}");
}
```

A call that may throw while the field is out is refused:

```nz error="is moved out of a borrowed value while an exception may leave the function"
package main;

class Node {
    public int Value { get; set; }
}

void Check(int n) {
    if (n < 0) {
        throw new Exception("negative");
    }
}

class Holder {
    public Node Body { get; set; } = new Node();

    public mut Node Swap(Node next) {
        Node old = Body;
        Check(next.Value);
        Body = next;
        return old;
    }
}

void Main(string[] args) { }
```

The same rule holds for a `ref` parameter and for an `out` parameter whose value was moved out: the function writes the caller's own variable, and a `catch` or `finally` of the caller can read it after the exception, so it must hold a value again before anything that may throw.

`Mem` of `std.memory` puts the new value in at the moment it takes the old one: `Mem.Replace(ref place, value)` gives back what `place` held, `Mem.Take(ref place)` leaves an optional place null and gives back what it held, and `Mem.Swap(ref a, ref b)` swaps two places:

```nz output="1 True 2 0\n20 10\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.Mem;

class Node {
    public int Value { get; init; }
}

class Holder {
    Node? head;
    List<Node> items = new List<Node>();

    public Holder(Node head) {
        this.head = head;
    }

    public bool Empty => head == null;
    public int Count => items.Count;

    public mut void Add(Node n) => items.Add(n);

    public mut Node? Pop() => Mem.Take(ref head);

    public mut List<Node> Drain() => Mem.Replace(ref items, new List<Node>());
}

void Main(string[] args) {
    mut Holder h = new Holder(new Node { Value = 1 });
    h.Add(new Node { Value = 2 });
    h.Add(new Node { Value = 3 });
    Node? n = h.Pop();
    List<Node> taken = h.Drain();
    Console.WriteLine($"{n?.Value} {h.Empty} {taken.Count} {h.Count}");
    mut int a = 10;
    mut int b = 20;
    Mem.Swap(ref a, ref b);
    Console.WriteLine($"{a} {b}");
}
```

What is behind any other borrow cannot be moved out (a field of `this` in a method that does not change its object, of an `in` parameter, of a pattern variable that borrows), nor a field of a value whose type has a `Dispose` method, which needs the whole value when it is dropped. A list keeps owning its elements, so an element cannot be moved out either:

```nz error="cannot move out of a collection element"
package main;

import std.collections.List;

class Inner {
    int n;
}

void Take(Inner i) { }

void Main(string[] args) {
    mut List<Inner> l = new List<Inner>();
    l.Add(new Inner());
    Take(l[0]);
}
```

Lend it with `in`, copy the values you need, or take it out of the list with `TakeAt`, which removes the element and gives it to the caller (an index out of range throws `ArgumentOutOfRangeException`):

```nz output="1 2\n"
package main;

import std.io.Console;
import std.collections.List;

class Inner {
    public int N { get; set; }
}

void Take(Inner i) {
    Console.Write($"{i.N} ");
}

void Main(string[] args) {
    mut List<Inner> l = new List<Inner>();
    l.Add(new Inner { N = 1 });
    l.Add(new Inner { N = 2 });
    Take(l.TakeAt(0));
    Console.WriteLine(l.Count + 1);
}
```

### Reading an element through an alias

`var t = l[i];` (or `Token t = l[i];`) where the element is an object of a class does not move it: `t` is a **read-only alias** of the element, which the collection keeps owning (it reads the same element in place). This works for list, array and dictionary elements, also through fields and `in` or `ref` parameters. No count changes and nothing is freed when `t` ends. A type written for the variable must be the element's own type, a base class of it or an interface it implements. An element does not become a union or a `T?` this way (NZ2035); lend it with `in` to a function that takes one (`F(in l[i])`).

```nz output="2 b\n"
package main;

import std.io.Console;
import std.collections.List;

class Token {
    public int Kind { get; set; }
    public string Text { get; set; } = "";
}

void Main(string[] args) {
    mut List<Token> tokens = new List<Token>();
    tokens.Add(new Token { Kind = 1, Text = "a" });
    tokens.Add(new Token { Kind = 2, Text = "b" });
    var t = tokens[1];
    Console.WriteLine($"{t.Kind} {t.Text}");
    tokens.Clear();
}
```

The alias is a borrow of the element for reading, which lasts until its last use. While it is still used later, anything that may change the collection or what holds it is an error (`Add`, `Remove`, `Clear`, `l[i] = ...`, replacing or moving `l` or its owner, passing it by `ref`, a method of the owner that changes it (see below), on any path, in a loop's next iteration, a `defer` or a `when` guard). After its last use the collection may change:

```nz error="while it is borrowed for reading"
package main;

import std.io.Console;
import std.collections.List;

class Token {
    public int Kind { get; set; }
}

void Main(string[] args) {
    mut List<Token> tokens = new List<Token>();
    tokens.Add(new Token());
    var t = tokens[0];
    tokens.Add(new Token());
    Console.WriteLine(t.Kind);
}
```

A method that changes its object (a `mut` method, or a `set` accessor) borrows the whole object for writing while it runs, so it cannot be called while an alias of one of the object's collections is still used later. Different fields of one variable are borrowed apart (`a.X` and `a.Y`, and properties that only return a field), but a method call is not. So a parser keeps the values it needs from a token before it moves on:

```nz error="while it is borrowed for reading"
package main;

import std.io.Console;
import std.collections.List;

class Token {
    public int Kind { get; set; }
}

class Parser {
    public List<Token> Tokens { get; set; } = new List<Token>();
    public int Pos { get; set; }

    public mut void Advance() { Pos++; }

    public mut void Run() {
        var t = Tokens[Pos];
        Advance();
        Console.WriteLine(t.Kind);
    }
}

void Main(string[] args) {
    mut var p = new Parser();
    p.Tokens.Add(new Token { Kind = 1 });
    p.Tokens.Add(new Token { Kind = 2 });
    p.Run();
}
```

```nz output="1 2\n"
package main;

import std.io.Console;
import std.collections.List;

class Token {
    public int Kind { get; set; }
}

class Parser {
    public List<Token> Tokens { get; set; } = new List<Token>();
    public int Pos { get; set; }

    public mut void Advance() { Pos++; }

    public mut void Run() {
        var t = Tokens[Pos];
        int kind = t.Kind;
        Advance();
        Console.WriteLine($"{kind} {Tokens[Pos].Kind}");
    }
}

void Main(string[] args) {
    mut var p = new Parser();
    p.Tokens.Add(new Token { Kind = 1 });
    p.Tokens.Add(new Token { Kind = 2 });
    p.Run();
}
```

A method of an interface, and a default member a type takes from one, changes its object when it is written `mut`. Such a method is not called through a `Shared<T>` or `Arc<T>` handle, which reaches its object for reading only; through the `BorrowMut()` of a `RefCell<T>`, the cell checks the call when the program runs.

It is read-only, as an `in` parameter: `t.Kind = 1`, `t.Kind++`, a method that changes `t`, `ref` of `t` or of its parts, and assigning `t` are refused (change the element through the collection after the last use of `t`). The same holds for a variable that reads the element through `t`: a pattern variable (`t is Token x`, a `switch` case), or the variable of a `foreach` over a part of `t`. It cannot be moved either (`return t`, `other = t`, `l.Add(t)`, a by-value argument); pass it with `in`. Returning an element (`Token Cur(in List<Token> l, int i) { return l[i]; }`) stays refused: use the alias inside the function, or return a copy of the values you need.

Not aliases (the earlier error stays): an element of an owned struct type, an element of a temporary collection, a declared type that is neither the element's own nor a base class or an interface of it (`Token? t = l[0]` for a `List<Token>`, or a union that has `Token` as a case), and a choice between elements (`c ? l[0] : l[1]`). An element inside a `Shared<T>` object is refused (`not supported yet`).

## Tuples

A tuple is copied when all its elements are copied (numbers, `bool`, `char`, `string`, enums, `Shared<T>` and `Arc<T>` handles, `[#Copy]` structs and unions, and tuples of those). A tuple that holds an element that moves, such as `(int, C)` with a class `C` or a struct without `[#Copy]`, moves too: it **moves and is freed as a whole**. Building it moves the owned elements in, `var u = t;` moves it, and when its owner leaves scope every owned element is freed once.

An element can be moved out of a tuple a variable owns, as a field can: the tuple is then partly moved, and it cannot be used as a whole until the element gets a new value. An element can also be taken out of a tuple just returned (`Make().Item1`, `Find()?.Item1`); the rest of the tuple is freed at the end of the statement. Lend an element with `in`, read its numbers, or deconstruct the whole tuple with `var (a, b) = t;`, which moves the tuple and gives each name its element. A discarded owned element (`var (n, _) = t;`) is freed at the end of that statement. `t.Item1` and a named `t.x` are the same place, so they cannot be lent twice. Assigning an element, `t.Item2 = new C();`, moves the new value in and frees the old one. A function that captures a tuple (a local function) only reads it.

```nz error="use of moved value"
package main;

class C {
    int n;
}

void Main(string[] args) {
    var t = (1, new C());
    C c = t.Item2;
    var u = t;
}
```

```nz output="0 1\n"
package main;

import std.io.Console;
import std.diag.Diag;

class C {
    int n;
}

void Main(string[] args) {
    long start = Diag.LiveObjects();
    {
        var (n, _) = (1, new C());
        Console.Write($"{Diag.LiveObjects() - start} ");
        var t = (2, new C());
        Console.WriteLine($"{t.Item1 - n}");
    }
}
```

## Unions

A union (guide section [1.4.12](../01-basic-data-structures.md#1412-union)) copies when its declaration says [`[#Copy]`](#copying-and-moving-copy), which needs cases that all copy as plain data. Any other union is moved as a whole, like a struct: assigning it or passing it without a modifier moves it, and dropping it drops only the case it holds (through the same worklist as every other drop).

A `switch` or an `is` borrows the union it tests, and a binding (`Cat c`) borrows the case: it can be read, but not changed. A plain `is` over a local that is not used again gives the case away, so it can be moved (`if (p is Cat c) { cats.Add(c); }`); a `switch` only lends it. `ref Cat c` borrows the case for writing. The union must then be in a place that may change, and the change is seen through the union:

```nz output="1 3\n"
package main;

import std.io.Console;
import std.diag.Diag;
import std.collections.List;

class Cat { public List<int> Toys { get; set; } = new List<int>(); }
class Dog { }

union Pet(Cat, Dog);

void Main(string[] args) {
    mut Pet p = new Cat();
    if (p is ref Cat c) {
        c.Toys.Add(1);
    }
    Pet q = p;
    int n = q switch {
        Cat c => c.Toys.Count,
        Dog => 0,
    };
    Console.WriteLine($"{n} {Diag.LiveObjects()}");
}
```

(The three live objects are `args`, the `Cat` and its list.)

~~~nz error="cannot move out of `c`"
package main;

class Cat { }
class Dog { }

union Pet(Cat, Dog);

Cat Take(Pet p) {
    return p switch {
        Cat c => c,
        _ => new Cat(),
    };
}

void Main(string[] args) {
    Cat c = Take(new Cat());
}
~~~

A value made on the spot that a `switch` or `is` tests lives until the end of its statement (see "Freed at scope exit"). A method of a union receives `this` borrowed, as a struct's method does. It cannot change which case the union holds, or a part of that case, through `this`, also when it is written `mut`; write a function that takes the union by `ref`, `void Feed(ref Pet p)`, and test `p` there.

A `switch` binding only borrows the payload of a `Result` (guide section [6.2](../06-exceptions-and-error-handling.md#62-handling-errors)): it reads `ok.Value` but cannot take it. The `?` operator moves the payload out of a `Result` the function owns (see [`?` leaves the function like `return`](#-leaves-the-function-like-return)).

### What a pattern variable may do

A pattern variable names the part it matched and only reads it. One word in front of the type changes that:

| Pattern | The variable |
|---|---|
| `p is Cat c` | reads the value it matched |
| `p is ref Cat c` | borrows the value for writing; `p` must be a place that may change |
| `p is mut Cat c` | is a variable of its own: a copy of a value that copies, any other value taken over from `p` |

Over a variable only `is mut` takes the value, and only from a local of this function (or a field of one) that is not used again. A `case mut` or an arm with `mut`, a by-value parameter, a part, a type with `Dispose` and a struct that owns something do not take it (NZ4920); for a parameter write `var own = p;` first and test `own`. Over a value made on the spot `mut` always works.

The words stand in every pattern that names a variable: `case ref Cat c:`, `ref Cat c => ...` in an arm, and `ref var` for a part, as in `{ Toys: ref var t }` and `(_, ref var a)`.

```nz output="2 1\n9\n"
package main;

import std.io.Console;

void Main(string[] args) {
    mut int? best = 1;
    if (best is mut int own) {
        own += 1;
        Console.WriteLine($"{own} {best}");
    }
    if (best is ref int n) {
        n = 9;
    }
    Console.WriteLine($"{best}");
}
```

Writing through a plain pattern variable is an error, whatever type it has:

~~~nz error="`c` is a pattern variable, which only reads the value it matched"
package main;

import std.collections.List;

class Cat { public List<int> Toys { get; set; } = new List<int>(); }
class Dog { }

union Pet(Cat, Dog);

void Main(string[] args) {
    mut Pet p = new Cat();
    if (p is Cat c) {
        c.Toys.Add(1);
    }
}
~~~

**A `ref` variable of a narrower type.** In `pet is ref Dog d` with a `mut Animal pet`, the place holds an `Animal`, and `d` reaches it as a `Dog`. Its parts can be written (`d.Name = "rex"`) and its `mut` methods called. `d` itself cannot be assigned or passed by `ref` (NZ4921), because the place holds an `Animal`, not only a `Dog`: assign `pet` itself. The same holds for the case of a union. On an optional, `best is ref int n` may assign `n`, as above.

### Pattern variables at depth

A variable inside a property or positional pattern (`{ A: var a }`, `(_, var c)`, `{ A: { X: var x } p }`) borrows the member it matched, as a case binding borrows its case, until its last use. Replacing that member or the value that holds it, or changing a field inside it, is an error while the variable is still used later. A class or a handle is borrowed, a value that copies is copied, a string gets a count of its own (it survives the replacement of its member), and a struct that owns something or holds a cell is read where it is stored. Such a struct inside a list element is not supported yet. A `when` guard runs after the variables are set. It cannot move, replace or change the value its `switch` tests (the later arms still test it), and a write through a designation (`ref P { A: var a } q`, then `q.A = ...`) counts as a write through the tested variable. `ref var` borrows the member for writing:

```nz output="2\n"
package main;

import std.io.Console;
import std.collections.List;

void Main(string[] args) {
    mut var t = (1, new List<int>());
    if (t is (_, ref var a)) {
        a.Add(5);
        a.Add(6);
    }
    Console.WriteLine(t.Item2.Count);
}
```

Replacing a member while its variable is still used later is an error:

```nz fragment error="while it is borrowed"
mut var t = (1, new List<int>());
if (t is (_, var a)) {
    t.Item2 = new List<int>();
    Console.WriteLine($"{a.Count}");
}
```

### A pattern variable can take the value over

When `x is T v` tests a variable the function owns, and `x` is not used again before it gets a new value, `v` takes the value over: `x` is moved into `v`, which owns it from then on: it may move it on, and the value is dropped with `v`, not with `x`. When `x` is still used later, `v` borrows it for reading, as above:

```nz output="rex 1\n"
package main;

import std.io.Console;
import std.collections.List;

class Animal { }

class Dog : Animal {
    public string Name { get; set; } = "rex";
}

void Main(string[] args) {
    mut Animal pet = new Dog();
    mut var kennel = new List<Dog>();
    if (pet is Dog d) {
        pet = new Animal();
        Console.Write(d.Name);
        kennel.Add(d);
    }
    Console.WriteLine($" {kennel.Count}");
}
```

`v` only reads what it took over, as any variable without `mut` does. `x is mut T v` always gives a variable of its own that may change, and `x` needs no `mut` for it. `x is mut var v` does the same without the type:

```nz output="max\n"
package main;

import std.io.Console;

class Animal { }

class Dog : Animal {
    public string Name { get; set; } = "rex";
}

void Main(string[] args) {
    Animal pet = new Dog();
    if (pet is mut Dog d) {
        d.Name = "max";
        Console.WriteLine(d.Name);
    }
}
```

When the value cannot be taken over, `mut` is an error. Write `ref` to change the value in its place:

~~~nz error="`d` cannot be a variable of its own"
package main;

class Animal {
    public string Name { get; set; } = "";
}

class Dog : Animal { }

void Main(string[] args) {
    Animal pet = new Dog();
    if (pet is mut Dog d) {
        d.Name = "max";
    }
    string name = pet.Name;
}
~~~

A value made on the spot, by `new` or by a call that returns no borrow, has no other owner. So a variable written `mut` owns what it matched there, and it may be moved on, in `is` and in a `switch`, whole or in part, also when the type has a `Dispose`:

```nz output="sum report 2\n"
package main;

import std.io.Console;
import std.collections.List;

class Job {
    public string Name { get; }
    public Job(string name) { Name = name; }
}

Job? Next(int i) {
    return i switch { 0 => new Job("sum"), 1 => new Job("report"), _ => null };
}

void Main() {
    mut var done = new List<Job>();
    for (int i = 0; Next(i) is mut Job job; i++) {
        done.Add(job);
    }
    foreach (var job in done) {
        Console.Write($"{job.Name} ");
    }
    Console.WriteLine(done.Count);
}
```

Without `mut` the variable only reads the value, which ends with its statement (for a loop condition, with its turn):

~~~nz error="cannot move out of `job`"
package main;

import std.collections.List;

class Job { }

Job? Next() => new Job();

void Main() {
    mut var done = new List<Job>();
    if (Next() is Job job) {
        done.Add(job);
    }
}
~~~

The value of a variable is not taken over when it is an argument of the function, when dropping it runs a `Dispose`, or when another borrow of it is still in use. A struct without `[#Copy]` is taken over only when it holds nothing but plain data: numbers, `bool`, `char`, enums, and optionals, tuples and structs of these. A struct that holds anything else, such as a string, a handle, an object or a list, is read where it is stored. In all these cases a variable without `mut` borrows.

## Arrays and lists made from their elements

`new T[] { a, b }`, `new[] { a, b }`, `{ a, b }` and the collection expression `[a, b]` take each element as `Add` does: an owned element (a class object, a list, an array) moves in, and a string or a `Shared<T>` handle is counted. The elements are evaluated left to right, and only then is the array or list made, so an element that stops the program leaves nothing half built. A collection that nothing takes (a temporary argument) is dropped at the end of its statement. An element of another collection still cannot be moved out to build a new one:

```nz error="cannot move out of a collection element"
package main;

class Token {
    int kind;
}

void Main(string[] args) {
    Token[] a = [new Token(), new Token()];
    Token[] b = [a[0]];
}
```

Copy the values you need into a new object, or build the new collection from new objects. Strings and handles have no such limit: `string[] t = [s[0], s[1]];` counts each string.

## Spans are borrowed by the call

An array handed to a `Span<T>` parameter is lent to the call for writing, so the call says `ref`: `Fill(ref a)`. The array must be one that may change, a `mut` variable for instance, and no other argument of the call may use it. An `in Span<T>` parameter borrows the array for reading, `Sum(in a)`, and other `in` arguments may share it. The array is never moved, and it stays with its owner after the call:

```nz output="7 7 0\n"
package main;

import std.io.Console;

void Fill(Span<int> s, int value) {
    for (int i = 0; i < s.Length; i++) {
        s[i] = value;
    }
}

void Main(string[] args) {
    mut int[] a = [1, 2, 3];
    Fill(ref a, 7);
    Fill(ref a[2..], 0);
    Console.WriteLine($"{a[0]} {a[1]} {a[2]}");
}
```

Without the word the call is an error:

~~~nz error="argument 1 of `Clear` is a `Span<int>`, which `Clear` can write through, so the call must say so"
package main;

void Clear(Span<int> s) {
    s[0] = 0;
}

void Main(string[] args) {
    mut int[] a = [1, 2, 3];
    Clear(a);
}
~~~

`Fill(ref a, 7)` lends the whole array, as `Fill(ref a[..], 7)` does. A list is lent with a range, `Fill(ref l[..], 7)`. The declaration of the function decides, not what its body does: a function that only reads takes a `ReadOnlySpan<T>` and is called `Sum(a)`.

A value that nobody else can reach needs no word: `Fill(new int[3], 7)`, `Fill([1, 2], 7)` or the result of a call. The span borrows that temporary, which is freed at the end of the statement.

Two arguments of one call cannot share an array when one of them may write it:

```nz error="cannot borrow"
package main;

void Copy(Span<int> to, in Span<int> from) { }

void Main(string[] args) {
    mut int[] a = [1, 2, 3];
    Copy(ref a, in a);
}
```

Inside the function, a span parameter follows the rules of the array it views: an element of owned type cannot be moved out (assigning an element drops the old one), a `foreach` over the span borrows it, and an `in Span<T>` is read-only. A lambda that is kept (stored, returned, or passed to a function that keeps it) cannot capture a span; to keep the values, copy the elements into an array or a list and capture that. A span can also be held in a variable, returned, or kept in a `ref struct`: see [Views](#views-readonlyspant-spant-and-str). A span over storage inside a `Shared<T>` or `Arc<T>` object is not supported yet: the run-time lend checks of shared objects work per call argument, not per span.

`params` arguments move into the array made for them, as into a by-value parameter: a variable passed as one of them cannot be used afterwards. For a `params Span<T>` that array is a temporary, freed with its elements at the end of the statement; a `params T[]` array is the callee's. One array given for a `params Span<T>` is lent, not moved, so the call says `ref`: `Sum(ref a)`.

~~~nz error="use of moved value `c`"
package main;

class C {
    public int N { get; set; }
}

int Count(params Span<C> cs) {
    return cs.Length;
}

void Main(string[] args) {
    var c = new C();
    int n = Count(c, new C());
    int k = c.N;
}
~~~

A spread element `..e` in a collection expression only reads `e`: its elements are copied (strings and handles are counted), so `e` keeps them. An `e` whose elements are owned cannot be spread. `a?[i]` reads an element and moves nothing; an owned element cannot be moved out of it, as with `a[i]`.

## Borrowing: `in` and `ref`

A borrow lends a value without moving it: `in` borrows it for reading, `ref` for reading and writing, and the owner keeps it. A parameter declared `in` or `ref` borrows its argument for the call. The receiver of a method call, a pattern variable, an alias of an element, the loop of a `foreach` and a lambda that works on the variables around it borrow too.

**A borrow lasts until its last use.** The compiler checks each function on its own, along every path through it (the next iteration of a loop, a `break`, a `return`, the paths an exception takes): from where a borrow is made to the last place it is used. While a borrow for reading is in use, the value it borrows cannot be changed, moved or dropped; while a borrow for writing is in use, the value cannot be used in any other way. After the last use the value is free again. The borrow of an argument ends when the call returns.

```nz output="0\n1\n"
package main;

import std.io.Console;

class Counter {
    public int Count { get; set; }
}

void Show(in Counter c) {
    Console.WriteLine($"{c.Count}");
}

void Bump(ref Counter c) {
    c.Count += 1;
}

void Main(string[] args) {
    mut var c = new Counter();
    Show(in c);
    Bump(ref c);
    Show(in c);
}
```

Writing through an `in` parameter is an error. An `in` parameter is a read-only **reference**, also for a value type such as `int` or a struct: the callee reads the caller's storage, not a copy, so a change made to that storage during the call by other means is seen through the parameter (except for `in string` and `in string?`, which hold a copy of their own; see [Strings](#strings)). In tier-1 code the borrow rules leave only one such means, an `unsafe` callee writing a static it also received by `in`: with `static mut int counter = 1;` and `unsafe void Bump(in int n) { counter = 2; Console.WriteLine($"{n} {counter}"); }`, `unsafe { Bump(in counter); }` prints `2 2`. A [cell](#changing-a-value-through-a-read-only-path-cellt-and-refcellt) inside a [shared object](#shared-objects) can be changed through another handle:

```nz output="2\n"
package main;

import std.io.Console;
import std.memory.Cell;
import std.memory.Shared;

class Box {
    public Cell<int> N { get; set; } = new Cell<int>(1);
}

void Show(in Cell<int> n, Shared<Box> other) {
    other.N.Set(2);
    Console.WriteLine($"{n.Get()}");
}

void Main(string[] args) {
    var b = new Shared<Box>(new Box());
    Show(in b.N, b);
}
```

An optional value-type `in` parameter (`in int? n`) is still passed as a copy, and an `in string` holds a copy of its own (see [Strings](#strings)).

A borrow can never outlive its owner: a borrow of a local cannot be returned or kept where the caller can reach it, and the error says where the value is dropped while still borrowed. A borrow can also be the type of a local, a return value or a field of a `ref struct` (`in T` and `ref T`, with lifetimes named by `life` and `on`). A local declared `in` or `ref` reads or writes the place it borrows, as a parameter does, and a function that returns `ref T` gives the caller a place to write. An element of an array or of a list can be borrowed with `in` or `ref`; the borrow holds the whole array or list, so while it is used the list cannot grow and no other borrow can write it:

```nz output="12\n7\n"
package main;

import std.collections.List;
import std.io.Console;

ref int Last(ref List<int> items) {
    return ref items[items.Count - 1];
}

void Bump(ref int n) {
    n += 1;
}

void Main(string[] args) {
    mut var items = new List<int>();
    items.Add(5);
    items.Add(10);
    Bump(ref items[1]);
    Last(ref items) += 1;
    ref int first = ref items[0];
    first = 6;
    Console.WriteLine(items[1]);
    in int f = in items[0];
    Console.WriteLine(f + 1);
}
```

### Optional borrows

An optional borrow is a borrow that may be absent: it holds either a borrow or `null`. It is not the same as a borrow of a value that may be absent, which is always there and reaches a place that holds a value or `null`. The two are written apart:

- `(in T)?` and `(ref T)?` are optional borrows. The parentheses say that the `?` belongs to the borrow; they are written only directly before `?` (NZ0516).
- `in T?` and `ref T?` borrow a `T?`, in every position: a local, a field, a return type and a parameter alike.

Storing `null`, a borrow of a `T` or an optional borrow where `in T?` is written is an error that names `(in T)?` (NZ4500).

```nz output="7\nTrue\n"
package main;

import std.collections.List;
import std.io.Console;

class Node {
    public int V { get; set; }
}

(in Node)? Find(in List<Node> l, int v) {
    foreach (in Node n in l) {
        if (n.V == v) return in n;
    }
    return null;
}

void Main(string[] args) {
    mut var l = new List<Node>();
    l.Add(new Node { V = 7 });
    (in Node)? hit = Find(in l, 7);
    Console.WriteLine(hit!.V);
    Console.WriteLine(Find(in l, 8) == null);
}
```

A method called with `?.` that returns a borrow of a value that moves, such as a class object, a list or a struct without `[#Copy]`, gives an optional borrow: absent when the object is, else a borrow of what the method returned, which keeps the object borrowed while it is used. A borrow of a value that copies (a number, a string, a `[#Copy]` struct) is copied into an ordinary optional instead.

An optional borrow is tested with `== null`, `!= null` or the pattern `{ }`, as in `if (Find(in l, 7) is { } hit)`; after that it is read as the value itself. A pattern with a type or with members does not apply to it (NZ1263).

### Borrows where values go

A borrow is a type, so it goes where a value of its type goes. Four places matter most: the result of a call, the variable of a `foreach`, the two arms of `?:` and `??`, and the result of an indexer or a property. In each of them the rule is the same. Where a borrow can be kept, in a local declared `in` or `ref`, in a `var` (for reading), in a `return` of a function that returns a borrow, or in a field of a `ref struct`, the borrow stays a borrow and the borrow checker keeps its owner borrowed while it is used. Where a value is read, as in `string s = ...`, an argument passed by value or an operator, the place is read and its value copied.

A call of a function that returns a borrow is such a borrow. `var longest = Longest(in names);` keeps `names` borrowed while `longest` is used; `string kept = Longest(in names);` copies the string, so `names` can change afterwards:

```nz output="grace\ngrace\n"
package main;

import std.collections.List;
import std.io.Console;

in string Longest(in List<string> names) {
    mut int best = 0;
    for (int i = 1; i < names.Count; i++) {
        if (names[i].Length > names[best].Length) {
            best = i;
        }
    }
    return in names[best];
}

void Main(string[] args) {
    mut var names = new List<string>();
    names.Add("ada");
    names.Add("grace");
    var longest = Longest(in names);
    Console.WriteLine(longest);
    string kept = Longest(in names);
    names.Add("barbara");
    Console.WriteLine(kept);
}
```

Changing `names` while `longest` is still used is an error:

~~~nz error="cannot borrow `names` for writing while it is borrowed for reading"
package main;

import std.collections.List;
import std.io.Console;

in string First(in List<string> names) {
    return in names[0];
}

void Main(string[] args) {
    mut var names = new List<string>();
    names.Add("ada");
    var first = First(in names);
    names.Add("grace");
    Console.WriteLine(first);
}
~~~

**A variable that keeps a borrow says whether it writes.** `ref var x = ref F(ref a);` keeps the borrow for writing: a change of `x` is a change of the place that `F` returned. `in var x = in F(in a);` keeps one for reading. The type may stand in place of `var`: `ref int x = ref F(ref a);`. A plain `var x = F(ref a);` keeps the borrow too, but only reads through it. With the type written out, `int x = F(ref a);` copies the value (for a type that copies), and `mut int x = F(ref a);` makes a copy that can change:

```nz output="1 9 5 9\n"
package main;

import std.io.Console;
import std.collections.List;

ref int Last(ref List<int> items) {
    return ref items[items.Count - 1];
}

void Main(string[] args) {
    mut List<int> l = [3, 1];
    var seen = Last(ref l);
    Console.Write($"{seen} ");
    ref var last = ref Last(ref l);
    last = 9;
    mut int copy = Last(ref l);
    Console.Write($"{copy} ");
    copy = 5;
    Console.WriteLine($"{copy} {l[1]}");
}
```

Writing through the plain `var` is an error:

~~~nz error="`var last` keeps the borrow that `Last` returns, for reading only"
package main;

import std.collections.List;

ref int Last(ref List<int> items) {
    return ref items[items.Count - 1];
}

void Main(string[] args) {
    mut List<int> l = [3, 1];
    var last = Last(ref l);
    last = 9;
}
~~~

`mut var x = F(ref a);` and `var x = ref a[0];` are errors too (NZ4916), because they do not say whether `x` is the borrow or a variable of its own. Write `ref var x = ref a[0];` for the borrow, `mut int x = a[0];` for a copy. A view is a value of its own type, a `Span<T>`, so `var s = ref a[1..];` is accepted, and `s[0] = 1` writes the element. An optional borrow says `ref` in its type: `mut (ref Node)? n = Find(ref l);`.

`foreach (ref var x in c)` borrows each element where it is stored, for writing, and `foreach (in var x in c)` for reading. A plain `foreach (var x in c)` only reads as well; `in` also makes the loop an error when the elements cannot be borrowed in place. The element type itself may stand in place of `var` (another type is an error, NZ4473, because the borrow reaches the element as it is stored). The loop variable is never an optional borrow and takes no lifetime: `foreach ((ref int)? x in a)` is NZ0517, while `foreach (ref int? x in b)` borrows an element of type `int?`. The collection must keep its elements in places of their own: an array, a `List<T>`, a `Span<T>`, or with `in` a `ReadOnlySpan<T>`. A `ref` loop borrows the collection for writing while it runs, so the collection must be `mut` and the body cannot change it otherwise. A dictionary, a set or a text makes each element for the loop, so a borrowing loop over one is an error (NZ4495); walk it with `foreach (var x in c)`.

`c ? in a : in b` and `c ? ref a : ref b` choose one of two borrows, and keep both owners borrowed while the result is used; `c ? in a : null` is an optional borrow. `??` on an optional borrow gives the borrow when one is present, else its right side: another borrow (`ob ?? in other`), or a copy when the borrowed type is copied, a number or a string for instance (`ob ?? "none"`). For a type that owns something the right side must be a borrow too (NZ4472). `a ?? b` of two optional borrows is an optional borrow, and so is `a ?? null`. A tested optional borrow can be returned, or used as an arm of `?:`, `??` or `switch`. A borrow variable can be rebound by a choice: `r = c ? in a : in b;`. `in (c ? x : y)` and `in (o ?? x)` borrow the place that is chosen:

```nz output="30 2 1\nnone\nada\n"
package main;

import std.collections.List;
import std.io.Console;

(in string)? FirstOrNone(in List<string> l) {
    return l.Count > 0 ? in l[0] : null;
}

void Main(string[] args) {
    mut int[] scores = [3, 5, 8];
    foreach (ref int s in scores) {
        s *= 10;
    }
    mut int low = 0;
    mut int high = 0;
    foreach (in int s in scores) {
        ref int bucket = s < 60 ? ref low : ref high;
        bucket += 1;
    }
    Console.WriteLine($"{scores[0]} {low} {high}");
    mut var names = new List<string>();
    Console.WriteLine(FirstOrNone(in names) ?? "none");
    names.Add("ada");
    Console.WriteLine(FirstOrNone(in names) ?? "none");
}
```

A borrow of the value inside an `in T?` parameter cannot leave the function when `T` is a value type or a `string` (NZ2807). For such a `T`, a borrow of the value inside the `in T?` that a call returns ends with the statement (NZ2808); keep the `in T?` in a variable first: `in S? q = in Find(in o);`, then `in q.Value.Name()`.

A call borrows the place its argument names, never a copy of it, so a borrow it returns lasts as long as that place. This holds for a part of an optional (`o.Value`), a choice, and the result of another call, also when a method of a struct is called on one of them. A default argument is a constant, so a borrow of it may be returned too. Through the `ref T` that a call returns, a part of the value is written in place:

```nz output="none\nada 7\n"
package main;

import std.io.Console;

struct Entry {
    public string name;
    public int hits;

    public in string Name() {
        return in name;
    }
}

in string OrNone(in string text = "none") {
    return in text;
}

in Entry Pick(in Entry e) {
    return in e;
}

in string NameOf(in Entry e) {
    return in Pick(in e).Name();
}

ref Entry Edit(ref Entry e) {
    return ref e;
}

void Main(string[] args) {
    in string fallback = in OrNone();
    Console.WriteLine(fallback);
    mut Entry e = new Entry { name = "ada", hits = 1 };
    Edit(ref e).hits = 7;
    Console.WriteLine($"{NameOf(in e)} {e.hits}");
}
```

An argument that is converted for the call, such as an `int` lent as a `long` or a `string` lent as a union, is a new value that lasts until the end of the statement. A borrow of it cannot be returned (NZ2807) or kept in a variable (NZ2808). Give the variable or parameter that is lent the parameter's type, here `in long n`:

~~~nz error="cannot return a borrow of the temporary `long` this `int` is converted to"
package main;

import std.io.Console;

in long Same(in long a) {
    return in a;
}

in long Widen(in int n) {
    return in Same(in n);
}

void Main(string[] args) {
    int n = 5;
    Console.WriteLine(Widen(in n));
}
~~~

An indexer or a computed property may return a borrow of a place of its object. Such a member has only `get`: `g[i]` reads the place, and `g[i] = v`, `g[i] += 1` and `ref g[i]` write through the borrow the getter returns. A getter that returns `ref T` borrows its object for writing, as a `mut` method does, so the object must be `mut`. A `var` that keeps the result only reads the place; `ref var corner = ref g[3];` keeps it for writing. A member that returns `in T` lends its place for reading only, and writing through it is an error (NZ4498):

```nz output="8 9\n"
package main;

import std.io.Console;

class Grid {
    int[] cells = new int[4];

    public ref int this[int i] {
        get { return ref cells[i]; }
    }
}

void Main(string[] args) {
    mut var g = new Grid();
    g[1] = 7;
    g[1] += 1;
    ref int corner = ref g[3];
    corner = 9;
    Console.WriteLine($"{g[1]} {g[3]}");
}
```

## Views: `ReadOnlySpan<T>`, `Span<T>` and `str`

A **view** borrows a run of values that another value owns: it is a pointer to the first value and a count, so making one copies nothing and allocates nothing. There are three:

- `ReadOnlySpan<T>` reads elements of an array, a list or another view;
- `Span<T>` reads and writes them;
- `str` reads UTF-8 text: a `string`, a part of one, or a string literal.

A view is made with a borrow word on a range: `in a[1..3]` and `in a[..]` give a `ReadOnlySpan<T>` (or a `str` of a `string`), `ref a[..]` gives a `Span<T>` and needs a mutable owner. A range of a view without a borrow word, `s[1..]`, is a view of the same kind over the same storage. A view has `Length`, indexing, ranges and `foreach`; the bounds are checked when the view is made and at each index.

```nz output="9\n3\n"
package main;

import std.io.Console;

int Sum(ReadOnlySpan<int> s) {
    mut int total = 0;
    foreach (int x in s) {
        total += x;
    }
    return total;
}

void Main(string[] args) {
    mut int[] a = [1, 2, 3, 4, 5];
    ReadOnlySpan<int> middle = in a[1..^1];
    Console.WriteLine(Sum(middle));
    Span<int> tail = ref a[3..];
    tail[0] = 0;
    Console.WriteLine(Sum(in a[2..4]) + a[3]);
}
```

A range of an array or a list needs the borrow word, so that nothing is copied unless the code says so: `a[1..3]` alone is an error that shows both forms, `in a[1..3]` for a view of the elements and `a[1..3].ToArray()` for a new array with copies of them. `ToArray()` copies any view the same way (`middle.ToArray()`); elements that own something cannot be copied so.

```nz output="2 20\n"
package main;

import std.io.Console;

void Main(string[] args) {
    int[] a = [1, 2, 3, 4, 5];
    mut int[] copy = a[1..3].ToArray();
    copy[1] = 20;
    Console.WriteLine($"{copy.Length} {copy[1]}");
}
```

~~~nz error="`a[1..3]` needs a borrow word"
package main;

void Main(string[] args) {
    int[] a = [1, 2, 3, 4, 5];
    var middle = a[1..3];
}
~~~

As an argument, an array is lent to a `ReadOnlySpan<T>` parameter and a `string` to a `str` parameter without a borrow word, since the function can only read them: `Sum(a)`. A `Span<T>` parameter may write the elements, so the call says `ref`: `Fill(ref a)`, and `a` must be `mut` (see [Spans are borrowed by the call](#spans-are-borrowed-by-the-call)). Outside a call the borrow is always written: `ReadOnlySpan<int> s = a;` is an error that says to write `in a[..]`. A string literal is a `str` that lives as long as the program, so `str s = "abc";` needs no owner.

**A view is a borrow.** It follows every rule of [Borrowing](#borrowing-in-and-ref): while a `ReadOnlySpan<T>` of a list is in use the list cannot change, while a `Span<T>` of an array is in use nothing else reads or writes the array, and a view cannot outlive what it views.

~~~nz error="cannot borrow `l` for writing while it is borrowed for reading"
package main;

import std.collections.List;
import std.io.Console;

void Main(string[] args) {
    mut var l = new List<int>();
    l.Add(1);
    ReadOnlySpan<int> s = in l[..];
    l.Add(2);
    Console.WriteLine(s[0]);
}
~~~

A `ReadOnlySpan<T>` and a `str` copy, as a borrow for reading does; a `Span<T>` moves, as a borrow for writing does. `Fill(ref s)` lends the variable `s` of type `Span<T>`, and `Fill(ref s[1..])` a part of it, to a `Span<T>` parameter for the call; `s` can be used again afterwards. `s` needs no `mut` for this: the call changes the elements `s` views, not `s`. Writing an element of a `ReadOnlySpan<T>` or a `str` is an error.

A `str` has `Length` (in bytes), indexing by byte offset (`s[i]` is a `byte`), ranges, `==` and `!=` with another `str` or a `string`, and it can be written with `Console.Write`, `Console.WriteLine` and an interpolation. It has the members of `string` that read the text, with the same names: `IndexOf`, `LastIndexOf`, `Contains`, `StartsWith`, `EndsWith`, `CharAt`, and `Chars()` and `Bytes()` as the collection of a `foreach`. The members that give a part of the text, `Substring`, `Trim`, `TrimStart` and `TrimEnd`, give a `str` of the same bytes, so none of them allocates; the part borrows what the `str` borrows. `ToString()` copies a `str` into a new `string`, which has every member of a string.

```nz output="hello\n5\nTrue\n[world]\n"
package main;

import std.io.Console;

str FirstWord(str s) {
    for (int i = 0; i < s.Length; i++) {
        if (s[i] == ' ') {
            return s[..i];
        }
    }
    return s;
}

void Main(string[] args) {
    string text = "hello world";
    str word = FirstWord(text);
    Console.WriteLine(word);
    Console.WriteLine(word.Length);
    Console.WriteLine(word == "hello");
    str rest = in text[6..];
    Console.WriteLine($"[{rest}]");
}
```

A `str` also matches string literals and string constants in a `switch` and with `is`, comparing its bytes as `==` does, so a lookup of a word allocates nothing:

```nz output="1 2 0\nTrue\n"
package main;

import std.io.Console;

int Keyword(str w) => w switch {
    "if" => 1,
    "else" => 2,
    _ => 0,
};

void Main(string[] args) {
    string text = "if else x";
    Console.WriteLine($"{Keyword(in text[..2])} {Keyword(in text[3..7])} {Keyword(in text[8..])}");
    str last = in text[8..];
    Console.WriteLine(last is "x");
}
```

`Split` gives the parts of a `str` one at a time, each a `str` of the same text, as the collection of a `foreach`; it allocates nothing. The parts are those `string.Split` gives: a separator at either end gives an empty part. The separator is a `char` or a `str`. `Split` of a `str` anywhere else is an error that shows this form; `ToString().Split(',')` gives an array of new strings.

```nz output="[name] [ada]\n[lang] [nz]\n2\n"
package main;

import std.io.Console;

int Fields(str line) {
    mut int count = 0;
    foreach (str part in line.Split(',')) {
        if (part.Trim().Length > 0) {
            count += 1;
        }
    }
    return count;
}

void Main(string[] args) {
    string text = " name = ada ; lang = nz ";
    str all = in text[..];
    foreach (str pair in all.Split(';')) {
        int at = pair.IndexOf('=');
        str key = pair.Substring(0, at).Trim();
        str value = pair.Substring(at + 1).Trim();
        Console.WriteLine($"[{key}] [{value}]");
    }
    Console.WriteLine(Fields("a, ,b"));
}
```

### Lifetimes in signatures

The **lifetime** of a borrow is the part of the program over which it is used. Inside a function the compiler finds it. In a signature the caller has to know what a returned borrow or view borrows from, so the signature says it, and usually it is implied:

1. each borrowed input (an `in` or `ref` parameter, a parameter whose type is a view or a `ref struct`, and `this` of a method) has a lifetime of its own;
2. when there is exactly one, a returned borrow or view borrows from it;
3. in a method, a returned borrow or view borrows from `this`.

`ReadOnlySpan<int> Tail(ReadOnlySpan<int> s)` returns a part of what `s` views, and the caller's array must outlive the result. With two borrowed inputs and a borrowed result the compiler cannot tell which one the result borrows from, and asks for a name: `life a` among the type parameters declares a lifetime, and `on a` after a borrowed type attaches it.

```nz output="3\n"
package main;

import std.io.Console;

ReadOnlySpan<int> on a Longer<life a>(ReadOnlySpan<int> on a x, ReadOnlySpan<int> y) {
    if (y.Length > x.Length) {
        return x[..0];
    }
    return x;
}

void Main(string[] args) {
    int[] a = [1, 2, 3];
    mut ReadOnlySpan<int> r = in a[..1];
    {
        int[] b = [4];
        r = Longer(a, b);
    }
    Console.WriteLine(r.Length);
}
```

The result borrows from `x` only, so it may outlive `b`. The body must keep that promise: returning `y` there is an error that names both parameters. A function with no borrowed input cannot return a borrow or a view.

A signature may name several lifetimes, and a `where` clause may say that one lasts at least as long as another: `where b : a` means that lifetime `b` outlives lifetime `a`. The body may then return a borrow of `b` where one of `a` is promised, and every caller must pass arguments that keep the bound:

```nz output="3\n"
package main;

import std.io.Console;

ReadOnlySpan<int> on a Wider<life a, life b>(ReadOnlySpan<int> on a x, ReadOnlySpan<int> on b y) where b : a {
    if (y.Length > x.Length) {
        return y;
    }
    return x;
}

void Main(string[] args) {
    int[] a = [1, 2];
    int[] b = [3, 4, 5];
    ReadOnlySpan<int> w = Wider(in a[..], in b[..]);
    Console.WriteLine(w.Length);
}
```

Without the bound, `return y;` is an error whose help shows the `where` clause to write.

### Structs that hold a view

A `ref struct` may hold borrows and views in its fields. It has one lifetime when it names none or one (`life a`, which a field names with `on a`), and it may not outlive what its fields borrow:

```nz output="18\n"
package main;

import std.io.Console;

ref struct Reader {
    public ReadOnlySpan<int> items;
    public int pos;

    public bool Done() {
        return pos >= items.Length;
    }

    public int Peek() {
        return items[pos];
    }
}

Reader Open(in int[] a) {
    return new Reader { items = in a[..], pos = 0 };
}

void Main(string[] args) {
    int[] a = [5, 6, 7];
    mut var r = Open(in a);
    mut int total = 0;
    while (!r.Done()) {
        total += r.Peek();
        r.pos = r.pos + 1;
    }
    Console.WriteLine(total);
}
```

A view may be held by a local, a parameter, a result and a field of a `ref struct`; it cannot be a field of a class or an ordinary struct, a static, an element of an array or a tuple, an optional, or a type argument. A field of a class may outlive the storage a view borrows, and a type argument, an optional, an array or a tuple does not carry the lifetime of that storage; keep the owner (an array, a `List<T>`, a `string`) or a `Range` of it there, and make the view where it is used. Not supported yet: naming the lifetime of a `ref struct` where it is used, and members of `str` beyond those above.

#### Several lifetimes

With one lifetime, every borrow a `ref struct` holds counts as lasting only as long as the shortest of them: a view taken out of the struct may not outlive any source of the struct. When the borrows come from sources that end at different times, the struct can keep them apart with one lifetime for each group: `ref struct Two<life a, life b>`. Every field that holds a borrow then says which lifetime it has (`ReadOnlySpan<int> on a Left`), and a method says which one its result borrows from (`ReadOnlySpan<int> on b Second()`). A borrow of lifetime `b` taken out of the struct may then outlive the source of `a`:

```nz output="10\n8\n3\n"
package main;

import std.io.Console;

ref struct Two<life a, life b> {
    public ReadOnlySpan<int> on a left;
    public str on b name;
    public ReadOnlySpan<int> on b right;

    public ReadOnlySpan<int> on b Second() => right;
    public ReadOnlySpan<int> on a First() => left;
}

int Sum(Two t) => t.left.Length + t.right.Length + t.name.Length;

void Main(string[] args) {
    int[] keep = [1, 2, 3];
    mut ReadOnlySpan<int> r = in keep[0..1];
    {
        int[] brief = [7, 8];
        var t = new Two { left = in brief[..], name = "abcde", right = in keep[..] };
        Console.WriteLine(Sum(t));
        Console.WriteLine(t.First()[1]);
        r = t.Second();
    }
    Console.WriteLine(r[2]);
}
```

`r = t.First();` in its place is an error, because `brief` ends with the block. A field of such a struct that holds a borrow and names no lifetime is an error that says which to write; a field whose type is another `ref struct` or a function value cannot name one yet, so it is not supported in a struct with several lifetimes. A function that takes the struct by value, such as `Sum`, sees one lifetime that both groups outlive, so its result borrows from all of them.

### Structs that hold a borrow

A field of a `ref struct` may also be a borrow, `in T` or `ref T`. Such a field is a borrow kept in a value: the struct does not own what the field reaches, and every use of the field reads or writes the place it borrows, as a local declared `ref` does. Building the struct is the borrow (`Value = ref a`), so the borrow checker keeps `a` borrowed while the struct is used, and dropping the struct drops none of what its borrows reach. A field that is a borrow is not rebound; build a new value of the struct instead.

A local declared `mut ref T` or `mut in T` may be rebound: `r = ref b;` makes it borrow `b` from then on, and the place it borrowed before keeps its value.

```nz output="22\n7\n2\n"
package main;

import std.collections.List;
import std.io.Console;

ref struct Tally {
    public ref int total;
    public in List<int> items;

    public mut void Add() {
        foreach (var x in items) {
            total += x;
        }
    }
}

void Main(string[] args) {
    mut int sum = 1;
    mut var items = new List<int>();
    items.Add(3);
    items.Add(4);
    {
        mut var t = new Tally { total = ref sum, items = in items };
        t.Add();
        t.Add();
        t.total += 7;
    }
    Console.WriteLine(sum);
    mut int a = 0;
    mut int b = 0;
    mut ref int r = ref a;
    r = 7;
    r = ref b;
    r = 2;
    Console.WriteLine(a);
    Console.WriteLine(b);
}
```

## One writer or many readers

At every point of a function a value has either one borrow for writing in use, or any number of borrows for reading. Within one call every argument is borrowed until the call returns, so an argument passed by `ref`, a moved argument, or a receiver that a method changes cannot share storage with any other argument or receiver of that call (only an `out` argument may name the variable that the same call moves, see below). Several `in` borrows of the same value are fine. Passing the same variable twice, once by `ref`, is rejected:

```nz error="cannot borrow"
package main;

class Box {
    public int N { get; set; }
}

void Two(ref Box a, in Box b) {
    a.N = b.N;
}

void Main(string[] args) {
    mut Box x = new Box();
    Two(ref x, in x);
}
```

A `ref` argument that has other arguments after it is only reserved until the call: the address is taken where it is written, and the borrow starts when the call runs. So a later argument may read the variable, and may change it or what lies inside it, also through a `ref` of its own or a method that changes it; the call then sees the new value, in the order the code is written. A method's receiver that the method changes is reserved the same way: `c.Set(c.Bump())`, and `WriteIndent(LineIndent(j))` inside a class whose `LineIndent` is `mut`, are fine.

```nz output="4 8\n"
package main;

import std.io.Console;

class Counter {
    public int N { get; set; }
}

int Next(ref Counter c) {
    c.N += 1;
    return c.N;
}

void Add(ref Counter c, int k) {
    c.N += k;
}

void Main(string[] args) {
    mut Counter c = new Counter();
    c.N = 1;
    Add(ref c, Next(ref c));
    int first = c.N;
    Add(ref c, c.N);
    Console.WriteLine($"{first} {c.N}");
}
```

A later argument may not replace what holds the reserved place (assign the object whose field is passed by `ref`, add to the list whose element is passed, assign a receiver or pass it by `ref`), assign a new owned value to the reserved variable itself (a number or another copied value is fine), move it, or keep a borrow of it that lives into the call: the reserved address could then point into freed memory or at a moved value. Two writing borrows of one place in one call (`Two(ref a, ref a)`) are still refused.

The same rule covers an array element passed by `ref`: while the call runs, the array itself or a second element of it cannot be passed to the same call. An element of a `List<T>` passed by `ref` follows the same rule; it cannot be passed by `out`.

An `out` argument is written by the call while it runs, and the write drops the value the place held. So the place cannot also be lent to the same call: not with `in`, `ref` or a view, not as the receiver, not to a lambda that is an argument, and not as a second `out` argument, also when one place lies inside the other or both are elements of one array. (One exception: a call whose receiver is reached through the object of a `Shared<T>` or `Arc<T>` variable may write that variable through an `out` argument, as in `x!.Parent?.TryGetTarget(out x)` or `c!.Inner.Fill(out c)`: the call keeps one more count of the object until the statement ends, so the receiver stays alive. Another argument that borrows through the same handle, `c!.Inner.Fill(out c, in c!.Name)`, is still refused, and so is the `?.` form, `c?.Inner.Fill(out c)`, which keeps no extra count.) The error says `cannot assign to` the place, or `cannot borrow` it `for writing twice at a time` for two `out` arguments:

~~~nz error="cannot assign to `n` while it is borrowed"
package main;

import std.io.Console;

class Node {
    public string Name { get; set; }
    public Node(string name) { name = name; }
}

void Renew(out Node fresh, in Node old) {
    fresh = new Node("new");
    Console.WriteLine(old.Name);
}

void Main(string[] args) {
    mut Node n = new Node("old");
    Renew(out n, in n);
}
~~~

The same holds for a plain value (a number, a struct of numbers): the write frees nothing, but the `in` borrow would see the value change while it is held, so `Read(out x, in x)` of an `int` is refused too; `Read(out x, x)` passes a copy and is allowed. An object may be moved into the call that writes its variable, before or after the `out` argument; the call then owns the old object:

```nz output="old new\n"
package main;

import std.io.Console;

class Node {
    public string Name { get; set; }
    public Node(string name) { Name = name; }
}

void Renew(out Node fresh, Node old) {
    Console.Write($"{old.Name} ");
    fresh = new Node("new");
}

void Main(string[] args) {
    mut Node n = new Node("old");
    Renew(out n, n);
    Console.WriteLine(n.Name);
}
```

## Changing the values of a dictionary

A `foreach` over a dictionary lends each pair for reading, so nothing can be written through the pair, also when the dictionary is `mut`. These are errors: setting a field (`kv.Value.count = 9`), putting a new list in one (`kv.Value.items = []`), adding to a list the value holds (`kv.Value.items.Add(1)`), calling a `mut` method of the value, or borrowing a field with `ref`. It makes no difference whether the value is a struct or a class object.

~~~nz error="`kv` is a `foreach` variable, which only reads its element"
package main;

import std.collections.Dictionary;

struct Stock { public int count = 0; }

void Main(string[] args) {
    mut var stocks = new Dictionary<string, Stock>();
    stocks.Add("pen", new Stock());
    foreach (var kv in stocks) {
        kv.Value.count = 9;
    }
}
~~~

Walk the keys and change the value where it is stored. `Keys` is a new list, so the dictionary may change while the loop runs:

```nz output="9\n"
package main;

import std.collections.Dictionary;
import std.io.Console;

struct Stock { public int count = 0; }

void Main(string[] args) {
    mut var stocks = new Dictionary<string, Stock>();
    stocks.Add("pen", new Stock());
    foreach (var k in stocks.Keys) {
        stocks[k].count = 9;
    }
    Console.WriteLine(stocks["pen"].count);
}
```

A list in the value is changed the same way, `stocks[k].items.Add(1)`. A value is lent where it is stored, so a change through a `Cell<T>` or `RefCell<T>` it holds reaches the dictionary:

```nz output="3\n"
package main;

import std.collections.Dictionary;
import std.io.Console;
import std.memory.Cell;

struct Stock { public Cell<int> sold = new Cell<int>(0); }

void Main(string[] args) {
    mut var stocks = new Dictionary<string, Stock>();
    stocks.Add("pen", new Stock());
    foreach (var kv in stocks) {
        kv.Value.sold.Set(3);
    }
    Console.WriteLine(stocks["pen"].sold.Get());
}
```

A variable, field or element that holds a cell cannot be passed where the parameter is `in` an optional or a union of its type (NZ4631, see [Appendix B](../appendix-b-current-behavior.md)); let the parameter take the type of the value.

## Get or insert: `GetOrAdd`

`Dictionary.GetOrAdd(key, value)` gives the value stored for `key`, and adds the pair first when the key is missing: one lookup, where `ContainsKey` and the indexer take two. When it adds the pair, the dictionary keeps a copy of the key and of the value; when the key is already there, nothing is added. The caller keeps its own `key` and `value` either way. Read as a value, the result is a copy, so `GetOrAdd` is for values that are copied (numbers, `bool`, `char`, enums, strings, `[#Copy]` types and tuples of them), as `TryGetValue` is:

```nz output="a 3\nb 1\n"
package main;

import std.collections.Dictionary;
import std.io.Console;

void Main(string[] args) {
    mut var counts = new Dictionary<string, int>();
    string[] words = ["a", "b", "a", "a"];
    foreach (string w in words) {
        counts[w] = counts.GetOrAdd(w, 0) + 1;
    }
    foreach (var kv in counts) {
        Console.WriteLine($"{kv.Key} {kv.Value}");
    }
}
```

A value that moves, such as a list or a struct without `[#Copy]`, is not copied out:

~~~nz error="`GetOrAdd` returns a copy of the value, and `List<string>` values are never copied implicitly"
package main;

import std.collections.Dictionary;
import std.collections.List;

void Main(string[] args) {
    mut var groups = new Dictionary<string, List<string>>();
    List<string> names = groups.GetOrAdd("a", new List<string>());
}
~~~

For such values, add the pair when the key is missing and change the value in place through the indexer:

```nz output="2\n"
package main;

import std.collections.Dictionary;
import std.collections.List;
import std.io.Console;

void Main(string[] args) {
    mut var groups = new Dictionary<string, List<string>>();
    string[] names = ["ann", "amy"];
    foreach (string name in names) {
        string key = name.Substring(0, 1);
        if (!groups.ContainsKey(key)) {
            groups[key] = new List<string>();
        }
        groups[key].Add(name);
    }
    Console.WriteLine(groups["a"].Count);
}
```

## `foreach` borrows its collection

The collection a `foreach` walks is borrowed for reading by the loop, from its start to its end. Its body can read it, but adding to it, assigning to an element, replacing it or moving it is an error. Collect the changes and apply them after the loop:

```nz error="while it is borrowed for reading"
package main;

import std.collections.List;

void Main(string[] args) {
    mut List<int> l = new List<int>();
    l.Add(1);
    foreach (int v in l) {
        l.Add(v);
    }
}
```

The loop variable borrows an element for reading: it can be read and passed with `in`, but not moved, assigned or passed by `ref`. A write to a part of it and a call of a `mut` method on it are errors too. This holds for every type of element, a class object as well as a struct or a number:

~~~nz error="`c` is a `foreach` variable, which only reads its element"
package main;

import std.collections.List;

class Counter {
    public int N { get; set; }
}

void Main(string[] args) {
    mut var l = new List<Counter>();
    l.Add(new Counter());
    foreach (var c in l) {
        c.N = 5;
    }
}
~~~

`foreach (ref var c in l)` lends each element for writing. The loop then borrows the collection for writing, so `l` must be a place that may change:

```nz output="6 20\n"
package main;

import std.io.Console;
import std.collections.List;

class Counter {
    public int N { get; set; }
    public mut void Bump() { N += 1; }
}

void Main(string[] args) {
    mut var l = new List<Counter>();
    l.Add(new Counter { N = 4 });
    foreach (ref var c in l) {
        c.N += 1;
        c.Bump();
    }
    mut int[] a = [1, 2];
    foreach (ref var x in a) {
        x *= 10;
    }
    Console.WriteLine($"{l[0].N} {a[1]}");
}
```

How to change the elements depends on where the collection keeps them:

| Collection | Write |
|---|---|
| an array, a `List<T>`, a `Span<T>` | `foreach (ref var x in c)` |
| a `Dictionary<K, V>` | `foreach (var k in d.Keys)`, and change `d[k]` |
| a `Table<T>` | `foreach (var id in t.Ids)`, and change `t[id]` |
| a list inside a `RefCell<T>` | a `for` loop with an index, `cell.BorrowMut()[i].N = 5`, or an extension method with a `this ref` receiver that loops, `cell.BorrowMut().Raise()` |

When the elements are optional, a `ref` variable is not narrowed by `!= null`. Test it with a pattern: `if (c is ref Counter k) k.N = 5;`. A [cell](#changing-a-value-through-a-read-only-path-cellt-and-refcellt) inside an element needs no `ref`: with a field `Cell<int> Hits`, `c.Hits.Set(3)` works in a plain loop, because the type of the field already says that it changes.

A `foreach` over a `Shared<T>` or `Arc<T>` handle walks the list or array the handle holds, under the same rule; see [`foreach` through a handle](#foreach-through-a-handle).

## Local functions borrow what they capture

A local function (guide section [3.12](../03-functional-programming.md#312-local-functions)) reads variables of the function around it. That read is a borrow like `in`: it is read-only, and it lasts for each call of the local function. The local function never owns what it reads, so it never frees it; the owner stays the enclosing function.

Inside the local function a captured variable follows the rules of an `in` parameter: it cannot be assigned, passed by `ref`, moved, or have a field or element written, and a method that changes it cannot be called on it. The error names the local function:

~~~nz error="cannot move out of `c`"
package main;

class Counter {
    int count;
}

void Take(Counter c) { }

void Main(string[] args) {
    Counter c = new Counter();
    void F() {
        Take(c);
    }
    F();
}
~~~

A call of a local function is a read of every variable it captures (also those that local functions it calls capture), evaluated after the arguments. So a variable that was moved earlier is a use after move at the call, with a label at the move and one at the use inside the function:

```nz error="use of moved value"
package main;

class Counter {
    public int Count { get; set; }
}

void Take(Counter c) { }

void Main(string[] args) {
    Counter c = new Counter();
    int F() {
        return c.Count;
    }
    Take(c);
    int r = F();
}
```

Each call also lends every captured variable for the call, like an extra `in` argument. An argument passed by `ref`, or a moved argument, cannot share storage with a variable the function captures (the call writes the word, as for any function: `F(ref c)`):

```nz error="cannot borrow"
package main;

class Counter {
    public int Count { get; set; }
}

void Main(string[] args) {
    mut Counter c = new Counter();
    int F(ref Counter d) {
        return d.Count + c.Count;
    }
    int r = F(ref c);
}
```

An `in` argument is fine:

```nz output="0\n"
package main;

import std.io.Console;

class Counter {
    public int Count { get; set; }
}

void Main(string[] args) {
    Counter c = new Counter();
    int F(in Counter d) {
        return d.Count + c.Count;
    }
    int r = F(in c);
    Console.WriteLine($"{r}");
}
```

In a method, `this` is captured the same way when the local function uses a field, a property or a method of the object: the function cannot write a field and cannot call a method that changes the object (`change the object in the method itself`).

Because the borrow ends with the call, a captured object is freed once, by its owner, when the owner leaves its scope. Calling the local function does not change when:

```nz output="1\n0\n"
package main;

import std.io.Console;
import std.diag.Diag;

class Counter {
    public int Count { get; set; }
}

void Main(string[] args) {
    long start = Diag.LiveObjects();
    {
        Counter c = new Counter();
        int F() {
            return c.Count;
        }
        int r = F();
        Console.WriteLine($"{Diag.LiveObjects() - start}");
    }
    Console.WriteLine($"{Diag.LiveObjects() - start}");
}
```

Returning a captured owned value (a class object, a list, an array, or a variable of a generic type `T`) is a move out of the captured variable and is refused; give the value to the function as a parameter instead.

## Closures borrow or own what they capture

A lambda is a closure: a function together with the variables around it that it uses (its captures). Two questions decide what a closure may do: does it borrow its captures or own them, and what does its body do with them.

### Three kinds of closure

What the body does with its captures gives the closure one of three kinds, and its function type says which:

| The body | Kind | Function types | Called |
| --- | --- | --- | --- |
| only reads its captures | reads | `Func<..., R>`, `Action<...>`, `Predicate<T>`, `Comparison<T>`, `Converter<A, R>`, a `delegate` | many times, through a shared borrow |
| changes a capture | changes | `FuncMut<..., R>`, `ActionMut<...>`, a `mut delegate` | many times, through a mutable borrow: the variable that holds it is `mut` |
| gives a capture away (moves it out) | once | `FuncOnce<..., R>`, `ActionOnce<...>` | once: the call uses it up |

The compiler finds the kind from the body. A lambda without a target type gets `Func` or `Action` when it only reads, and `FuncMut` or `ActionMut` when it changes a capture. Reading a captured `ref` local or `ref` parameter is a read like any other: a lambda that only reads through a `ref` is a `Func`. A closure of one kind may be used where a later kind is expected: a `Func` where a `FuncMut` or a `FuncOnce` is asked for, and a `FuncMut` where a `FuncOnce` is asked for, both as a lambda and as a value of the type.

```nz output="2 32 1\n"
package main;

import std.collections.List;
import std.io.Console;

void Repeat(int n, mut FuncMut<int> f) {
    for (int i = 0; i < n; i++) {
        f();
    }
}

void Main(string[] args) {
    mut int count = 0;
    mut var inc = () => count++;
    inc();
    inc();
    int after_two = count;
    Repeat(3, () => count += 10);
    mut List<int> seen = [];
    mut ActionMut note = () => seen.Add(count);
    note();
    Console.WriteLine($"{after_two} {count} {seen.Count}");
}
```

A lambda that changes a capture cannot be given a type that is called through a shared borrow:

~~~nz error="this lambda changes `count`, so it cannot be called through a shared borrow"
package main;

void Main(string[] args) {
    mut int count = 0;
    Func<int> next = () => count++;
}
~~~

A `FuncMut` changes what it holds, so the variable that holds it must be `mut`, and an `in` parameter, which is only read, cannot call one; a `FuncMut` and a `FuncOnce` move when they are assigned or passed, while a `Func` is copied (the copies share what it captures, which none of them changes). What a `FuncMut` holds belongs to whatever holds the `FuncMut`, so calling one that sits in a field changes the object, as a `mut` method does: `c.F()` needs what a change of `c` needs (so does `a[0]()` on an element of an array, list or dictionary), and is refused when `c` is an `in` parameter, an element or a loop variable of one, or the object of a `Shared<T>`:

~~~nz error="cannot borrow `inc` for writing: `inc` is not `mut`"
package main;

void Main(string[] args) {
    mut int count = 0;
    var inc = () => count++;
    inc();
}
~~~

A function value that may be null has an optional type, such as `FuncMut<int>? g`. Its call must say what happens when it is null, and `!` never calls a `FuncMut` or a `FuncOnce` (`g!()` is NZ4604, and `f!()` on one that is not optional is NZ4603). An optional `FuncMut` is called in one of two ways: `g?.Invoke()` calls it only when it is not null and gives null otherwise, and after a null test, `if (g != null) g();`, `g` is known not to be null and is called as `g()`. Both are calls of the `FuncMut`, so both need a `mut` place, as above. An optional `FuncOnce` is used up by its call, so it is called only after a null test, which uses `g` up; `g?.Invoke()` is refused for it (NZ4602). A `ref` parameter is not narrowed by a null test, so there the call is `g?.Invoke()`.

~~~nz
package main;

import std.io.Console;

void Main(string[] args) {
    mut int count = 0;
    mut FuncMut<int>? next = () => ++count;
    Console.WriteLine(next?.Invoke() ?? 0);
    if (next != null) {
        Console.WriteLine(next());
    }
}
~~~

~~~nz error="cannot call `next` with `!`"
package main;

void Main(string[] args) {
    mut int count = 0;
    mut FuncMut<int>? next = () => ++count;
    int n = next!();
}
~~~

A plain `foreach` variable only reads its element, so it cannot call a `FuncMut` it holds, or one in a field of the element; a name a pattern binds (`f is FuncMut<int> g`) only reads too, so it cannot call one either: write `f is ref FuncMut<int> g`. Borrow the element for writing with `ref var`, over a collection that is `mut` or a `ref` parameter. A dictionary lends its pairs for reading, so walk its keys instead, `foreach (var k in d.Keys)`, and call the value as `d[k]()`, on a `mut` or `ref` dictionary. `ref` in a pattern needs a place that may change, so it does not go with a computed value such as `c ? a : b`: test a `mut` variable or a field of one. A call of a `FuncMut` through a plain `foreach` variable is refused:

~~~nz error="`f` is a `foreach` variable, which only reads its element"
package main;

import std.collections.List;

void RunAll(in List<FuncMut<int>> all) {
    foreach (var f in all) {
        f();
    }
}

void Main(string[] args) {}
~~~

```nz output="1\n2\n"
package main;

import std.io.Console;
import std.collections.List;

void Main(string[] args) {
    mut int n = 0;
    mut List<FuncMut<int>> all = [];
    all.Add(move () => ++n);
    foreach (ref var f in all) {
        Console.WriteLine(f());
    }
    foreach (ref var f in all) {
        Console.WriteLine(f());
    }
}
```

### A closure borrows what it captures

A lambda without `move` borrows each variable it captures: for reading when it only reads it, for writing when it changes it. It sees the variable itself, so it reads the current value. The borrow lasts as long as the closure may still be called, from where the lambda is written to its last call, and the borrow checker treats it as any other borrow: the code around it cannot change a variable the closure reads, or read one it changes, until the closure's last call.

~~~nz error="cannot assign to `x` while it is borrowed"
package main;

import std.io.Console;

void Main(string[] args) {
    mut int x = 1;
    var show = () => Console.WriteLine(x);
    x = 2;
    show();
}
~~~

The error points at the lambda: "borrowed for reading here by the lambda, for as long as it may be called". After the closure's last call the variable is free again:

```nz output="2\n"
package main;

import std.io.Console;

void Main(string[] args) {
    mut int x = 1;
    mut var inc = () => x++;
    inc();
    Console.WriteLine(x);
}
```

A closure that borrows cannot outlive what it borrows. A variable that holds it cannot outlive a variable it captures:

~~~nz error="would outlive `k`"
package main;

void Main(string[] args) {
    mut Func<int> f = () => 0;
    {
        int k = 1;
        f = () => k;
    }
    int r = f();
}
~~~

And a closure that borrows cannot be kept: stored in a field, an element or a collection, returned, captured by a kept closure, or passed to a function that keeps its parameter. The compiler finds out whether a function keeps a parameter by reading its body; a function it cannot read (an interface member, a call through a function value, a constructor) counts as keeping. The error says to write `move`:

~~~nz error="this lambda borrows `k` and is kept"
package main;

Func<int> Make() {
    int k = 3;
    return () => k;
}

void Main(string[] args) { }
~~~

A borrowing closure cannot give a capture away: the variable keeps owning it. A lambda that captures nothing, or a `static` lambda, has no captures at all and can go anywhere.

### A `move` closure owns what it captures

`move` before a lambda makes it take its captures over where it is written: a number, a `bool`, a `char`, a `[#Copy]` struct, a string and a `Shared<T>` handle are copied; an object, a list, an array or a struct without `[#Copy]` is moved into the closure, and the variable cannot be used afterwards, as with any move. A `move` closure can be returned, stored and added to a list, and a later change of a copied variable does not reach it.

```nz output="6\n2\n0\n2\n4\n"
package main;

import std.collections.List;
import std.io.Console;

Func<int, int> Adder(int n) => move (x) => x + n;

FuncMut<int> Counter() {
    mut int n = 0;
    return move () => {
        n++;
        return n;
    };
}

void Main(string[] args) {
    Func<int, int> add = Adder(5);
    Console.WriteLine(add(1));
    mut var c = Counter();
    c();
    Console.WriteLine(c());
    mut List<Func<int>> all = [];
    for (int i = 0; i < 3; i++) {
        all.Add(move () => i * 2);
    }
    foreach (var f in all) {
        Console.WriteLine(f());
    }
}
```

The counter keeps its own `n` and changes it, so it is a `FuncMut<int>`. Each closure of the loop holds the value `i` had when it was made.

A `move` closure that gives a capture away can only be called once, so its type is a `FuncOnce` (or an `ActionOnce`), and a second call is an error:

```nz output="a\nafter\n"
package main;

import std.io.Console;

class Note {
    public string Text { get; set; } = "";
}

Note Take(FuncOnce<Note> f) => f();

void Main(string[] args) {
    mut Note n = new Note();
    n.Text = "a";
    Note back = Take(move () => n);
    Console.WriteLine(back.Text);
    Console.WriteLine("after");
}
```

~~~nz error="use of moved value `once`: it was moved on line 10"
package main;

class Note {
    public string Text { get; set; } = "";
}

void Main(string[] args) {
    Note n = new Note();
    FuncOnce<Note> once = move () => n;
    Note a = once();
    Note b = once();
}
~~~

A closure of another kind that tries to give a capture away gets an error whose help names the type to write (`FuncOnce<Note>`).

A `move` closure lives in an environment that is a live object, so `Diag.LiveObjects()` counts it. Copies of a `Func` share it; it is freed, with what it owns, when the last copy goes. A `FuncMut` or a `FuncOnce` has one holder: it is freed when that holder goes, a `FuncOnce` right after its call.

```nz output="42 42 2\n2\n0\n"
package main;

import std.diag.Diag;
import std.io.Console;

class Box {
    public int N { get; set; }
}

Func<int> Keep(int n) {
    mut Box b = new Box();
    b.N = n;
    return move () => b.N * 2;
}

void Main(string[] args) {
    long before = Diag.LiveObjects();
    mut Func<int> f = Keep(21);
    mut Func<int> g = f;
    Console.WriteLine($"{f()} {g()} {Diag.LiveObjects() - before}");
    f = () => 0;
    Console.WriteLine($"{Diag.LiveObjects() - before}");
    g = () => 0;
    Console.WriteLine($"{Diag.LiveObjects() - before}");
}
```

A `move` closure that captures a `Shared<T>` whose object holds that closure is a reference cycle and is never freed, as two `Shared<T>` objects that hold each other are; hold the other side with `WeakReference<T>`.

A `move` lambda may call a local function that reads variables from outside the lambda. The closure takes those variables over too, by the same rules:

```nz fragment output="3 3\n"
List<int> xs = [1, 2, 3];
int Count() { return xs.Count; }
Func<int> f = move () => Count();
Console.WriteLine($"{f()} {f()}");
```

These cannot be captured by a `move` closure: a `ref` or `in` parameter, an alias of a collection element, a loop or pattern variable that borrows an owned value, and `this`; copy what it needs into a local first.

~~~nz error="a `move` lambda cannot capture `n`"
package main;

import std.collections.List;

void Remember(ref int n, mut List<Func<int>> all) {
    all.Add(move () => n);
}

void Main(string[] args) { }
~~~

### What the code around a closure may change

A lambda may change only what the code around it may change: a variable that code owns, a `ref` parameter, or a variable an enclosing lambda may change. What the code around it only reads stays read-only inside the lambda too: an `in` parameter, a variable a local function captures, a parameter of an enclosing lambda, an alias of a collection element, a loop variable and a pattern variable. A lambda in a method may read `this`, but it cannot change the object; do that in the method itself.

~~~nz error="cannot call `Clear` on `l`, which it changes: `l` is an `in` parameter, borrowed read-only for the call"
package main;
import std.collections.List;

void Clear(in List<int> l) {
    mut ActionMut w = () => l.Clear();
    w();
}

void Main(string[] args) {
    List<int> l = [1, 2];
    Clear(in l);
}
~~~

When a lambda changes a variable (or an object the variable holds), a call that runs the lambda changes it, so the call is checked like the same change written in place.

A function value stored in a union is kept, like one stored in a field.

### Not supported yet

- A static field of function type (`static Func<int, int> G = ...;` is not a constant expression, and `K.G(1)` cannot call a static field; a `static mut` one of an optional function type that starts as `null` works), and a function value in an `Arc<T>` (also inside a list, a class or a type argument of one: a function value's count is not atomic).
- A function value in a program built with `--no-runtime`, or in a C part.
- A local function that captures variables, used as a value that is kept (`all.Add(add)`): write a `move` lambda. Passed to a function that does not keep it, it works like a borrowing closure.
- A lambda that stores itself in a variable it captures (`fact = n => n <= 1 ? 1 : n * fact(n - 1);`): the variable would change under it. Write the recursion as a local function.
- A function value in an interpolation hole, in `+` with a string, or in `string.Format`: it has no text form; call it. `f == g` and `f != g` between two function values are refused for now (comparing with `null` works): two `move` closures made from one lambda hold copies that cannot be told apart.
- A generic function that makes text of a value of its type parameter, called with a function type as that parameter, is refused at the call (a generic type with a function type argument is not followed: the build refuses it).
- An explicit return type before a lambda's parameters (`Token? (x) => ...`) is read as a lambda unless a `:` that belongs to a `?` follows its body (then it was a conditional, `Ready ? () => 1 : () => 2`).

## Freed at scope exit

An owned object is freed deterministically: when its owner leaves scope, when the owner is replaced by an assignment, when it is moved into a `defer`red call that consumes it, or when the object that owns it is freed. `Diag.LiveObjects()` counts live objects, which is how this program shows the drops (the counts are relative to the start, because `args` is an object too).

All the `defer`s and drops of one scope run in **one reverse order of registration**. Here `b` is declared after the `defer`, so it is freed before the `defer` runs, and `a`, declared before it, is still alive:

```nz output="before the block ends: 3\nin the defer: 2\nafter the block: 1\nafter replacing: 1\n"
package main;

import std.io.Console;
import std.diag.Diag;

class Box {
    public int N { get; set; }
}

long Live(long start) {
    return Diag.LiveObjects() - start;
}

void Main(string[] args) {
    long start = Diag.LiveObjects();
    mut Box keep = new Box();
    {
        Box a = new Box();
        defer Console.WriteLine($"in the defer: {Live(start)}");
        mut Box b = new Box();
        b.N = 1;
        Console.WriteLine($"before the block ends: {Live(start)}");
    }
    Console.WriteLine($"after the block: {Live(start)}");
    keep = new Box();
    Console.WriteLine($"after replacing: {Live(start)}");
}
```

Assigning a new object to `keep` frees the old one immediately. `return`, `break` and `continue` drop every live local they leave, in the same order. `using (...)` (and `using var`) makes its value visible in the block and drops it when the block ends; a value whose type implements `IDisposable` runs its `Dispose` there, as at every other drop (see [`IDisposable`](#idisposable-cleanup-follows-ownership)).

A value made on the spot that a pattern variable tests (`if (Make() is Node n) { ... }`) lives until the end of the statement that holds the pattern: for an `if`, the whole `if`, both branches included; for a loop condition, one turn of the loop (each value is freed before the condition makes the next one); for a declaration or an expression statement, that statement. Every way out of the statement (its end, `return`, `break`, `continue`) frees it once. The same holds for the value a `switch` tests.

Dropping a container drops what it owns: a list frees its elements, an object frees its fields. A structure of any shape and depth is dropped with a bounded C stack: the generated drop code does not recurse, it defers what it reaches to a worklist in the runtime and works through it before the drop finishes, so a chain through a field of the class's own type, a list of children, a field of a struct, objects of alternating types or a tree deep on either side can be as long as memory allows (chains of 1,000,000 links of each shape are tested).

### The order inside one drop

Dropping a value frees the **object first, then its fields in declaration order**, each field completely (with everything it owns) before the next field. The order is the same for every shape:

- a class object is freed, then its fields drop from the first declared to the last; a field holding another object drops that object the same way before the next field;
- a struct, tuple or `[#Record] struct` is not freed itself (it lives in its variable, field or element); its fields drop in declaration order in its place;
- a union drops the case it holds, in its place;
- an optional drops its value when it has one;
- a `List<T>`, `Dictionary<K, V>` or `HashSet<T>` is freed first, then its elements drop in order (a dictionary's entries in insertion order, the key before the value), then the storage that held them;
- an array's elements drop in order, then its storage: the elements live in the array's own block, so it goes after the last one;
- a `Shared<T>` or `Arc<T>` whose last strong handle goes releases its block first (the block is freed unless a `WeakReference<T>` to it is left), then drops the object it holds;
- a string field is released in its place among the other fields.

```nz
package main;

import std.io.Console;

class Leaf {
    int n;
}

class Node {
    Leaf first = new Leaf();
    public Node? Next { get; set; }
    Leaf last = new Leaf();
}

void Main(string[] args) {
    mut var n = new Node();
    n.Next = new Node();
    Console.WriteLine("built");
    // Freed in this order: n, n.First, n.Next, n.Next.First, n.Next.Last, n.Last.
}
```

`IDisposable.Dispose` observes this order: an object's `Dispose` runs first, while its fields are still there, then its fields are dropped in declaration order, each completely (its own `Dispose` included) before the next; `Diag.LiveObjects()` and the `NZ_ALLOC_REPORT=1` report are read between statements. The rule is NZ's own; it is the parent-before-members order. Each field's value is read before its object is freed, so no drop reads freed memory, and nothing is freed while a borrow of it lives (the borrow rules above). The fields declared after a chain's link drop only once the rest of the chain has, so they wait while the drop runs; in a long chain the runtime keeps each object's waiting fields in one record, for a class object as large as the object and allocated as it is freed (the allocator can give back that block), for the struct payload of a `Shared<T>` or `Arc<T>` only as large as the waiting fields, so dropping a chain of one class takes about the memory the chain held (see [Appendix B](../appendix-b-current-behavior.md), "Dropping a deep structure needs only a bounded stack").

## `?` leaves the function like `return`

When `?` finds an error (an `Err`, or no value), the function returns at once, from the middle of the expression, and the exit frees what `return` would, in the same order:

1. The operand was evaluated once, where it stands, into a value of its own; a variable read as the operand was moved.
2. The error moves into the function's result before anything is dropped, as `return` computes its value first. On success the `Ok` value (or the optional's value) moves out instead; nothing is left to drop either way.
3. What the statement holds so far is freed: values made on the spot that nothing took yet, and owned values already taken by a call, a constructor, a tuple, a record or a collection being built (the call never happens, so they would have no owner). Run-time lends of shared objects taken for a call that never happens are given back, and a list element passed by `ref` is not written back.
4. The `defer`s and drops of every open scope run, innermost scope first, each scope's actions in their one reverse order of registration. A variable or a `defer` written after the `?` was not registered yet, so it is not touched.
5. The function's last drops run (values made on the spot that pattern variables test), and it returns.

```nz output="defer 1\nerr fail\ndefer 1\nok 1\n"
package main;

import std.io.Console;
import std.diag.Diag;
import std.result.{Result, Ok, Err};

class Box {
    int n;
}

int Use(Box b, int n) {
    return n;
}

Result<int, string> Check(bool fail) {
    if (fail) {
        return new Err<string>("fail");
    }
    return new Ok<int>(1);
}

Result<int, string> Steps(bool fail, long start) {
    Box a = new Box();
    defer Console.WriteLine($"defer {Diag.LiveObjects() - start}");
    Box b = new Box();
    // On failure the new Box taken by `Use` is freed, then `b`, then the defer runs, then `a`.
    int n = Use(new Box(), Check(fail)?);
    Box c = new Box();
    return new Ok<int>(n);
}

string Show(Result<int, string> r) => r switch {
    Ok<int> ok => $"ok {ok.Value}",
    Err<string> e => $"err {e.Error}",
};

void Main(string[] args) {
    long start = Diag.LiveObjects();
    Console.WriteLine(Show(Steps(true, start)));
    Console.WriteLine(Show(Steps(false, start)));
}
```

For the move analysis `?` is a `return` on one path: a `defer` that reads a variable moved before the `?` is an error, and a `ref` parameter moved from must hold a value again at every `?`, as at every `return`. The operand is consumed on both paths:

```nz error="use of moved value"
package main;

import std.result.{Result, Ok};

class C {
    public int N { get; set; }
}

Result<C, string> Make() {
    return new Ok<C>(new C());
}

Result<int, string> Twice() {
    Result<C, string> r = Make();
    C c = r?;
    var again = r;
    return new Ok<int>(c.N);
}

void Main(string[] args) {
}
```

## Strings

A `string` is an immutable value that is copied freely: assigning it, passing it by value, returning it, and storing it in a field, an element or a tuple make a copy, and every copy stays usable. A tuple whose only members that hold something are strings is copied freely too. A struct or union that holds a string moves, and its copy is written `.Clone()` ([Copies and `Clone()`](#copies-and-clone)); a string itself is never refused by the borrow rules.

Underneath, a computed string (made by `+`, an interpolation or a library call) is one block: a reference count followed by the bytes. Every holder (a variable, a field, an element, a by-value parameter, a temporary of a statement) keeps one count, and the last one to go frees the block, at the same points where owned values are dropped. A string literal is static and is never counted or freed. `a + b + c` makes one string, with one allocation. `NZ_ALLOC_REPORT=1` prints the computed strings still alive at exit on a second line, `nz: live strings = M`, and `Diag.LiveStrings()` returns that count while the program runs. Strings reached from an `Arc<T>` payload are counted with atomic operations, so they may be released on any thread. (They are marked when the `Arc` is made, which is enough because an `Arc` payload cannot change.) In a program that starts a thread ([7.2](../07-concurrency-and-parallel-programming.md#72-parallel-programming)), every string is counted with atomic operations from the start, since a string may reach another thread through a move, a `Mutex<T>` or an `RwLock<T>`.

An `in string` (or `in string?`) parameter holds a counted copy of the argument, made when the call starts. A callee that replaces the original through another path (a shared object in a cell, a `ref` of the same variable, a static) still sees the value the call started with.

```nz output="old\nnew\n"
package main;

import std.io.Console;
import std.memory.RefCell;
import std.memory.Shared;

class Box {
    public string Label { get; set; } = "old";
}

void Show(in string s, Shared<RefCell<Box>> other) {
    other.BorrowMut().Label = "new";
    Console.WriteLine(s);
    Console.WriteLine(other.Borrow().Label);
}

void Main(string[] args) {
    var b = new Shared<RefCell<Box>>(new RefCell<Box>(new Box()));
    Show(in b.Borrow().Label, b);
}
```

## Generics

A generic function body is checked **once**, with `T` treated as an owned type, whatever the callers use. So the usual rules apply to values of type `T` inside it, and `Swap<T>` works for numbers and for objects alike:

```nz output="2 1 20 10\n"
package main;

import std.io.Console;

class Box {
    public int N { get; set; }
}

void Swap<T>(ref T a, ref T b) {
    T t = a;
    a = b;
    b = t;
}

void Main(string[] args) {
    mut int x = 1;
    mut int y = 2;
    Swap(ref x, ref y);
    mut Box p = new Box();
    p.N = 10;
    mut Box q = new Box();
    q.N = 20;
    Swap(ref p, ref q);
    Console.WriteLine($"{x} {y} {p.N} {q.N}");
}
```

The consequence: a generic function that takes an element out of a `List<T>` is refused, even if only `int` ever uses it, because for an owned `T` that would move out of the list:

```nz error="cannot move out of a collection element"
package main;

import std.collections.List;

T First<T>(ref List<T> xs) {
    return xs[0];
}

void Main(string[] args) {
    mut List<int> l = new List<int>();
    l.Add(1);
    int n = First(ref l);
}
```

**Generic struct instances.** A tuple, and a generic struct or union written `[#Copy]`, takes its kind from its type arguments: with `[#Copy] struct Pair<T>`, `Pair<int>` is copied, `Pair<C>` (with `C` a class) and `Pair<string>` move. Without the mark every instance moves. A struct that nests generic structs inside one another is classified per instance, and each distinct instance is counted once however many fields repeat it: `W<W<W<int>>>` with three fields of `T` in a `[#Copy]` struct `W` is three instances, copied freely, also inside a tuple of several copies of itself. Past the limits the compiler stops and treats the struct as one that moves, the stricter kind: more than 64 structs held inside one another by value, more than 100,000 distinct struct instances inside one type, or type arguments nested more than 16 levels or with more than 512 parts (a generic that uses itself with ever larger types, which `nzc build` refuses as `generic instantiation too deep`).

**Size of a value held in place.** A struct, tuple or union lives where it is held: a local or a parameter on the stack, a field inside its object, and a value made by `new` on the stack first, before it is stored anywhere. A value larger than 1 MiB (1,048,576 bytes, counting each part's size without padding; a class, list, array, string or handle counts as its reference) is refused (NZ1700) wherever it is declared or made: a local (also a `foreach`, deconstruction or pattern variable), a parameter or return type (also of a local function), a field or property, and `new` of such a type, because making or copying it would overflow the stack. Keep its large parts in classes or behind `Shared<T>` handles instead; a `List<T>` of such values cannot be filled either, since each element is made on the stack before `Add` copies it. A type whose size the compiler cannot finish counting (one that names ever new instances of a generic type held by value) is refused the same way. `W<W<...<int>...>>` with three fields of `T` in `W` is under the limit 11 levels deep and over it 12 levels deep. Not checked: a value made by other expressions (a tuple literal, a call) that is never stored, and instances made only inside generic bodies.

## Interface values

An interface value owns its object, exactly as a class variable does: converting a class value to an interface moves it (a fresh object is simply owned by the interface value), assigning or passing an interface value without a modifier moves it, and dropping it drops the object through the object's own drop code, whatever its class. Converting to an inherited interface moves too. An `in` argument converted to an interface borrows: the callee sees the object and the caller keeps it.

A call through an interface cannot see which method runs, so the signature of the member decides what the call borrows, as for any method: a member written `mut` borrows the receiver for writing (so it cannot be called through an `in` parameter), and any other member borrows it for reading (`in this`). A method that implements a member without `mut` cannot be `mut` (NZ2881) and must not change the object in it: a write is error NZ2731, and a call of a member that changes the object is NZ2732. A default member without `mut` calls no `mut` member of its object either (NZ2732). An implementation without `mut` of a `mut` member is fine. A call on a value of a type parameter follows the signature of the member its constraint gives. A struct is never held in an interface value; through a constraint its methods are called directly, with the struct's own receiver rule. `readonly` is not written on a method: a method without `mut` already only reads its object, and `readonly` there is an error.

~~~nz error="`Bump` on `c`, which it changes"
package main;

interface ICounter {
    int Peek();
    mut void Bump();
}

void Show(in ICounter c) {
    c.Bump();
}

void Main(string[] args) { }
~~~

## Class hierarchies

A derived object converted to one of its base classes is the same object: `Animal a = dog;` moves it, an `in Animal` argument borrows it, and a `ref Animal` parameter takes only an `Animal` variable (the callee could store another kind of animal in it). A `List<Dog>` does not convert to a `List<Animal>`. Whatever the type of the variable, list or field holding it, an object is dropped as its real class: everything a `Dog` owns is freed when an `Animal` variable holding it ends. The drop of an object runs the `Dispose` that each class of its chain declares, the most derived first, then frees the object and drops its fields, the base class's fields first, each class's in declaration order.

A call of a `virtual`, `abstract` or `override` member may run any override, so the signature of the member decides, as for interfaces: a member written `mut` borrows the receiver for writing, any other one borrows it for reading. An override cannot be `mut` when the member it overrides is not (NZ2880), and an override without `mut` must not change the object (NZ2731 for a write, NZ2732 for a call that changes it), also through an object the object holds; an override without `mut` of a `mut` member is fine. A `sealed` member, a member of a class with no derived class, and `base.M()` run one known body, so their own inference decides. An inherited method keeps the inference of its body in the class that declares it.

A base class's constructor runs before the derived constructor assigns its fields. A constructor of a class with derived classes may therefore not call, on `this`, a member that could reach an override (directly, or through other methods it calls), and may not use `this` as a value. Calls of members that reach no override, and reads and writes of its own fields, are fine.

~~~nz error="`Bump` on `a`, which it changes"
package main;

class Counter {
    public int N { get; set; }
    public virtual int Peek() { return N; }
    public mut virtual void Bump() { }
}

class Loud : Counter {
    public override int Peek() { return N; }
    public override mut void Bump() { N++; }
}

void Show(in Counter a) {
    int n = a.Peek();
    a.Bump();
}

void Main(string[] args) { }
~~~

## `IDisposable`: cleanup follows ownership

`Dispose` of a type implementing `IDisposable` runs exactly once, at the drop of the value, wherever ownership puts it: the end of the owner's scope by any exit (`return`, `break`, `continue`, `?`, the end of a `switch` section, a `using` block), a replacement (`x = other;` disposes the old value at once), the drop of an object, list, dictionary or handle that holds it, or the end of the callee that took it by value. Moving a value moves its cleanup; a conditionally moved variable is disposed only on the paths where it still holds the value. `defer`s and drops (with their `Dispose`) run in one reverse registration order. `Abort` stops the program without running `Dispose`. A struct that implements `IDisposable` is an owned type: it moves instead of being copied. `x.Dispose()` written in a program ends `x` early, as a move does: it drops `x` there (so `Dispose` runs, then the fields are dropped), the end of the scope drops nothing more, and a later use of `x` or a second call is a use of a moved value. It is allowed on a variable the code owns, a local or a parameter passed by value (also of a type parameter bound by `IDisposable`), and `x?.Dispose()` ends an optional `x` whether or not it was null. On an `in` or `ref` parameter, a field, an element, `this` (a bare `Dispose()`, `this.Dispose()`, `base.Dispose()`), or through `Shared<T>` and `Arc<T>` it is an error: that value belongs to its owner, which disposes it at its drop. An explicit `x.Dispose()` is an ordinary call for exceptions: an exception that leaves the `Dispose` of `x` (or of a class of its chain) reaches the `catch` around the call, after `x` has been dropped all the same (its fields and its memory), so nothing is dropped twice and nothing leaks. An exception that leaves a `Dispose` run by an implicit drop (the end of a scope, a replacement, the end of a `using` block, or the drop of what `x` owns) stops the program: no `catch` can be around the place where such a drop runs. The `Dispose` that implements `IDisposable` cannot also implement another interface's `Dispose`.

A replaced or removed value is taken out of its place before it is dropped: an assignment saves the old value, stores the new one, then drops the saved one; `Clear`, `RemoveAt` and `Remove` of a list or dictionary take what they remove out first and drop it with the statement's temporaries, after the call's lends end. So a `Dispose` that reaches the same place again (through a `Shared` or weak back edge, a static) sees the new value, and nothing is dropped twice. At normal exit the statics are dropped in rounds until none holds a value, since a `Dispose` may fill one again. What a `Dispose` releases (a field set to `null` or replaced, a local leaving its scope, `Clear`) is never dropped inside it: a value that has a `Dispose` of its own, a class object or a struct, waits until that `Dispose` returns and the object that ran it has been dropped, then the waiting values are dropped in the order they were released, each completely before the next. This also holds for such a value reached inside what was released (a plain object, a struct field, a list, dictionary, array, optional, union or `Shared` payload). It is the same at every depth, so a chain released link by link (`Next = null;` in `Dispose`) needs a bounded stack however long it is and whatever its links go through. Anything else it releases is dropped at once: a `Shared` handle held directly or in a value without a `Dispose` (a list, dictionary, array, plain object, struct) counts down when it is released, so a `WeakReference` sees the object gone in the next statement; a handle inside a value that has a `Dispose` counts down when that value is dropped.

```nz output="close g\ndeferred\nclose f\n"
package main;

import std.io.Console;

class Log : IDisposable {
    public string Name { get; init; } = "";
    public void Dispose() { Console.WriteLine($"close {Name}"); }
}

void Main(string[] args) {
    var f = new Log { Name = "f" };
    defer Console.WriteLine("deferred");
    var g = new Log { Name = "g" };
}
```

## Statics

A static is a place with one storage for the whole program, like a variable that never goes out of scope: it can be passed by `ref`, and two `ref` arguments naming it overlap. Rules are not suspended inside `unsafe`: `unsafe` allows the use of mutable statics and the pointer features of [Pointers and `fixed`](#pointers-and-fixed), nothing more.

An **owned static** (guide section [5.16](../05-object-oriented-programming.md#516-static)) owns its value for the whole program. Nothing moves out of it, as out of a field; assigning drops the old value once the new one is computed; the program drops it at normal exit in reverse declaration order.

Any call may replace a static, and the analysis sees one function at a time. So while a `foreach` iterates over something an owned static holds, while a pattern variable borrows from one, while an argument or receiver already holds part of one, or while an assignment or index has fixed an object inside one, a call that may run NZ code is refused or ends the borrow. A `ref` argument that names the whole static is the exception, up to the call it is for: in `Fill(ref cache, Reset())` it is an address, read when `Fill` runs. A `ref` that a variable keeps is a borrow like any other: no call that may run NZ code comes between `ref Node? h = ref head;` and the last use of `h`. After such a call, write `ref head` again.

Code also runs where no call is written: the constructor of a `new`, a lambda given to a library method, `ToString` in an interpolated string, and `Dispose` when a value is dropped. Each counts as a call when its body may replace a static.

**Calling an `unsafe` function needs `unsafe`**: a call of an `unsafe` function or method, or of any method of an `unsafe` type, and `new T()` when a field initializer of an `unsafe` type is not a constant expression (a call, a `new`, a write or a read of a static), are written inside `unsafe`. The rule is lexical: it is checked where the call is written and does not spread to callers.

**The `unsafe` block is the vouch point.** The callee of the call that lends the static is not checked across functions. When that callee assigns the static from `unsafe` code, whether it is an `unsafe` function or method receiving the static by `in`, `ref` or as its receiver (or a field inside it by `ref`), or a safe function that does the write inside an `unsafe { }` block, the caller reads freed memory. A safe function containing such a block is as dangerous to the caller that lends it the static as an `unsafe` function is. The vouch sits with the `unsafe` block wherever it appears: the programmer who writes it vouches that nothing lent is freed by it.

## Shared objects

Ownership with one owner covers most data. When a value really has several owners, such as a node reached from two parents, `std.memory` gives three handle types (tier 2 of the [Memory Model](Memory-Model.md)):

- `Shared<T>` shares one object on one thread; its counts are not atomic.
- `Arc<T>` shares a read-only object; its counts are atomic.
- `WeakReference<T>` reaches a `Shared<T>` object without keeping it alive.

`new Shared<T>(v)` moves `v` into a new block. Copying a handle does not copy the object: it shares it and counts one more holder, and every holder releases it once, in the same places an owned value is dropped. The last strong handle drops the object. The payload is a class, a struct, a tuple, a list or an array; a handle of a number or another scalar is refused, also where a generic call makes `T` a scalar:

~~~nz error="`Shared<int>` is not supported"
package main;

import std.memory.Shared;

void Main(string[] args) {
    var n = new Shared<int>(1);
}
~~~

The object's members, indexer and methods are reached through the handle, **for reading only**. Other handles may name the same object, and a borrow taken through one of them must stay valid, so nothing of the object changes through a handle: no field or element write, compound assignment, `++` or `--`, property `set`, `mut` method, library method that changes its object (`Add` on a list field), `this ref` extension, `ref` or `out` of a part, and no write through a `foreach` or pattern variable that borrows from the object. A handle that `TryGetTarget` gives is the same. A pattern that borrows a part for writing (`s.Part is ref Part p`) is not supported yet (NZ2871). Each of the others is error NZ2872:

~~~nz error="cannot change the object of `Shared<Counter>` through the handle, which reaches it for reading only"
package main;

import std.memory.Shared;

class Counter {
    public int N { get; set; }
}

void Main(string[] args) {
    var c = new Shared<Counter>(new Counter());
    c.N += 1;
}
~~~

A part that changes sits in a [cell](#changing-a-value-through-a-read-only-path-cellt-and-refcellt): a `Cell<T>` for plain data, changed with `Set`, or a `RefCell<T>` for anything else, changed through `BorrowMut()`. The help of the error names both, such as "make `N` a `Cell<int>` and change it with `Set`, or hold the object in a `Shared<RefCell<Counter>>` and change it through `BorrowMut()`". A field that is itself a handle (`Shared<Node>? Next`, `WeakReference<Node>? Parent`) cannot sit in a `RefCell<T>` (`RefCell<Shared<Node>>` is not supported yet), so the whole object goes in a cell: `Shared<RefCell<Node>>`, and `WeakReference<RefCell<Node>>` for a weak handle to it. Replacing the handle variable itself (`h = new Shared<T>(...)`) does not change the object; it needs `mut` on the variable, as any assignment does.

Below, `Counter` keeps its count in a `Cell<int>`, so it changes through any handle, also an `in` parameter that holds one: `in` keeps the handle from being replaced, and the cell is what changes. `Shared.StrongCount(s)` and `Shared.WeakCount(s)` read the counts. `w.TryGetTarget(out Shared<T>? s)` returns whether the object is still alive, with a handle that holds it in `s`, or null once the object is gone:

```nz output="2 2\n2\n-1\n"
package main;

import std.io.Console;
import std.memory.Cell;
import std.memory.Shared;
import std.memory.WeakReference;

class Counter {
    Cell<int> n = new Cell<int>(0);

    public void Bump() {
        n.Set(n.Get() + 1);
    }

    public int Value() {
        return n.Get();
    }
}

void Bump(in Shared<Counter> c) {
    c.Bump();
}

void Main(string[] args) {
    mut var a = new Shared<Counter>(new Counter());
    mut var b = a;
    Bump(in a);
    Bump(in b);
    Console.WriteLine($"{a.Value()} {Shared.StrongCount(a)}");
    var w = new WeakReference<Counter>(a);
    b = new Shared<Counter>(new Counter());
    w.TryGetTarget(out mut Shared<Counter>? held);
    Console.WriteLine($"{held?.Value() ?? -1}");
    held = null;
    a = b;
    w.TryGetTarget(out held);
    Console.WriteLine($"{held?.Value() ?? -1}");
}
```

`==` on two handles compares identity, not content. The handle `TryGetTarget` writes keeps the object alive as long as the variable holds it: above, `held` is set to null before `a` is replaced, so the object can go.

A borrow of a part of a shared object is not kept beyond the call it is lent to: `in List<string> r = in s.Items;`, a function that returns an `in` borrow of a part it was lent through a handle, and `return in h.Items` are refused (`not supported yet`). Copy what you need, or reach the part through the handle where it is used.

### `foreach` through a handle

A `foreach` over a `Shared<T>` or an `Arc<T>` whose payload is a list or an array walks the payload. The loop variable borrows each element for reading, as over a plain list, and the handle the loop walks is frozen like any collection: replacing the handle in the body is an error.

```nz output="6 3\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.Shared;

void Main(string[] args) {
    mut var l = new List<int>();
    l.Add(1);
    l.Add(2);
    l.Add(3);
    var a = new Shared<List<int>>(l);
    var b = a;
    mut int sum = 0;
    foreach (var x in a) {
        sum += x;
    }
    Console.WriteLine($"{sum} {b.Count}");
}
```

Since nothing changes through a handle, no other handle can add to the list or replace one of its elements while the loop walks it, and the loop variable cannot change its element either: a write through it, or through a pattern variable bound under it, is NZ2872. A part of an element that changes sits in a cell, which checks its own borrows when the program runs (see [`Cell<T>` and `RefCell<T>`](#changing-a-value-through-a-read-only-path-cellt-and-refcellt)):

```nz output="2 3\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.RefCell;
import std.memory.Shared;

class Group {
    public RefCell<List<int>> Items { get; set; } = new RefCell<List<int>>(new List<int>());
}

void Main(string[] args) {
    mut var l = new List<Group>();
    l.Add(new Group());
    l.Add(new Group());
    var groups = new Shared<List<Group>>(l);
    foreach (var g in groups) {
        g.Items.BorrowMut().Add(3);
    }
    Console.WriteLine($"{groups.Count} {groups[1].Items.Borrow()[0]}");
}
```

An `Arc<T>` object is read-only, so the loop variable cannot change the objects in its list either:

~~~nz error="cannot change an object through `Arc<List<Item>>`"
package main;

import std.collections.List;
import std.memory.Arc;

class Item {
    public int N { get; set; }
}

void Main(string[] args) {
    mut var l = new List<Item>();
    l.Add(new Item());
    var items = new Arc<List<Item>>(l);
    foreach (var it in items) {
        it.N = 1;
    }
}
~~~

A `WeakReference<T>` is not iterated: upgrade it with `TryGetTarget(out Shared<T>? s)`, check `s` against `null` and iterate that.

### `Arc<T>` is read-only

An `Arc<T>` object is shared and never changed. `Arc.StrongCount(a)` reads its count:

```nz output="api:8080 2\n"
package main;

import std.io.Console;
import std.memory.Arc;

class Config {
    public string Name { get; set; } = "";
    public int Port { get; set; }
}

void Main(string[] args) {
    mut Config c = new Config();
    c.Name = "api";
    c.Port = 8080;
    var cfg = new Arc<Config>(c);
    var copy = cfg;
    Console.WriteLine($"{copy.Name}:{copy.Port} {Arc.StrongCount(cfg)}");
}
```

Writing through it is refused:

~~~nz error="cannot change an object through `Arc<Config>`"
package main;

import std.memory.Arc;

class Config {
    public int Port { get; set; }
}

void Main(string[] args) {
    var cfg = new Arc<Config>(new Config());
    cfg.Port = 1;
}
~~~

The error says how to share an object that changes: a `Shared<T>` with a `Cell<T>` or `RefCell<T>` inside. The same holds for every other way to name a part of the object: a loop variable or a pattern variable (`if (cfg.Inner is Inner i)`) that borrows from it, and a part chosen with `?:`, `??` or `switch` (`(c ? cfg.Inner : mine).Port = 1`).

An `Arc<T>` cannot hold, at any depth, a `Shared<T>` or a `WeakReference<T>`, whose counts are not atomic:

~~~nz error="cannot hold `Shared<Node>`, whose count is not atomic"
package main;

import std.memory.Arc;
import std.memory.Shared;

class Node {
    int n;
}

class Holder {
    Shared<Node>? inner;
}

void Main(string[] args) {
    var h = new Arc<Holder>(new Holder());
}
~~~

A `WeakReference` to an `Arc<T>` is not supported yet.

### Cycles leak; break them with a weak reference

Two shared objects that hold strong handles to each other keep each other alive, so neither is ever freed. Such a leak is not silent: the objects stay in `Diag.LiveObjects()` and `nzc test` reports them. The fix is the usual one: make the back edge, such as a child's link to its parent, a `WeakReference<T>`. `examples/graph.nz` builds a small graph this way and ends with no live objects. Below, every child holds a weak link to its parent, and each node sits in a `RefCell<T>` so that its links can be set through a handle; when the last outside handle goes, each node is dropped once, parents first, and each weak link outlives its object safely:

```nz output="a 3 1\ndrop root\ndrop a\ndrop b\nend\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.RefCell;
import std.memory.Shared;
import std.memory.WeakReference;

public class Node : IDisposable {
    public string Name { get; set; }
    public WeakReference<RefCell<Node>>? Parent { get; set; }
    public List<Shared<RefCell<Node>>> Children { get; set; } = new List<Shared<RefCell<Node>>>();

    public Node(string name) {
        this.Name = name;
    }

    public void Dispose() {
        Console.WriteLine("drop " + Name);
    }
}

Shared<RefCell<Node>> Child(in Shared<RefCell<Node>> parent, string name) {
    var c = new Shared<RefCell<Node>>(new RefCell<Node>(new Node(name)));
    c.BorrowMut().Parent = new WeakReference<RefCell<Node>>(parent);
    parent.BorrowMut().Children.Add(c);
    return c;
}

void Main(string[] args) {
    {
        var root = new Shared<RefCell<Node>>(new RefCell<Node>(new Node("root")));
        var a = Child(in root, "a");
        var b = Child(in a, "b");
        mut Shared<RefCell<Node>>? up = null;
        if (b.Borrow().Parent!.TryGetTarget(out up) && up != null) {
            Console.WriteLine($"{up!.Borrow().Name} {Shared.StrongCount(a)} {Shared.WeakCount(a)}");
        }
    }
    Console.WriteLine("end");
}
```

`a` has three strong handles while `up` is alive (`a` itself, the list of `root` and `up`) and one weak one (the link of `b`).

### Changing a value through a read-only path: `Cell<T>` and `RefCell<T>`

A value reached through a read-only path, such as an `in` parameter, `this` in a getter or in a method without `mut`, or a `readonly` field, cannot change: that is what keeps a borrow of it valid. Some values must change anyway, such as a counter, a cache filled on first read, or a list that several owners add to. `std.memory` has two cells for them. Each holds its value inline, with no allocation of its own, and lets it change through a read-only path, with a rule that keeps borrows safe:

- `Cell<T>` holds plain data (numbers, `bool`, `char`, enums, pointers and `[#Copy]` types). It never lends the value inside: `Get()` copies it out, `Set(v)` copies a new one in, and `Replace(v)` does both. Nothing borrows the value, so nothing is checked when the program runs.
- `RefCell<T>` holds any other value, such as a list, an object or a string. `Borrow()` reaches it for reading and `BorrowMut()` for writing, and `Replace(v)` takes it out and puts `v` in. Its borrows are counted when the program runs.

Every member of both takes the cell by `in`, so a cell changes through any path:

```nz output="1 2\n13 0\n"
package main;

import std.io.Console;
import std.memory.Cell;

class Hits {
    readonly Cell<int> count = new Cell<int>(0);

    public int Next {
        get {
            count.Set(count.Get() + 1);
            return count.Get();
        }
    }
}

void Bump(in Cell<int> c) {
    c.Set(c.Get() + 10);
}

void Main(string[] args) {
    var h = new Hits();
    Console.WriteLine($"{h.Next} {h.Next}");
    var c = new Cell<int>(1);
    Bump(in c);
    Action inc = () => c.Set(c.Get() + 1);
    inc();
    inc();
    Console.WriteLine($"{c.Replace(0)} {c.Get()}");
}
```

A cell itself **moves**, also a `Cell<int>`, so there is never a second cell that changes on its own by accident. A struct with a cell in it moves too and cannot be `[#Copy]`. To use a cell under another name, keep a borrow of it, `in var c = in h.Count;`. For a new cell that starts with the same value, write `new Cell<int>(h.Count.Get())`.

```nz output="5 9\n"
package main;

import std.io.Console;
import std.memory.Cell;

class Page {
    public Cell<int> Hits { get; } = new Cell<int>(0);
}

void Main(string[] args) {
    var page = new Page();
    in var hits = in page.Hits;
    hits.Set(5);
    var other = new Cell<int>(page.Hits.Get());
    other.Set(9);
    Console.WriteLine($"{page.Hits.Get()} {other.Get()}");
}
```

~~~nz error="use of moved value `a`"
package main;

import std.io.Console;
import std.memory.Cell;

void Main(string[] args) {
    var a = new Cell<int>(1);
    var b = a;
    b.Set(2);
    Console.WriteLine(a.Get());
}
~~~

A struct that holds a cell is lent where it is stored: a change through an `in` parameter, a method, a `foreach` variable, a pattern variable (`list[0] is Counter c`) or the parameter of a lambda reaches the element of a list, a dictionary or an optional. A member that gives a copy (`GetOrAdd`, `Peek`, `Find`) is refused for such a struct, as for any value that moves. An existing struct that holds a cell cannot be passed where the parameter is `in` an optional or a union of its type (`in Counter? c`), since the converted value would be a copy (NZ4631): let the parameter take the type of the value, or declare the variable or element as a `Counter?`. A type that moves is refused as the `T` of a `Cell<T>`, since `Get()` would have to copy it:

~~~nz error="`Cell<string>` holds plain data only"
package main;

import std.memory.Cell;

void Main(string[] args) {
    var name = new Cell<string>("a");
}
~~~

A change through a lent struct reaches the stored one:

```nz output="3\n5\n"
package main;

import std.collections.List;
import std.io.Console;
import std.memory.Cell;

struct Counter { public Cell<int> count = new Cell<int>(0); }

void Mark(in Counter c) { c.count.Set(3); }

void Main(string[] args) {
    mut var list = new List<Counter>();
    list.Add(new Counter());
    Mark(in list[0]);
    Console.WriteLine(list[0].count.Get());
    foreach (var c in list) {
        c.count.Set(5);
    }
    Console.WriteLine(list[0].count.Get());
}
```

A borrow of a `RefCell<T>` lasts while the expression it is written in runs: the call it is lent to, the method it is the receiver of, the `foreach` that walks it. It is used where it is written, as `log.BorrowMut().Add(s)`, `foreach (var s in log.Borrow())` or `Total(in log.Borrow())`:

```nz output="ab\ncde\n2 5\n2 0\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.RefCell;

class Log {
    public RefCell<List<string>> Lines { get; set; } = new RefCell<List<string>>(new List<string>());
}

void Note(in Log log, string s) {
    log.Lines.BorrowMut().Add(s);
}

int Total(in List<string> lines) {
    mut int n = 0;
    foreach (var s in lines) {
        n += s.Length;
    }
    return n;
}

void Main(string[] args) {
    var log = new Log();
    Note(in log, "ab");
    Note(in log, "cde");
    foreach (var s in log.Lines.Borrow()) {
        Console.WriteLine(s);
    }
    Console.WriteLine($"{log.Lines.Borrow().Count} {Total(in log.Lines.Borrow())}");
    var old = log.Lines.Replace(new List<string>());
    Console.WriteLine($"{old.Count} {log.Lines.Borrow().Count}");
}
```

The value of `Borrow()` or `BorrowMut()` cannot be kept in a variable, a field or a return value, and nothing changes through `Borrow()`:

~~~nz error="cannot change the `List<string>` of a `RefCell<List<string>>` through `Borrow()`"
package main;

import std.collections.List;
import std.memory.RefCell;

void Main(string[] args) {
    var log = new RefCell<List<string>>(new List<string>());
    log.Borrow().Add("start");
}
~~~

The same holds for a borrow that a method returns out of the cell: a `str`, a `Span<T>`, a `ReadOnlySpan<T>` or an `in T` result is used within the expression that makes it, and keeping it is an error (NZ2871), whether or not the cell changes later. An `in T` result may also be read behind `?.`; a `str` or a span may not (NZ4906), so test the value for null first. Copy what you keep: `.ToString()` copies a `str` and `.ToArray()` a span. To read one number, read it in the same expression, as in `int n = s.Borrow().child?.Items()?.Count ?? -1;`.

~~~nz error="a borrow of a part of a `RefCell<T>` that outlives the call it is lent to"
package main;

import std.io.Console;
import std.memory.RefCell;

class Doc {
    string title = "abc";
    public str Tail() => in title[1..];
}

void Main(string[] args) {
    var doc = new RefCell<Doc>(new Doc());
    str tail = doc.Borrow().Tail();
    Console.WriteLine(tail);
}
~~~

```nz output="bc\n"
package main;

import std.io.Console;
import std.memory.RefCell;

class Doc {
    string title = "abc";
    public str Tail() => in title[1..];
}

void Main(string[] args) {
    var doc = new RefCell<Doc>(new Doc());
    string tail = doc.Borrow().Tail().ToString();
    doc.Replace(new Doc());
    Console.WriteLine(tail);
}
```

When the program runs, a borrow of a part of the value lends the cell until the call returns or the loop is left: an `in`, `ref` or `out` argument of any part, also an element of a collection in the cell; a view of a part (a span of a list or an array, or a `str` that a method returned), as an argument, an operand or the subject of a loop; a receiver that owns something, also in a call through an interface; the object of a `Shared<T>` or `Arc<T>` that lies in the cell, while a method of it runs; a value whose own `ToString()` a text calls (`$"{s.Borrow().item}"`); and the collection of a `foreach` that owns something. So a call that only adds to the list whose element it was lent stops as well: make the change before or after the call. A string of the cell passed as a `str` (`First(s.Borrow().name, s)`) takes no lend: the text is kept until the call returns, also when the cell gets another string. Replacing or changing a part through `BorrowMut()` needs the cell unlent. The cell is lent as a whole, so two `ref` arguments of one call cannot both reach it, even for two different `int` fields. A conflict stops the program with `nz: RefCell changed while it is borrowed`, `nz: RefCell borrowed for writing while it is borrowed for reading` or `nz: RefCell borrowed for reading while it is borrowed for writing`, before any memory is touched:

```nz stderr="nz: RefCell changed while it is borrowed" exit="1" stdout="1\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.RefCell;

void Main(string[] args) {
    var r = new RefCell<List<int>>(new List<int>());
    r.BorrowMut().Add(1);
    foreach (var x in r.Borrow()) {
        Console.WriteLine(x);
        r.BorrowMut().Add(x);
    }
}
```

Reading a part that owns nothing, such as an `int` field, takes no lend, but a read through `Borrow()` while a `ref` or `out` argument of the cell is lent stops with `nz: RefCell borrowed for reading while it is borrowed for writing`. A value that copies goes in a `Cell<T>` instead (`new RefCell<int>(0)` is refused). The compiler checks the rest: while a borrow through a cell is in use, the cell cannot be moved, replaced or dropped, as with any borrow.

Shared objects that change hold a cell. A `Shared<RefCell<T>>` is an object that every handle may change through `BorrowMut()` under these checks, and a `Shared<Cell<int>>` a counter. A `mut` call through `BorrowMut()` needs no `mut` on the variable that holds the handle. On an optional handle, `h?.Borrow()` is not supported yet: test the handle for null first.

```nz output="5 2\n10 2\n"
package main;

import std.io.Console;
import std.collections.List;
import std.memory.Cell;
import std.memory.RefCell;
import std.memory.Shared;

class Item {
    public int N { get; set; }
}

void Main(string[] args) {
    var s = new Shared<RefCell<List<Item>>>(new RefCell<List<Item>>(new List<Item>()));
    var t = s;
    s.BorrowMut().Add(new Item());
    t.BorrowMut()[0].N = 5;
    Console.WriteLine($"{s.Borrow()[0].N} {Shared.StrongCount(s)}");
    var a = new Shared<Cell<int>>(new Cell<int>(0));
    var b = a;
    b.Set(b.Get() + 5);
    a.Set(a.Get() * 2);
    Console.WriteLine($"{b.Get()} {Shared.StrongCount(a)}");
}
```

An `Arc<T>` cannot hold a `Cell<T>` or a `RefCell<T>` at any depth, except inside a `Mutex<T>`: the object of an `Arc<T>` never changes by itself.

Dropping shared objects needs a bounded C stack whatever their shape, as for owned classes: a chain through a field of the payload's own type (`Shared<Node>? Next` in `Node`), a list of handles on each step, alternating types or `Arc<T>` links can be as long as memory allows.

## Constructors and object initializers

`new T(args)` passes each argument to the chosen [constructor](../05-object-oriented-programming.md#57-constructor) by the mode of the parameter it binds to: an argument without a modifier is **moved** into the constructor, an `in` or `ref` argument is lent for the call. A parameter the constructor stores in a field belongs to the new object from then on; one it does not store is dropped when the constructor returns, as in any method (also on an early `return`). The same variable passed twice by value is a use after a move:

```nz error="use of moved value"
package main;

class Node {
    int v;
}

class Pair {
    Node a;
    Node b;

    public Pair(Node a, Node b) {
        this.a = a;
        this.b = b;
    }
}

void Main(string[] args) {
    var n = new Node();
    var p = new Pair(n, n);
}
```

The object exists before its constructor runs, with every field zeroed. A field whose type has no default (a class, a list, a union) is never read while it is zeroed: in a constructor that does not chain, every path assigns it before it is read, before `this` is used (a method call, `this` as a value), and before a local function, a lambda or a `defer` that reads it can run; the arguments of `: this(...)` do not use the object at all; a `required` member, own or inherited, is read in a constructor only after that constructor assigned it, since the object initializer sets it afterwards; and `Dispose` does not run on an object whose constructor or object initializer threw. A field whose type has a default (a number, `bool`, `char`, a `string`, an optional) may be read while zeroed: it reads as its default (a `string` as `""`). A primary constructor's parameters are locals of the field initializers: moving one into two fields is a use after a move.

The values of an object initializer move into the new object's fields, in the order written; the value a field held before (its initial value, or what the constructor stored) is dropped once the new value is computed. Below, the first `Node` is freed: what stays alive is the crate and its new node (the program's `args` array is one more live object):

```nz output="3\n"
package main;

import std.io.Console;
import std.diag.Diag;

class Node {
    int v = 1;
}

class Crate {
    public Node N { get; init; } = new Node();
}

void Main(string[] args) {
    var c = new Crate { N = new Node() };
    Console.WriteLine($"{Diag.LiveObjects()}");
}
```

## Named arguments and extension receivers

The rules below apply to NZ code as written in section [3.7](../03-functional-programming.md#37-function-parameters) of the guide.

Arguments are moved and borrowed **in the order they are written**, whatever parameters they bind to by name; each one is moved or lent with the mode of the parameter it binds to, and a parameter left to its default takes nothing. So `Pair(second: a, first: a)` moves `a` twice and is refused at the second, as written.

The receiver of an [extension method](../03-functional-programming.md#37-function-parameters) is its first parameter. It is lent by that parameter's mode, `this in` for reading and `this ref` for writing, and never moved (a plain `this` is only allowed on copied types, where it is a copy). A `this ref` receiver counts as a receiver the call changes, so it cannot share storage with an argument of the same call, and it cannot change a collection a `foreach` iterates:

```nz error="cannot borrow"
package main;

import std.collections.List;

void Put(this ref List<int> xs, in List<int> ys) { }

void Main(string[] args) {
    mut List<int> l = new List<int>();
    l.Put(in l);
}
```

Through a `Shared<T>` handle, the extension's receiver is the shared object: with `this in` exactly as for the plain call `Get(s)`; with `this ref` the call is refused (NZ2872), since nothing changes through a handle (through an `Arc<T>` too: its object never changes). A `this ref` extension on the value of a `Shared<RefCell<T>>` is called through `BorrowMut()`, as `h.BorrowMut().Put(4)`, and the cell checks it when the program runs. A plain function with a `ref C` parameter does not take a `Shared<C>` at all.

## Properties with accessors

A computed property (accessors with bodies, guide section [5.3](../05-object-oriented-programming.md#53-property-and-method)) has no storage: reading it is a call of its getter, assigning it a call of its setter, so every rule of a method call applies, with the receiver lent the way the accessor needs it. A getter's result is a new value, like a call's: a getter cannot move a field out (`return items;` of an owned field is the field rule), and its result can be kept, lent to an `in` parameter for the call, or dropped at the end of the statement. A setter takes `value` by value, so an owned value assigned to a computed property moves:

```nz error="use of moved value"
package main;

class Item { }

class Bag {
    Item? held;
    public Item Held { set { held = value; } }
}

void Main(string[] args) {
    mut var b = new Bag();
    var i = new Item();
    b.Held = i;
    var j = i;
}
```

A getter or setter that changes its object is a call that changes its receiver: it cannot run on an `in` parameter, and it cannot run while another argument of the same call holds a part of that object. An auto-property (`{ get; set; }`) stores its value like a field and follows the field rules.

## Pointers and `fixed`

Inside `unsafe` a program has pointers (guide section [1.1.4](../01-basic.md#114-pointer)). This is what `unsafe` turns **on**, and nothing else: pointer types and operators, `sizeof` of unmanaged types, `stackalloc`, `fixed`, `NativeMemory`, calls to `extern` functions and to functions with pointers in their signature, and mutable statics. What **stays checked** inside `unsafe`: types, definite assignment, null safety, integer overflow and checked casts, array and list indexes, and the ownership and borrowing of managed values (classes, strings, arrays, lists, owned structs, tuples). Only pointer arithmetic and `p[i]` are unchecked.

Why managed values stay sound:

- **A pointer never points at a managed value.** Its pointee must be unmanaged, so `C*`, `string*` and `List<int>*` do not exist. Drop glue never runs through a pointer, and a pointer never owns.
- **What an owner can free needs `fixed`.** `&` of a class field, an array element, or a `ref` or `in` parameter is refused; `fixed` takes it and **freezes the root** for the block: the root cannot be moved, assigned, dropped, passed by `ref`, or changed by a method that may replace the fixed storage, while its fields can be read and written. The pointer is declared by `fixed`, cannot be changed, and dies at the block's end; temporaries a `fixed` holds are freed on every way out of it (`return`, `break`, `continue`, labeled jumps). Limit: a second `Shared<T>` or `Arc<T>` handle to the same object is not frozen.
- **A pointer cannot leave `unsafe`.** A pointer type can be written, and a pointer value can exist, only in an unsafe context, so a pointer cannot flow into safe code by assignment, return, field, capture, type argument, tuple or optional. The only way out is a cast to `nint` or `nuint`; turning that number back into a pointer needs `unsafe` again.
- **Pointers are copied and never moved.** For the checker a pointer copies and needs no drop; no loan is recorded for `&x`, whose target is unmanaged. A struct with pointer fields may be `[#Copy]` when its other fields copy. Reading a struct of plain data through a pointer, `*p` or `p[i]`, copies its bytes, marked or not, as `unsafe` code answers for what a pointer reaches; a class with pointer fields stays an owner, and its drop frees the object, never what the pointers point at.

What `unsafe` vouches for: a pointer to a local that has gone out of scope (`return &x;` from an `unsafe` function is accepted), a write past the end of a buffer, a misaligned read through a pointer cast, a write through a pointer into an object lent by `in`, a double `Free`. The compiler does not see these; the sanitizers find them in tests. A pointer write can also corrupt memory next to its target, including a managed object's fields: that is undefined behaviour, which the program that writes `unsafe` takes on.

A static array can be a `fixed` root, and the block itself cannot assign that static. The compiler does not see a function called inside the block that assigns it: the old array is freed and the pointer is left without memory. So do not call such a function while a static is fixed.

## Not supported yet

A few forms that would need more of the checker are refused with a message that begins `not supported yet:` and says how to rewrite them, for example calling a method through `?.` on a struct that owns something and is not stored in a variable. They are errors, never silent wrong code. The words `not supported yet` mark a gap in the compiler, as against a rule of the language; the JSON output of `nzc` says so in its `kind` field ([Compiler](Compiler.md#diagnostics-for-tools)).
