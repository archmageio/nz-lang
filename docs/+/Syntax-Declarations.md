# Syntax Reference, Part 2: Declarations

This page lists how a program is declared: source files and packages, types, members, parameters, generics, interfaces, inheritance, delegates and events, attributes, preprocessor directives, async code, exceptions, reflection, unsafe code, and the ownership rules that exist only in NZ. [Part 1](Syntax-Reference.md) covers the rest: lexical structure, literals, operators and precedence, built-in types, variables, expressions, statements and patterns.

## How to read this page

Every construct has a short entry: the syntax, a sentence or two on what it does, and an example.

Every NZ code block on this page is a whole program and is checked by the docs test; a block that shows an error message is a program the compiler refuses today. Blocks shown as plain text are not checked, because the compiler does not accept them yet.

## Contents

1. [Source files and packages](#1-source-files-and-packages)
2. [Visibility and naming](#2-visibility-and-naming)
3. [Type declarations](#3-type-declarations)
4. [Members](#4-members)
5. [Constructors and object creation](#5-constructors-and-object-creation)
6. [Parameters and arguments](#6-parameters-and-arguments)
7. [Generics](#7-generics)
8. [Interfaces](#8-interfaces)
9. [Inheritance](#9-inheritance)
10. [Lambdas, delegates and events](#10-lambdas-delegates-and-events)
11. [Attributes](#11-attributes)
12. [Preprocessor directives](#12-preprocessor-directives)
13. [Async code and iterators](#13-async-code-and-iterators)
14. [Exceptions](#14-exceptions)
15. [Reflection](#15-reflection)
16. [Unsafe code and native interop](#16-unsafe-code-and-native-interop)
17. [Ownership and memory (NZ only)](#17-ownership-and-memory-nz-only)
18. [Index](#18-index)

---

## 1. Source files and packages

### 1.1 Source file layout

A source file is UTF-8 text with the extension `.nz`. It holds, in this order: one `package` line, the `import` lines, then the declarations.

```nz output="Hello, NZ\n"
package main;

import std.io.Console;

void Main(string[] args) {
    Console.WriteLine("Hello, NZ");
}
```

NZ files start with `package` and `import`.

### 1.2 `package`

`package name;` is the first line of every file of a package; a file without it is a script, run on its own (see [20.1](../20-module-system-and-visibility.md#scripts)). A package is a **folder**: all `.nz` files directly inside one folder belong to one package, and a subfolder is another package. A dotted name such as `app.util` stands for the folder `app/util/`. All files of a package share one set of top-level names.

The folder decides the package, and `namespace` is not accepted (see 1.8).

### 1.3 `import`

An `import` names a package and one or more of its declarations. Four forms exist:

```text
import geo.Point;            // one name
import geo.Point as P;       // one name, under another name
import geo.{Point, Line};    // a group of names
import geo.*;                // every public name of the package
```

```nz output="1 x\n"
package main;

import std.io.Console as Out;
import std.collections.{List, Dictionary};
import std.text.*;

void Main(string[] args) {
    mut var l = new List<int>();
    l.Add(1);
    mut var sb = new StringBuilder();
    sb.Append("x");
    Out.WriteLine($"{l.Count} {sb.ToString()}");
}
```

`import c "sqlite3.h";` imports the declarations of a C header, and `[Link("sqlite3")]` may be written before it; see [23.1](../23-serialization-and-interoperability.md#importing-c-headers-import-c).

An import belongs to one file. A name must be imported before it is used: `geo.Point p;` without an import is an error. Two packages cannot import each other, directly or through others.

NZ imports names, has a group form, and a qualified name without an import is an error.

### 1.4 Folders as packages

`nzc run app` runs the folder `app` as the **entry package**. Its `import geo.Point;` loads the sibling folder `geo`. Only `public` declarations can be imported by another package.

```text
proj/
  app/main.nz     package app;  import geo.Point;  void Main(...) { ... }
  geo/point.nz    package geo;  public class Point { public int X => 7; }
```

A folder with a `Package.nz` is a project (see [20.1](../20-module-system-and-visibility.md#projects-and-packagenz)); without one, the folders decide.

### 1.5 Entry point `Main`

The entry package declares one top-level `Main`. Its result is `void`, `int`, `async Task` or `async Task<int>`, and each takes no parameter or `string[] args`: `void Main()`, `int Main(string[] args)`, `async Task Main()`. An `int` result is the exit status. `args` holds the arguments without the program name.

```nz output="hi\n"
package main;

import std.io.Console;

int Main() {
    Console.WriteLine("hi");
    return 0;
}
```

An `async` `Main` may use `await`. The program runs its task to the end, and the `int` of an `async Task<int> Main` is the exit status ([7.1](../07-concurrency-and-parallel-programming.md#async-and-await)):

```nz output="hi\n"
package main;

import std.async.Task;
import std.io.Console;

async Task<int> Main(string[] args) {
    await Task.Delay(1);
    Console.WriteLine("hi");
    return 0;
}
```

`Main` is a top-level function, not a `static` method of a class.

Instead of a written `Main`, one file of the entry package may begin with statements: they are the body of `Main`, with `args` and `return n;` as above (`int` when a statement returns a value, else `void`). They come before the type declarations of the file, and the functions of the file do not see their locals (see [20.1](../20-module-system-and-visibility.md#top-level-statements)).

```nz output="2\n"
import std.io.Console;

int Add(int a, int b) => a + b;

Console.WriteLine(Add(1, 1));
```

### 1.6 Top-level functions

A function may be declared at the top level of a file, outside any type. It is called by its name from anywhere in the package, and from other packages when it is public and imported.

```nz output="12\n"
package main;

import std.io.Console;

int Square(int x) {
    return x * x;
}

int Twice(int x) => x * 2;

void Main(string[] args) {
    Console.WriteLine($"{Twice(Square(2)) + 4}");
}
```

Top-level functions are the normal case and take no `static`.

### 1.7 Top-level constants and statics

A constant (`const`) and a static variable (`static`, `static readonly`) may also be declared at the top level.

```nz output="23\n"
package main;

import std.io.Console;

const int Max = 10;
static readonly int start = 3;

void Main(string[] args) {
    Console.WriteLine($"{Max * 2 + start}");
}
```

Top-level fields and constants are allowed.

---

## 2. Visibility and naming

Access and casing are two separate rules. Access says which code may use a declaration, and it is written with a keyword. Casing is how a name is spelled, and it follows from the kind of declaration. The first letter of a name never changes who may use it.

### 2.1 `public`, `private` and no keyword

- `public`: any code may name it.
- `private`: only code inside the type it is declared in.
- No keyword: private for a member of a type (fields, methods, properties, constructors and indexers alike), and visible in its own package for a top-level declaration.
- Interface members are public.

```nz error="is local"
package main;

class Counter {
    int count;
}

void Main(string[] args) {
    var c = new Counter();
    int n = c.count;
}
```

A top-level type needs `public` to be used from another package. A declaration that another package can use must not show, in its signature, a type that package cannot name (NZ4950). This check holds in every package, `main` included.

```nz error="NZ4950"
package main;

class Secret { }

public class Shop {
    public Secret Get() => new Secret();
}

void Main(string[] args) { }
```

### 2.2 Casing by kind

| Starts with an uppercase letter (NZ0563) | Starts with a lowercase letter or `_` (NZ0564) |
|---|---|
| types, methods, functions, local functions, properties, events, constants, delegates, type aliases | fields, statics, parameters, locals |

Names are ASCII. Each refusal names the spelling to write. The positional parameters of a record are PascalCase, as they are its properties.

~~~nz error="must start with an uppercase letter"
package main;

class Counter {
    public int next() => 1;
}

void Main(string[] args) { }
~~~

Names that `import c` brings in, and `extern` functions and their parameters, keep their C spelling and are not checked. Every declaration that `import c` brings in is public.

### 2.3 Fields of classes

A class keeps its fields to itself: a public instance field of a class is refused (NZ0565), and a public property shows the value instead. Fields of structs and records may be public. Two fields of the standard library are the exceptions: `Box<T>.value` and the `value` of the lock guards, which are read, written and lent with `in` and `ref`.

~~~nz error="NZ0565"
package main;

class Counter {
    public int count;
}

void Main(string[] args) { }
~~~

```nz output="2\n"
package main;

import std.io.Console;

class Counter {
    int count;

    public int Count => count;

    public mut void Add() {
        count++;
    }
}

void Main(string[] args) {
    mut var c = new Counter();
    c.Add();
    c.Add();
    Console.WriteLine(c.Count);
}
```

---

## 3. Type declarations

### 3.1 `class`

A class is a heap object with **one owner**. Assigning it, or passing it to a parameter without a modifier, **moves** it; it is freed when its owner goes out of scope. See [Ownership](Ownership.md).

```nz output="1\n"
package main;

import std.io.Console;

class Counter {
    int count;

    public mut int Next() {
        count += 1;
        return count;
    }
}

void Main(string[] args) {
    mut var c = new Counter();
    Console.WriteLine($"{c.Next()}");
}
```

An object has one owner and is moved, not shared by reference.

### 3.2 `struct`

A struct is a value type: it is stored where it is declared, without an object on the heap. Assigning it moves it, as with a class. The macro `[#Copy]` above a struct of plain data says that it is copied instead (see [Copying and moving](Ownership.md#copying-and-moving-copy)):

```nz output="5 2\n"
package main;

import std.io.Console;

[#Copy]
public struct V {
    public int x;
    public int y;

    public V(int x, int y) {
        this.x = x;
        this.y = y;
    }

    public int Sum() => x + y;
}

void Main(string[] args) {
    var a = new V(2, 3);
    mut var b = a;
    b.x = 0;
    Console.WriteLine($"{a.Sum()} {a.x}");
}
```

A struct that holds a string, a list or an object cannot be `[#Copy]`: it moves, and `[#Clone]` gives it a `Clone()` for an explicit copy.

### 3.3 Records, `[#Record]`

A record is a type whose identity is its values: two records with equal values are equal, and the type is described fully by the list of those values. NZ has no `record` keyword; a record is a class or a struct written with the macro `[#Record]` and its values as parameters in the header: `[#Record] class Person(string Name, int Age);` (owned, on the heap) or `[#Record] struct Point(int X, int Y);` (stored inline). Modifiers come after the macro: `[#Record] public struct Ok<T>(T Value);`. The parameters are PascalCase; each becomes a public field. A body may follow and add methods.

The macro writes the constructor from the parameters (`new Point(1, 2)`), the operators `==` and `!=` that compare the values (no `[#Equals]` is needed), and `ToString()`, which gives `Point { X = 1, Y = 2 }` (a string unquoted: `Q { Name = a, Age = 3 }`). A `ToString` declared in the body is kept. An `Equals` declared in the body with one parameter of the record's type is kept too, and `a == b` and `a != b` call it. If a field's type has no equality, for example a class without `[#Equals]`, the record has no `==`, a `[#Record] class` as much as a `[#Record] struct`: `==` on it is refused where it is used (NZ1983), and the message names the field and its type; it never falls back to comparing which object it is. In the same way a field without a text form leaves the record without one: the record is refused in an interpolation hole (NZ1982) and as the argument of `Console.WriteLine` (NZ1049). `[#Record] ref struct` is a record that may hold borrows. `[#Hash]` may be added and uses the written `Equals`. A `[#Record] struct` moves as any struct does; `[#Copy]` beside `[#Record]` makes it copy. A `[#Record] struct` is taken apart with `var (a, b) = p;`.

The word `record` before a type is refused (NZ0580: "`record` is not a keyword: write `[#Record] struct P(...)`"), and `[#Record]` before anything other than a class or a struct with a parameter list is refused (NZ0581). A class with a primary constructor and no macro, `class P(int x) { }`, is not a record.

```nz output="Ada Lovelace 1 2\n"
package main;

import std.io.Console;

[#Record]
class Person(string First, string Last) {
    public string Full() => $"{First} {Last}";
}

[#Record]
struct Point(int X, int Y);

void Main(string[] args) {
    var p = new Person("Ada", "Lovelace");
    var (x, y) = new Point(1, 2);
    Console.WriteLine($"{p.Full()} {x} {y}");
}
```

A `[#Record] class` has one owner like any class; a `[#Record] struct` is a value like any struct.

### 3.5 `enum`

An enum is a set of named integer constants, stored as `int` or as the underlying type written after `:`. A member without a value is the previous one plus one. An enum value prints as its member name.

```nz output="High 11\n"
package main;

import std.io.Console;

enum Level : byte { Low = 1, Mid = 10, High }

void Main(string[] args) {
    Level l = Level.High;
    Console.WriteLine($"{l} {(int)l}");
}
```

`[Flags]` and `HasFlag` do not exist yet (see 11.4); `Enum.GetValues` and the other members of `Enum` come with reflection (section 15).

### 3.6 `union`

A union holds exactly one value of one of its case types. The cases are existing types; a value of a case converts to the union, and `switch` or `is` reads it. A union is never `null`; write `Pet?` for "maybe none".

```nz output="cat Tom\ndog of 3\n"
package main;

import std.io.Console;

class Cat { public string Name { get; set; } = "Tom"; }
class Dog { public int Age { get; set; } = 3; }

union Pet(Cat, Dog);

string Describe(in Pet p) {
    return p switch {
        Cat c => $"cat {c.Name}",
        Dog d => $"dog of {d.Age}",
    };
}

void Main(string[] args) {
    mut Pet p = new Cat();
    Console.WriteLine(Describe(in p));
    p = new Dog();
    Console.WriteLine(Describe(in p));
}
```

A union may be generic, and may have methods. `Result<T, E>` is a union of the standard library (see [Error Handling](Error-Handling.md)).

A value that converts to two cases is refused.

### 3.7 `interface`

An interface declares members that a type promises to have; classes and structs implement it (section 8).

```nz
package main;

interface IShape {
    int Area();
    string Name();
}

void Main(string[] args) { }
```

See section 8.

### 3.9 Type aliases: `type`

`type Name = Type;` gives a type another name. An alias is transparent: messages show the type it stands for. An alias may have type parameters.

```nz output="7 3\n"
package main;

import std.io.Console;
import std.collections.List;

type Id = int;
type Ids = List<Id>;
type Pair<T> = (T, T);

void Main(string[] args) {
    mut Ids xs = new List<int>();
    xs.Add(7);
    Pair<int> p = (1, 2);
    Console.WriteLine($"{xs[0]} {p.Item1 + p.Item2}");
}
```

NZ writes `type` for an alias, because `using` is the resource statement. Generic aliases are allowed.

### 3.10 `static class`

A static class holds only static members and constants; it has no instances.

```nz output="True\n8\n"
package main;

import std.io.Console;

static class Chars {
    public const int Base = 4;
    public static bool IsDigit(char c) { return c >= '0' && c <= '9'; }
    public static int Twice(int x) => x * 2;
}

void Main(string[] args) {
    Console.WriteLine(Chars.IsDigit('5'));
    Console.WriteLine(Chars.Twice(Chars.Base));
}
```

Extension methods are declared as top-level functions, not inside a static class (see 6.8).

### 3.11 Nested types

A `class`, `struct`, `enum` or `union` (also a `[#Record]` class or struct) may be declared inside a class, struct or union. From outside it is written `Outer.Inner`. A nested type is private to its enclosing type unless it is `public`. A derived class inherits the nested types of its base that are not private: inside it they have their bare names, and `Derived.Inner` names `Base.Inner`.

```nz output="1 2 Low\n"
package main;

import std.io.Console;

public class Shape {
    public class Point {
        public int X { get; set; } = 1;
        public int Y { get; set; } = 2;
    }

    public enum Kind { Low, High }
}

void Main(string[] args) {
    var p = new Shape.Point();
    Console.WriteLine($"{p.X} {p.Y} {Shape.Kind.Low}");
}
```

An `import` names top-level types only: import `Shape`, then write `Shape.Point`.

### 3.15 Generic types

Classes, structs, records, unions, interfaces and aliases take type parameters: `class Box<T> { ... }`. See section 7.

Generic code is compiled once per type argument.

---

## 4. Members

### 4.1 Fields

A field is a variable of an object. It needs a value: **an initializer, an optional type (`T?`), or an assignment in every constructor**. Numbers, `bool` and `char` default to zero and a `string` to `""`.

```nz output="no name 0 True\n"
package main;

import std.io.Console;

class User {
    public string Name { get; set; } = "no name";
    public int Age { get; set; }
    public string? Note { get; set; }
}

void Main(string[] args) {
    var u = new User();
    Console.WriteLine($"{u.Name} {u.Age} {u.Note == null}");
}
```

```nz error="needs a value"
package main;

class Label { }

class User {
    Label name;
}

void Main(string[] args) { }
```

A `string` field is `""`, and a class field that could be `null` without being optional is refused.

### 4.2 `const`

A constant member is a compile-time value; it is static already (`static const` is an error). A constant holds an integer, `bool` or `string`.

```nz output="10 lim\n"
package main;

import std.io.Console;

class Limits {
    public const int Max = 10;
    public const string Name = "lim";
}

void Main(string[] args) {
    Console.WriteLine($"{Limits.Max} {Limits.Name}");
}
```

~~~nz error="`double` cannot be a constant type"
package main;

const double Pi = 3.14;

void Main(string[] args) { }
~~~

`float`, `double`, `decimal` and `char` are not accepted as constant types.

### 4.3 `readonly` fields

A `readonly` field is assigned only by its initializer and by the constructors of its type.

```nz output="1\n"
package main;

import std.io.Console;

class Order {
    public int Id { get; }

    public Order(int id) {
        this.Id = id;
    }
}

void Main(string[] args) {
    Console.WriteLine($"{new Order(1).Id}");
}
```

`readonly` locals do not exist.

### 4.4 `static` fields and methods

A static member belongs to the type: `Type.Name` from outside, the bare name inside. A **mutable** static field is read and written only inside `unsafe`; `const` and `static readonly` need nothing.

```nz output="4 6\n"
package main;

import std.io.Console;

class Counter {
    static mut int count;
    const int Step = 2;

    public static unsafe void Hit() {
        count += Step;
    }

    public static unsafe int Count() {
        return count;
    }

    public static int Twice(int x) => x * 2;
}

void Main(string[] args) {
    unsafe {
        Counter.Hit();
        Counter.Hit();
        Console.WriteLine($"{Counter.Count()} {Counter.Twice(3)}");
    }
}
```

A mutable static needs `unsafe` (NZ only), and a static is never reached through an object.

### 4.5 Methods

A method is a function declared in a type: `ReturnType Name(Parameters) { body }`. Inside it, `this` is the object, and the fields are reached by their bare names or as `this.Name`.

```nz output="4\n"
package main;

import std.io.Console;

class Cell {
    int n;

    public Cell(int n) {
        this.n = n;
    }

    public int Get() {
        return n;
    }
}

void Main(string[] args) {
    Console.WriteLine($"{new Cell(4).Get()}");
}
```

A method that changes the object needs a changeable receiver (a variable, or a `ref` borrow); through an `in` borrow it is refused.

### 4.7 Expression-bodied members

`=> expr;` replaces a body that only returns `expr`. It works for functions, methods, properties, indexers, operators and accessors (`get => n;`).

```nz output="12 6\n"
package main;

import std.io.Console;

class Rect {
    public int W { get; set; } = 3;
    public int H { get; set; } = 4;
    public int Area => W * H;
    public int Half() => Area / 2;
}

void Main(string[] args) {
    var r = new Rect();
    Console.WriteLine($"{r.Area} {r.Half()}");
}
```


### 4.8 Auto-properties

`T Name { get; set; }` stores its value like a field. The forms are `{ get; set; }`, `{ get; }`, `{ get; init; }`, and one accessor may be `private` (`{ get; private set; }`). An initializer may follow: `{ get; set; } = 2;`.

```nz output="Ann 3 1\n"
package main;

import std.io.Console;

public class Account {
    public string Owner { get; }
    public int Visits { get; private set; } = 2;
    public int Id { get; init; }

    public Account(string owner) {
        Owner = owner;
    }

    public mut void Visit() {
        Visits++;
    }
}

void Main(string[] args) {
    mut var a = new Account("Ann") { Id = 1 };
    a.Visit();
    Console.WriteLine($"{a.Owner} {a.Visits} {a.Id}");
}
```

A struct auto-property is a variable, so `c.P.X = 1` changes it.

A property may have the name of its type, but then the name means the property in the expressions of the type's own constructors, accessors and methods (`static` ones excepted). `Status.Paid` there looks for a member of the property's value, so give the property another name:

~~~nz error="`Status` has no member `Paid`"
package main;

enum Status { New, Paid }

class Order {
    public Status Status { get; set; } = Status.New;

    public mut void Pay() {
        Status = Status.Paid;
    }
}

void Main(string[] args) { }
~~~

With `public Status State { get; set; }` the method writes `State = Status.Paid;`.

### 4.9 Computed properties

A property with accessor bodies has no storage: `get { ... }` returns the value, `set { ... }` (or `init { ... }`) receives `value`.

```nz output="68 21\n"
package main;

import std.io.Console;

class Thermometer {
    double celsius = 20;

    public double Celsius {
        get { return celsius; }
        set { celsius = value; }
    }

    public double Fahrenheit => celsius * 9 / 5 + 32;
}

void Main(string[] args) {
    mut var t = new Thermometer();
    double f = t.Fahrenheit;
    t.Celsius += 1;
    Console.WriteLine($"{f} {t.Celsius}");
}
```

### 4.11 `required` and `init`

A `required` field or property must be set by the object initializer of every `new`. An `init` accessor is set only by an object initializer or a constructor.

```nz output="ada 3\n"
package main;

import std.io.Console;

class User {
    public required string Name { get; set; }
    public int Age { get; init; }
}

void Main(string[] args) {
    var u = new User { Name = "ada", Age = 3 };
    Console.WriteLine($"{u.Name} {u.Age}");
}
```

```nz error="must set the required member"
package main;

class User {
    public required string Name { get; set; }
}

void Main(string[] args) {
    var u = new User();
}
```

### 4.12 Indexers

`T this[P p] { get { ... } set { ... } }` lets a type be indexed like an array. The accessors need bodies, and the indexer is private when no access keyword is written, as every member of a type.

```nz output="16 0\n"
package main;

import std.io.Console;

class Grid {
    int[] cells = new int[4];

    public int this[int i] {
        get { return cells[i]; }
        set { cells[i] = value; }
    }
}

void Main(string[] args) {
    mut var g = new Grid();
    g[1] = 5;
    g[1] += 3;
    g[1] *= 2;
    Console.WriteLine($"{g[1]} {g[0]}");
}
```

### 4.13 Operator overloading

`public static T operator +(A a, B b)` declares an operator. The operators that can be declared are `+ - ! ~ ++ --` (unary) and `+ - * / % == != < > <= >= & | ^ << >>` (binary); `==` and `!=`, `<` and `>`, `<=` and `>=` come in pairs.

```nz output="8 False\n"
package main;

import std.io.Console;

struct Vec {
    public int x;

    public static Vec operator +(Vec a, Vec b) => Make(a.x + b.x);
    public static Vec operator *(Vec a, int k) => Make(a.x * k);
    public static bool operator ==(Vec a, Vec b) => a.x == b.x;
    public static bool operator !=(Vec a, Vec b) => a.x != b.x;

    public static Vec Make(int x) {
        mut var v = new Vec();
        v.x = x;
        return v;
    }
}

void Main(string[] args) {
    var a = Vec.Make(2);
    var b = Vec.Make(3);
    var c = a + b * 2;
    Console.WriteLine($"{c.x} {a == b}");
}
```

The operands are lent with `in` and never moved; the result is a new value.

---

## 5. Constructors and object creation

### 5.1 Constructors

A constructor is a member named after its type, with no return type. A type may declare several, and `new` picks the one whose parameters take the arguments. A type that declares no constructor has the implicit `new T()`.

```nz output="Ada 36\nnobody 0\n"
package main;

import std.io.Console;

class Person {
    public string Name { get; set; }
    public int Age { get; set; }

    public Person(string name, int age) {
        this.Name = name;
        this.Age = age;
    }

    public Person() : this("nobody", 0) { }
}

void Main(string[] args) {
    var a = new Person("Ada", 36);
    var b = new Person();
    Console.WriteLine($"{a.Name} {a.Age}");
    Console.WriteLine($"{b.Name} {b.Age}");
}
```

A field without a default must be assigned on every path of every constructor that does not chain.

### 5.2 Chaining with `: this(...)`

`: this(...)` runs another constructor of the same type first (see the example in 5.1). Its arguments may use the parameters and constants, but no member of the object.


### 5.4 Primary constructors

The parameters follow the type's name, and the field initializers read them. Every other constructor of the type chains to it with `: this(...)`.

```nz output="sum 3\n"
package main;

import std.io.Console;

class Labelled(string label, int a, int b) {
    public string Label { get; set; } = label;
    public int Total { get; set; } = a + b;
}

void Main(string[] args) {
    var l = new Labelled("sum", 1, 2);
    Console.WriteLine($"{l.Label} {l.Total}");
}
```

### 5.5 Object initializers

`new T(args) { A = a, B = b }` sets fields and settable properties after the constructor ran, in the order written.

```nz output="3 4\n"
package main;

import std.io.Console;

class Point {
    public int X { get; set; }
    public int Y { get; set; }
}

void Main(string[] args) {
    var p = new Point { X = 3, Y = 4 };
    Console.WriteLine($"{p.X} {p.Y}");
}
```

The order at creation is: arguments, field initializers, constructor bodies, object initializer.

---

## 6. Parameters and arguments

### 6.1 Value parameters

A parameter without a modifier receives a copy of a value that copies (a number, a string, a `[#Copy]` struct), and **takes ownership** of any other value (the caller's variable is moved and cannot be used afterwards).

~~~nz error="use of moved value `b`"
package main;

class Box {
    public int V { get; set; }
}

void Take(Box b) { }

void Main(string[] args) {
    var b = new Box();
    Take(b);
    int v = b.V;
}
~~~

Passing an object moves it; the caller no longer holds it.

### 6.2 `in`, `ref` and `out` parameters

`in` lends a value for reading during the call; `ref` lends it to be changed; `out` returns a value through the argument. The caller keeps ownership. **The same word is written at the call**: `Bump(ref c)`, `Show(in c)`, `TryParse(s, out n)`. A call without it is an error that names the fix (`Bump(ref c)`). An array handed to a `Span<T>` parameter takes `ref` as well, `Fill(ref a)`, since the function can write its elements; for a `ReadOnlySpan<T>` parameter it takes `in`, `Sum(in a)`. See [Syntax Reference](Syntax-Reference.md) 4.4 for `out` declarations at the call (`out int n`, `out var n`, `out _`) and the rules for the callee.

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

`in` is NZ's borrow of an owned value (see [Ownership](Ownership.md)).

### 6.4 `params`

`params T[] xs` or `params Span<T> xs` as the last parameter takes any number of arguments.

```nz output="6 9\n"
package main;

import std.io.Console;

int Sum(params int[] xs) {
    mut int s = 0;
    foreach (var x in xs) { s += x; }
    return s;
}

int SumSpan(params Span<int> xs) {
    mut int s = 0;
    foreach (var x in xs) { s += x; }
    return s;
}

void Main(string[] args) {
    Console.WriteLine($"{Sum(1, 2, 3)} {SumSpan(4, 5)}");
}
```

`params Span<T>` uses a temporary array freed at the end of the statement. One array given in its place is lent for writing: `SumSpan(ref a)`.

### 6.5 Default values and named arguments

A parameter may have a default value; an argument may name its parameter. Arguments are evaluated in the order written.

```nz output="Hello Ada x1\nHello Bob x2\n"
package main;

import std.io.Console;

string Greet(string name, string greeting = "Hello", int times = 1) => $"{greeting} {name} x{times}";

void Main(string[] args) {
    Console.WriteLine(Greet("Ada"));
    Console.WriteLine(Greet(times: 2, name: "Bob"));
}
```

### 6.8 Extension methods

A top-level function whose first parameter is marked `this` can be called as a method of that type. On an owned type the receiver is `this in T` (read) or `this ref T` (change).

```nz output="10 7 2\n"
package main;

import std.io.Console;
import std.collections.List;

class Counter {
    public int N { get; set; }
}

int Double(this int x) => x * 2;

int Total(this in List<int> xs) {
    mut int s = 0;
    foreach (var x in xs) { s += x; }
    return s;
}

void Bump(this ref Counter c) {
    c.N++;
}

void Main(string[] args) {
    mut var l = new List<int>();
    l.Add(3);
    l.Add(4);
    mut var c = new Counter();
    c.Bump();
    c.Bump();
    Console.WriteLine($"{5.Double()} {l.Total()} {c.N}");
}
```

NZ declares extension methods at the top level.

---

## 7. Generics

### 7.1 Type parameters, generic methods and inference

A type or a function takes type parameters in `<...>`. A generic call infers the type arguments from its arguments; when nothing can be inferred, write them.

```nz output="1.5 5 z y\n"
package main;

import std.io.Console;

struct Box<T> {
    public T v;

    public Box(T v) {
        this.v = v;
    }
}

T Id<T>(T x) => x;

(B, A) Swap<A, B>(A a, B b) => (b, a);

void Main(string[] args) {
    var b = new Box<double>(1.5);
    var s = Swap(1, "y");
    Console.WriteLine($"{b.v} {Id(5)} {Id<string>("z")} {s.Item1}");
}
```

Generic code is compiled once per type argument. `F<int>` without a call is a function value, as in `Func<int, int> g = F<int>;`.

### 7.2 Constraints: `where`

`where T : IComparable<T>`, `where T : class`, `where T : struct`, `where T : new()` limit what a type argument can be, and let generic code call the members the constraint promises.

A type argument is checked against the constraints at every call, `new` and written type, also when it is itself a type parameter (its own constraints must imply them). The library interface `IComparable<T>` is implemented by the integer types, `char`, `string`, and `TimeSpan` and `DateTime` of `std.time`.

```nz output="7 pear\n"
package main;

import std.io.Console;

T Max<T>(T a, T b) where T : IComparable<T> {
    return a.CompareTo(b) >= 0 ? a : b;
}

void Main(string[] args) {
    Console.WriteLine($"{Max(3, 7)} {Max("pear", "apple")}");
}
```

Generic code is compiled once per type argument, so a call through a constraint on a class or struct is direct. `default(T)` is an error, since `T` may be a class, which has no default value. A struct given for a constraint must declare every interface member the generic code reaches; it does not take a default member of the interface. For a generic type, every method of the type counts, whether the program calls it or not.

---

## 8. Interfaces

### 8.1 Declaring an interface

Members of an interface are public instance methods, with or without a body (a default member). An interface may be generic. See the example in 3.7.

### 8.2 Implementing an interface

```nz output="9\n"
package main;

import std.io.Console;

interface IShape {
    int Area();
}

class Square : IShape {
    public int Side { get; set; } = 3;
    public int Area() => Side * Side;
}

void Main(string[] args) {
    IShape s = new Square();
    Console.WriteLine(s.Area());
}
```

An interface value owns its object (converting a class moves it in), and a borrowed interface value (`in IShape`) lends it. A struct reaches interface members through generic constraints only, never in an interface value. `==` on interface values is refused.

### 8.3 Default interface members

`string Describe() => Speak();` inside an interface gives a body that implementing types inherit.

```nz output="shape\n"
package main;

import std.io.Console;

interface IShape {
    string Name() => "shape";
}

class Dot : IShape { }

void Main(string[] args) {
    IShape d = new Dot();
    Console.WriteLine(d.Name());
}
```

Two different defaults inherited for one member must be resolved by declaring the member in the type.

### 8.4 Interface inheritance

`interface IB : IA { ... }`. A type that implements `IB` also implements `IA`. Redeclaring an inherited member in the derived interface is refused.

### 8.5 `mut` interface members (NZ only)

`mut void Grow();` in an interface borrows the object for writing at each call; a member without `mut` (`int Size();`) borrows it only for reading, and only such members can be called through an `in` interface value. A method that implements a member without `mut` cannot be `mut` and must not change the object; one without `mut` may implement a `mut` member. `readonly` is not written on a method: a method without `mut` already only reads its object, and `readonly` there is an error. The signature is what lets the compiler check borrows through an interface without knowing which method runs.

---

## 9. Inheritance

A class derives from one base class, written first in the base list, before any interfaces. `virtual`, `abstract`, `override`, `sealed`, `new` (as a modifier), `protected` and `base.Member` are described in chapter 5; `: base(...)` calls the base constructor.

```nz output="woof\nsmall woof\n"
package main;

import std.io.Console;

abstract class Animal {
    protected string name;
    public Animal(string name) { this.name = name; }
    public abstract string Speak();
    public virtual string Describe() => Speak();
}

class Dog(string name) : Animal(name) {
    public override string Speak() => "woof";
}

class Puppy : Dog {
    public Puppy() : base("pup") { }
    public override string Describe() => "small " + base.Describe();
}

void Main(string[] args) {
    Animal a = new Dog("rex");
    Console.WriteLine(a.Describe());
    Animal b = new Puppy();
    Console.WriteLine(b.Describe());
}
```

Not available yet: casts between classes, `as` on a value that is not an `object` (`as` takes a class out of an `object`, [24.2](../24-reflection-and-meta-programming.md#242-reflection)), `is` with an interface as the target, virtual indexers, generic virtual methods and `private protected`. See [Ownership](Ownership.md) for how class hierarchies are dropped.

---

## 10. Lambdas, delegates and events

### 10.1 Local functions

A function declared inside a block. It is visible only in that block and may be called before or after its declaration. It reads the variables around it.

```nz output="15\n"
package main;

import std.io.Console;

void Main(string[] args) {
    int k = 3;
    int Times(int x) {
        return x * k;
    }
    Console.WriteLine($"{Times(5)}");
}
```

A local function is named in PascalCase, as every function is.

### 10.2 `delegate`

`delegate R Name(T1 a, T2 b);` at the top level of a file declares a function type. A lambda, a function or static method named as a value, or `null` for `Name?`, converts to it; a value of another function type does not, even with the same parameters. A value is called as `op(a, b)` or `op.Invoke(a, b)`. See [3.1 Delegates](../03-functional-programming.md#delegates).

```nz output="7\n"
package main;

import std.io.Console;

delegate int Op(int a, int b);

void Main(string[] args) {
    Op add = (a, b) => a + b;
    Console.WriteLine(add(3, 4));
}
```

`delegate T Map<T>(T x);` declares a generic delegate; each instance (`Map<int>`) is a function type of its own.

A `delegate` is called through a shared borrow, so a lambda given to it only reads what it captures. `mut delegate R Name(...);` is called through a mutable borrow: a lambda given to it may change what it captures, and the variable or parameter that holds it is `mut`. See [Closures borrow or own what they capture](Ownership.md#closures-borrow-or-own-what-they-capture).

Not supported yet: a parameter with `in`, `ref`, `out` (a function value has no parameter modes), a default value or `params`, a constraint on a type parameter of a delegate, and a delegate declared inside a type.

### 10.3 `event`

`event D Name;` is a member of a class whose type `D` is a delegate or a function type that returns `void`. It starts empty. `x.Name += h` adds a handler, `x.Name -= h` removes the last added handler that is the same function value, and inside the class `Name(a, b);` calls every handler in order; so does the whole body of a method or lambda that returns nothing, `() => Name(a, b)`. Any other use of an event is an error. `static event D Name;` is one list for the program, a mutable static used inside `unsafe` (`T.Name += h`). A handler is kept: a handler that captures something is a `move` lambda, which holds copies of what it captures and owns the objects it captures. `D` is not a `mut delegate`: a raise calls each handler through a shared borrow. See [3.1 Events](../03-functional-programming.md#events).

Not supported yet: `add` and `remove` accessors, an event in an interface, a static event of a generic class, and a virtual or abstract event.

---

## 11. Attributes

### 11.1 Attribute syntax

Attributes are written in square brackets in front of a declaration: a top-level function, a type, a field, a property, a method or an interface member. Arguments are positional or named (`name: value` for a constructor parameter, `Name = value` for a field or property), and each argument is a literal or a constant expression.

```nz warning="unknown attribute"
package main;

[Route("/users", method: "GET")]
[Owner("web")]
[Cache(60 * 60)]
class UsersController {
    [Column("id")]
    int id;
}

void Main(string[] args) { }
```

Each attribute stands on a line of its own, one name per `[...]`. The parser also reads `[A, B]` and `[A] void F()`; `nzc fmt` writes them as `[A]` and `[B]` on lines of their own before the declaration.

An attribute is a marker for the compiler or the linker: it adds no members. Attributes on parameters, local functions and enum members are not accepted yet.

### 11.2 `[Test]`

`[Test]` marks a top-level `void name()` function as a test; `nzc test` runs each test in its own process.

```nz
package main;

int Add(int a, int b) => a + b;

[Test]
void AddsNumbers() {
    Assert(Add(2, 3) == 5, "2 + 3");
}

void Main(string[] args) { }
```

`[Test]` is built in; no test framework is needed.

### 11.3 Interop attributes

`[Link]`, `[Export]` and `[StructLayout]` from `std.interop`. `[FieldOffset]` is not supported yet. See section 16.

See section 16.

### 11.4 Macros

A macro tells the compiler to write code for a type, or how the type behaves. It is written `[#Name]` on a line of its own before a class, struct, union or record, one macro per line; `[#...]` is only for macros. The macros are `[#Copy]` ([Copying and moving](Ownership.md#copying-and-moving-copy)), `[#Clone]` ([Copies and `Clone()`](Ownership.md#copies-and-clone)), `[#Equals]`, `[#Hash]`, `[#Format]` ([Equality, hashes and text](Ownership.md#equality-hashes-and-text-equals-hash-format)), `[#Record]` ([3.3](#33-records-record)) and `[#Json]` ([JSON](Ownership.md#json-json)).

```nz output="Point { x = 1, y = 2 } True\n"
package main;

import std.io.Console;

[#Equals]
[#Format]
struct Point {
    public int x;
    public int y;
}

void Main(string[] args) {
    Point p = new Point { x = 1, y = 2 };
    Console.WriteLine($"{p} {p == new Point { x = 1, y = 2 }}");
}
```

Any other name after `#` is an error that lists the macros, and so is a macro before a function, an interface, an enum or a member. `[#Hash]` needs `[#Equals]` on the same type. `derive(...)` is not NZ syntax: it is refused with a message that names the macros to write.

~~~nz error="`derive(...)` is not NZ syntax"
package main;

derive(Equals, Hash) struct Point {
    public int X;
}

void Main(string[] args) { }
~~~

### 11.6 User-defined attributes

```text
[AttributeUsage(AttributeTargets.Class)]
class TagAttribute : Attribute {
    public TagAttribute(string name) { ... }
}

[Tag("model")]
class User { }
```

---

## 12. Preprocessor directives

---

## 13. Async code and iterators

---

## 14. Exceptions

### 14.2 `throw`, `try`, `catch`, `finally`

```text
try {
    string text = File.ReadAllText(path);
} catch (FileNotFoundException e) when (e.Message.Length > 0) {
    Console.WriteLine(e.Message);
} finally {
    Console.WriteLine("done");
}
```

The statements are described in [Part 1](Syntax-Reference.md). An exception that nothing catches stops the program with `nz: <Type>: <message>` and exit status 1, without running `finally`.

```nz output="done\n"
package main;
import std.io.Console;

void Main(string[] args) {
    try { } finally { Console.WriteLine("done"); }
}
```

Some failures stop the program and cannot be caught: `Abort`, a failed `Assert`, `Environment.Exit`, a borrow conflict of a `RefCell<T>`, stack overflow, out of memory.

### 14.3 Failures today

Exceptions are the main way to report a failure: `throw`, and `try` with `catch` and `finally`. A failure the caller expects has a second form, `bool TryX(..., out T)`, which returns `false` instead of throwing; the standard library offers these two forms only. `Abort`, a failed `Assert` and a few other failures (section 14.2) stop the program, and no `catch` takes them. `Result<T, E>` with the `?` operator is an optional library type a file imports from `std.result`. See [Error Handling](Error-Handling.md).

`Result<T, E>` and `?` are NZ only.

---

## 15. Reflection

### 15.1 `nameof`

`nameof(x)` is the last name of `x` as a `string` constant. See Part 1.

```nz output="Dog\n"
package main;

import std.io.Console;

class Dog { }

void Main(string[] args) {
    Console.WriteLine(nameof(Dog));
}
```


---

## 16. Unsafe code and native interop

### 16.1 `unsafe`

`unsafe { ... }`, or `unsafe` on a function, method, class or struct, turns on pointers, `stackalloc`, `fixed`, `NativeMemory`, calls to C functions and mutable statics. Types, null safety, overflow checks, bounds checks on arrays and lists, and ownership stay checked inside.

A call to an `extern` function always needs `unsafe`, and so does a mutable static.

### 16.2 Pointers, `&` and `stackalloc`

`T*`, `void*`, `&x`, `*p`, `p->F`, `p[i]` and pointer arithmetic. `stackalloc T[n]` with a constant length initializes a pointer local; the buffer lives until the function returns.

```nz output="7 9\n"
package main;

import std.io.Console;

void Main(string[] args) {
    unsafe {
        int x = 5;
        int* p = &x;
        *p = 7;
        int* buf = stackalloc int[4];
        buf[2] = 9;
        Console.WriteLine($"{x} {buf[2]}");
    }
}
```

A pointer cannot point to an optional or a tuple; `char` is 4 bytes.

### 16.3 `fixed`

`fixed (int* p = arr) { ... }` holds an array or a field in place for the block.

```nz output="4\n"
package main;

import std.io.Console;

void Main(string[] args) {
    int[] arr = new int[3];
    unsafe {
        fixed (int* p = arr) {
            p[1] = 4;
        }
    }
    Console.WriteLine($"{arr[1]}");
}
```

NZ strings are UTF-8.

### 16.4 `NativeMemory`

`NativeMemory.Alloc`, `AllocZeroed`, `Realloc`, `Free`, `Copy` and `Clear` from `std.interop`. The runtime counts the blocks, and `nzc test` fails a test that leaks one.

```nz output="42\n"
package main;

import std.io.Console;
import std.interop.NativeMemory;

void Main(string[] args) {
    unsafe {
        int* p = (int*)NativeMemory.Alloc(16);
        p[0] = 42;
        Console.WriteLine($"{p[0]}");
        NativeMemory.Free(p);
    }
}
```

### 16.5 `[StructLayout]`

`[StructLayout(LayoutKind.Sequential, Pack = n)]` on a struct of unmanaged fields gives C's layout.

```nz output="5\n"
package main;

import std.io.Console;
import std.interop.*;

[StructLayout(LayoutKind.Sequential, Pack = 1)]
struct Header {
    public byte tag;
    public int size;
}

void Main(string[] args) {
    unsafe {
        Console.WriteLine($"{sizeof(Header)}");
    }
}
```

`char` cannot be a field of a laid-out struct.

### 16.6 `extern` and `[Link]`

`[Link("lib")] extern int name(...);` at the top level declares a C function.

```nz output="3\n"
package main;

import std.io.Console;
import std.interop.*;

[Link("c")]
extern int abs(int x);

void Main(string[] args) {
    unsafe {
        Console.WriteLine($"{abs(-3)}");
    }
}
```

The function is top-level (no `static`), the library is a plain name, and every call needs `unsafe`.

### 16.7 `[Export]`

`[Export("name")]` on a top-level function exports it to C under that name. NZ code cannot call it.

```nz
package main;

import std.interop.*;

[Export("add_i32")]
int AddI32(int a, int b) {
    return a + b;
}

void Main(string[] args) { }
```

`EntryPoint` is required; no `ref` or `in` parameters.

### 16.8 `--no-runtime`

`nzc build --no-runtime` builds without NZ's runtime: numbers, `bool`, `char`, enums, structs, unions, the interfaces of `std.core`, pointers, statics, `extern`, `NativeMemory`, `Volatile` and `stackalloc` remain, and an exception is a struct of plain data; strings, classes, arrays and lists are refused. Such a program also has the core library of `std.core`: bytes through pointers and numbers written into a buffer, with no allocation. `--target linux-bare` builds such a program with no C library at all (NZ Bare, guide section [23.1](../23-serialization-and-interoperability.md#programs-without-the-runtime-nz-bare)).

### 16.9 `Volatile`

`Volatile.Read(p)` loads the value `p` points at, and `Volatile.Write(p, value)` stores one there, each exactly once and where it is written: the compiler neither merges it with another access nor leaves it out, even when the value looks unused or unchanged. They are for memory that something outside the program's code reads or changes, such as a device register mapped into memory. Both are in `std.interop` and need `unsafe`. The pointer points at an integer type, `float`, `double`, `bool`, `char`, an enum or a pointer; a field of a struct is reached through a pointer to the field. A null pointer is written with its type, `(int*)null`: a bare `null` says nothing of the value. They order nothing between threads.

```nz output="3 7\n"
package main;

import std.io.Console;
import std.interop.Volatile;

struct Device {
    public int status;
    public int count;
}

void Main(string[] args) {
    unsafe {
        Device d = new Device();
        Device* p = &d;
        Volatile.Write(&p->status, 3);
        for (int i = 0; i < 7; i++) {
            Volatile.Write(&p->count, Volatile.Read(&p->count) + 1);
        }
        Console.WriteLine($"{Volatile.Read(&p->status)} {Volatile.Read(&p->count)}");
    }
}
```

NZ has no `volatile` modifier: `volatile int Status;` is refused with a message that names `Volatile.Read` and `Volatile.Write`.

---

## 17. Ownership and memory (NZ only)

Memory follows ownership. [Ownership](Ownership.md) and [Memory Model](Memory-Model.md) describe it in full.

### 17.1 One owner, moves

A class object, a list and an array have exactly one owner. Assigning or passing one without a modifier moves it (see 6.1); the old variable cannot be used until it gets a new value.

### 17.2 Borrowing: `in` and `ref`

`in` lends an owned value for reading and `ref` lends it to be changed, for the length of the call (see 6.2). A borrow can also be held in a local variable, `ref var x = ref a[0];` or `in var x = in a[0];`, or in a field of a `ref struct`; it never outlives what it borrows.

See 6.2.

### 17.3 `Shared<T>` and `WeakReference<T>`

`new Shared<T>(v)` moves `v` into a reference-counted block; copying the handle shares the object, and the last handle frees it. A handle reaches its object for reading only; a part that changes is a `Cell<T>` or a `RefCell<T>` (see [Ownership](Ownership.md#changing-a-value-through-a-read-only-path-cellt-and-refcellt)). A `WeakReference<T>` does not keep the object alive and breaks cycles.

```nz output="5 2\n5\n"
package main;

import std.io.Console;
import std.memory.Cell;
import std.memory.Shared;
import std.memory.WeakReference;

class Node {
    public Cell<int> V { get; set; } = new Cell<int>(1);
}

void Main(string[] args) {
    var a = new Shared<Node>(new Node());
    var b = a;
    b.V.Set(5);
    var w = new WeakReference<Node>(a);
    Console.WriteLine($"{a.V.Get()} {Shared.StrongCount(a)}");
    if (w.TryGetTarget(out Shared<Node>? s) && s is Shared<Node> live) {
        Console.WriteLine($"{live.V.Get()}");
    }
}
```

`WeakReference<T>` points to a `Shared<T>` object.

### 17.4 `Arc<T>`

`new Arc<T>(v)` is a reference-counted, read-only object that can be shared between threads.

```nz output="80 2\n"
package main;

import std.io.Console;
import std.memory.Arc;

class Config {
    public int Port { get; set; } = 80;
}

void Main(string[] args) {
    var a = new Arc<Config>(new Config());
    var b = a;
    Console.WriteLine($"{b.Port} {Arc.StrongCount(a)}");
}
```

### 17.5 Drop order

An owned value is dropped when its owner goes out of scope: locals in reverse order of declaration. When an object is dropped, the object is freed first, then its fields in declaration order. A program never sees a dropped value.

Objects are freed when their owner is dropped, in the order above.

### 17.6 `defer` and `using`

`defer statement;` runs the statement when the enclosing block ends. `using (var x = e) { ... }` and `using var x = e;` (see Part 1) call `x.Dispose()` and end the life of `x` at the end of the block.

```nz output="1\nclosed\nfirst\nsecond\n"
package main;

import std.io.Console;

class Res : IDisposable {
    public int V { get; set; } = 1;
    public void Dispose() { Console.WriteLine("closed"); }
}

void Main(string[] args) {
    using (var r = new Res()) {
        Console.WriteLine($"{r.V}");
    }
    {
        defer Console.WriteLine("second");
        Console.WriteLine("first");
    }
}
```

`defer` is NZ only. `using` has all its forms: `using (var x = e)`, `using (T x = e)`, `using (e)`, several declarators, and the `using var x = e;` declaration. The value's type must implement `IDisposable` (an optional of one and a type parameter bounded by it count too); any other type is an error (NZ4549), since its `using` would only drop it. An `Arena` is the one library type taken without `IDisposable`: the end of its `using` frees what was allocated in it. The block owns its value, so `using (x) { }` with an existing local moves `x` into the block, and `x` cannot be used after it.

### 17.7 `IDisposable` and `Dispose`

A class or struct that implements `IDisposable` has its `Dispose()` called **every time a value of it is dropped**, before its fields are dropped, so cleanup runs at a known point without a `using`.

```nz output="use\nclose\nafter\n"
package main;

import std.io.Console;

class File : IDisposable {
    public void Dispose() { Console.WriteLine("close"); }
}

void Main(string[] args) {
    {
        var f = new File();
        Console.WriteLine("use");
    }
    Console.WriteLine("after");
}
```

Calling `x.Dispose()` ends `x` early, as a move does: `x` is dropped there, with its `Dispose`, and the end of the scope drops nothing more. It is allowed on a local or a parameter passed by value; `x?.Dispose()` ends an optional `x`, null or not. It is an ordinary call for exceptions: a `catch` around it takes what the `Dispose` throws, and `x` is dropped all the same. On an `in` or `ref` parameter, a field, an element, `this` or the object of a `Shared<T>` or `Arc<T>` it is an error (see [Ownership](Ownership.md#idisposable-cleanup-follows-ownership)).

```nz output="close\nafter\n"
package main;

import std.io.Console;

class File : IDisposable {
    public void Dispose() { Console.WriteLine("close"); }
}

void Main(string[] args) {
    var f = new File();
    f.Dispose();
    Console.WriteLine("after");
}
```

What a `Dispose` releases is never dropped inside it: a value with a `Dispose` of its own is dropped after that `Dispose` returns and its object has been dropped, in the order released (see [Ownership](Ownership.md#idisposable-cleanup-follows-ownership)). This holds for a struct with a `Dispose` as for a class object; dropped anywhere else, a value runs its `Dispose` where it is dropped.

---

## 18. Index

| Construct | Section |
|---|---|
| Source file layout | [1.1](#11-source-file-layout) |
| `package` | [1.2](#12-package) |
| `import` (four forms) | [1.3](#13-import) |
| Folders as packages | [1.4](#14-folders-as-packages) |
| Entry point `Main` | [1.5](#15-entry-point-main) |
| Top-level functions | [1.6](#16-top-level-functions) |
| Top-level constants and statics | [1.7](#17-top-level-constants-and-statics) |
| `public`, `private` | [2.1](#21-public-private-and-no-keyword) |
| Visibility of types | [2.1](#21-public-private-and-no-keyword) |
| Casing of names | [2.2](#22-casing-by-kind) |
| Fields of classes | [2.3](#23-fields-of-classes) |
| `class` | [3.1](#31-class) |
| `struct` | [3.2](#32-struct) |
| `[#Record] class`, `[#Record] struct` | [3.3](#33-records-record) |
| `enum` | [3.5](#35-enum) |
| `union` | [3.6](#36-union) |
| `interface` (declaration) | [3.7](#37-interface) |
| Type aliases `type` | [3.9](#39-type-aliases-type) |
| `static class` | [3.10](#310-static-class) |
| Nested types | [3.11](#311-nested-types) |
| Generic types | [3.15](#315-generic-types) |
| Fields | [4.1](#41-fields) |
| `const` | [4.2](#42-const) |
| `readonly` fields | [4.3](#43-readonly-fields) |
| `static` fields and methods | [4.4](#44-static-fields-and-methods) |
| Methods | [4.5](#45-methods) |
| Expression-bodied members | [4.7](#47-expression-bodied-members) |
| Auto-properties | [4.8](#48-auto-properties) |
| Computed properties | [4.9](#49-computed-properties) |
| `required`, `init` | [4.11](#411-required-and-init) |
| Indexers | [4.12](#412-indexers) |
| Operator overloading | [4.13](#413-operator-overloading) |
| Constructors | [5.1](#51-constructors) |
| `: this(...)` | [5.2](#52-chaining-with--this) |
| Primary constructors | [5.4](#54-primary-constructors) |
| Object initializers | [5.5](#55-object-initializers) |
| Value parameters (moves) | [6.1](#61-value-parameters) |
| `in`, `ref`, `out` parameters | [6.2](#62-in-ref-and-out-parameters) |
| `params` | [6.4](#64-params) |
| Default values, named arguments | [6.5](#65-default-values-and-named-arguments) |
| Extension methods | [6.8](#68-extension-methods) |
| Type parameters, generic methods, inference | [7.1](#71-type-parameters-generic-methods-and-inference) |
| Constraints `where` | [7.2](#72-constraints-where) |
| Interface declaration | [8.1](#81-declaring-an-interface) |
| Implementing an interface | [8.2](#82-implementing-an-interface) |
| Default interface members | [8.3](#83-default-interface-members) |
| Interface inheritance | [8.4](#84-interface-inheritance) |
| Class inheritance, `virtual`, `override`, `abstract`, `sealed`, `base` | [9](#9-inheritance) |
| `mut` interface members | [8.5](#85-mut-interface-members-nz-only) |
| Local functions | [10.1](#101-local-functions) |
| Attribute syntax | [11.1](#111-attribute-syntax) |
| `[Test]` | [11.2](#112-test) |
| Interop attributes | [11.3](#113-interop-attributes) |
| Macros `[#Name]` | [11.4](#114-macros) |
| User-defined attributes | [11.6](#116-user-defined-attributes) |
| `Abort`, `Assert`, `Result` | [14.3](#143-failures-today) |
| `nameof` | [15.1](#151-nameof) |
| `unsafe` | [16.1](#161-unsafe) |
| Pointers, `&`, `stackalloc` | [16.2](#162-pointers--and-stackalloc) |
| `fixed` | [16.3](#163-fixed) |
| `NativeMemory` | [16.4](#164-nativememory) |
| `[StructLayout]` | [16.5](#165-structlayout) |
| `extern`, `[Link]` | [16.6](#166-extern-and-link) |
| `[Export]` | [16.7](#167-export) |
| `--no-runtime` | [16.8](#168---no-runtime) |
| `Volatile` | [16.9](#169-volatile) |
| One owner, moves | [17.1](#171-one-owner-moves) |
| Borrowing `in`, `ref` | [17.2](#172-borrowing-in-and-ref) |
| `Shared<T>`, `WeakReference<T>` | [17.3](#173-sharedt-and-weakreferencet) |
| `Arc<T>` | [17.4](#174-arct) |
| Drop order | [17.5](#175-drop-order) |
| `defer` | [17.6](#176-defer-and-using) |
| `using` | [17.6](#176-defer-and-using) |
| `IDisposable`, `Dispose` | [17.7](#177-idisposable-and-dispose) |

## Not available yet

These constructs are not available in NZ:

- `internal`
- `file`, `protected internal`, `private protected`
- Equality and `ToString` of a class or struct without a macro: `[#Record]`, `[#Equals]` or `[#Format]` ([Ownership](Ownership.md#equality-hashes-and-text-equals-hash-format)), and `with`
- `partial`
- `readonly struct`
- Method overloading
- The `field` keyword
- Conversion operators
- Target-typed `new()`
- Static constructors
- `ref readonly` and `scoped` parameters
- Extension blocks
- Variance: `in` and `out` on type parameters
- Static members of generic types
- Generic local functions
- Explicit interface implementation
- Indexers, operators and generic methods in an interface
- A default interface member taken by a struct
- `Shared<I>` and `Arc<I>` of an interface `I`
- Static and static abstract interface members
- Casts between classes, and `as` on a value that is not an `object`
- Boxing a value into `object`
- Function pointers: `delegate*`
- `[Flags]`
- `[Obsolete]` and other predefined attributes
- Attribute targets: `[return: ...]`, `[assembly: ...]`, `[module: ...]`
- `#if`, `#elif`, `#else`, `#endif`, `#define`, `#undef`
- `#region` and `#endregion`
- `#pragma warning`
- `#nullable`
- `#error`, `#warning`, `#line`
- `async void`, `ValueTask`, `await using`
- Iterators: `yield return` (`yield` is reserved and refused; an iterator is a class with a `MoveNext()` member)
- Async iterators: `IAsyncEnumerable<T>`, `await foreach`
- The `lock` statement (a `Mutex<T>` owns its value and locks it, [7.3](../07-concurrency-and-parallel-programming.md#mutext))
- Reflection beyond names: the members of a `Type`
- Reading attributes
- `dynamic`
- `volatile` as a modifier (use `Volatile.Read` and `Volatile.Write`, [16.9](#169-volatile))

The compiler refuses them:

**Method overloading**

~~~nz error="duplicate member `F` in `M`"
package main;

class M {
    public int F(int x) => x;
    public string F(string s) => s;
}

void Main(string[] args) { }
~~~

**The `field` keyword**

~~~nz error="unknown name `field`"
package main;

class C {
    public int P {
        get => field;
        set => field = value;
    }
}

void Main(string[] args) { }
~~~

**Conversion operators**

~~~nz error="operator `double` cannot be overloaded"
package main;

struct Meters {
    public double v;
    public static implicit operator double(Meters m) => m.v;
}

void Main(string[] args) { }
~~~

**Static constructors**

~~~nz error="`static` is not supported here"
package main;

class C {
    static C() { }
}

void Main(string[] args) { }
~~~

**Static members of generic types**

```nz error="not supported yet: a static member of a generic type"
package main;

class Box<T> {
    public static int Count() => 0;
}

void Main(string[] args) { }
```

**Boxing**

`object` is the top type of class objects ([24.2](../24-reflection-and-meta-programming.md#object)); a value is never boxed into it:

~~~nz error="cannot convert `int` to `object`"
package main;

void Main(string[] args) {
    object o = 1;
}
~~~

**`[Flags]`**

```nz output="3\n"
package main;

import std.io.Console;

enum Perm { None = 0, Read = 1, Write = 2 }

void Main(string[] args) {
    var p = Perm.Read | Perm.Write;
    Console.WriteLine($"{(int)p}");
}
```

**Attribute targets: `[return: ...]`, `[assembly: ...]`, `[module: ...]`**

```nz error="attribute targets are not supported yet"
package main;

[return: Tag]
string Name() { return "n"; }

void Main(string[] args) { }
```

**`#if`, `#elif`, `#else`, `#endif`, `#define`, `#undef`**

```nz error="unexpected character"
package main;

#define FAST
#if FAST
void Main(string[] args) { }
#endif
```

**`async void`**

An `async` function returns a task, so that its caller can await it ([7.1](../07-concurrency-and-parallel-programming.md#71-concurrency)); one that returns `void` is refused:

~~~nz error="an `async` function cannot return `void`"
package main;

import std.async.Task;

async void F() {
    await Task.Yield();
}

void Main(string[] args) { }
~~~

**Reflection beyond names**

`typeof(T)` and `Type` give the name of a type ([24.2](../24-reflection-and-meta-programming.md#typeof-and-type)); a `Type` has no members, fields or methods to read or call, and no value has `GetType()`:

~~~nz error="`Type` has no member `GetMethods`"
package main;

class Dog { }

void Main(string[] args) {
    var m = typeof(Dog).GetMethods();
}
~~~

**`dynamic`**

~~~nz error="unknown type `dynamic`"
package main;

void Main(string[] args) {
    dynamic o = 1;
}
~~~

## Not supported

NZ does not support these constructs:

- `namespace` and `using` directives: `package` and `import` replace them (1.8).
- Finalizers `~C()`: `Dispose` is the one destructor, and `IDisposable` runs at every drop (17.7).
- Query expressions (`from x in xs select x`): loops and methods cover the use.
- Anonymous types (`new { X = 1 }`): tuples cover the use.
- Boxing values into `object`: `object` holds class objects only, and a value type never converts to it; a struct or a number goes in as a `Box<T>` ([24.2 Reflection](../24-reflection-and-meta-programming.md#242-reflection)).

The compiler refuses `namespace`, finalizers and anonymous types:

**`namespace` and `using` directives**

~~~nz error="NZ has no `namespace`"
namespace App;

void Main(string[] args) { }
~~~

**Finalizers**

```nz error="NZ has no finalizers"
package main;

class C {
    ~C() { }
}

void Main(string[] args) { }
```

**Anonymous types**

```nz error="expected identifier"
package main;

void Main(string[] args) {
    var a = new { X = 1 };
}
```
