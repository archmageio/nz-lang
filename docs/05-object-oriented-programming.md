# 5. Object-oriented programming

> NZ is still in development and is not stable. Anything in this documentation can change.

## 5.1 Object

This section is not written yet.

Outline:

- Making an object
- Owning, moving and lending an object

## 5.2 Class

A `class` is a heap object with a **single owner** (move-only); a `struct` is a value stored in place, which moves too unless `[#Copy]` stands above its declaration (see [Copying and moving](+/Ownership.md#copying-and-moving-copy)). An object is freed when its owner goes out of scope.

```nz output="1\n"
package main;

import std.io.Console;

class Counter {
    int count;
    string label = "counter";

    public mut int Next() {
        count += 1;
        return count;
    }
}

void Main(string[] args) {
    mut var c = new Counter();
    int n = c.Next();
    Console.WriteLine($"{n}");
}
```

Assigning an object to another variable, or passing it to a parameter without a modifier, **moves** it: the new owner has it, and the old variable cannot be used again until it is given a new value. Passing an object somewhere and then using it again is rejected:

```nz error="moved"
package main;

import std.io.Console;

class Counter {
    public int Count { get; set; }
}

void Show(Counter c) {
    Console.WriteLine($"{c.Count}");
}

void Main(string[] args) {
    var c = new Counter();
    Show(c);
    Show(c);
}
```

To keep the object, lend it instead: `in` lends it for reading and `ref` lends it to be changed. The caller still owns it after the call. `in` is a read-only reference for every type, value types included, not a copy, except `in string` and `in string?`, which hold a copy of their own (see [Ownership: Strings](+/Ownership.md#strings)) ([Ownership](+/Ownership.md#borrowing-in-and-ref)):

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

A field or property needs a value: **an initial value, an optional type, or an assignment in every constructor**. Numbers, `bool` and `char` are zero automatically, and a `string` is the empty string `""`; a class, a struct, an array or a list has no default:

```nz error="needs a value"
package main;

class Label { }

class User {
    Label name;
}

void Main(string[] args) { }
```

```nz
package main;

class User {
    string name = "no name";
    string? note;
    int age;
}

void Main(string[] args) { }
```

## 5.3 Property and method

### Properties

**Properties** use `get` and `set`; a property without `set` cannot be assigned:

```nz
package main;

class Item {
    int Qty { get; set; }
    string? Note { get; set; }
}

void Main(string[] args) { }
```

An **auto-property** (`{ get; set; }`, `{ get; }`, `{ get; init; }`) stores its value like a field and may have an initializer (`= value;`). A struct auto-property is a variable, so `c.P.X = 1` changes the stored struct; with a computed property NZ refuses it, because the getter returns a new value. A get-only auto-property is set by its initializer or in a constructor of its type; an `init` property also by an object initializer. One accessor may be `private` (`{ get; private set; }`): outside the type the property is then read-only.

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

A **computed property** has accessors with bodies: `get { ... }` returns the value, `set { ... }` (or `init { ... }`) receives it as `value`. It has no storage of its own. `=> expr` is a getter written as one expression, for the whole property (`int Area => W * H;`) or for one accessor (`get => n;`). Accessors are all bodies or all `;`, never mixed.

```nz output="Temp 20 68 21\n"
package main;
import std.io.Console;

class Thermometer {
    double celsius;

    public double Celsius {
        get { return celsius; }
        set {
            if (value < -273.15) {
                return;
            }
            celsius = value;
        }
    }

    public double Fahrenheit => celsius * 9 / 5 + 32;
}

void Main(string[] args) {
    mut var t = new Thermometer();
    t.Celsius = 20;
    t.Celsius = -300;
    double f = t.Fahrenheit;
    t.Celsius += 1;
    Console.WriteLine($"Temp 20 {f} {t.Celsius}");
}
```

Reading a computed property calls its getter, assigning calls its setter, and `+=`, `++` and the other compound forms call the getter once and the setter once. The receiver and the index of a compound write are evaluated once, first, then the getter, the value and the setter; a value that could change the receiver's variable or field before the setter runs (`c.P += Bump(ref c)`) is refused for now. A computed property is not a variable: it cannot be passed by `ref`, a setter cannot change a struct value that is not a variable (a call result, a list element, another property's value), and a field of a struct value that a getter, an indexer or an operator gave cannot be assigned (`c.P.X = 1`, `g[0].X++`: the change would be lost):

```nz error="not a variable"
package main;

struct Size {
    int w;
    public int W {
        get { return w; }
        set { w = value; }
    }
}

Size Make() { return new Size(); }

void Main(string[] args) {
    Make().W = 3;
}
```

Not supported yet: using the value of an assignment, a compound assignment or `++`/`--` through a computed property inside a larger expression (write it as a statement); a compound assignment whose value may change the receiver's variable or field before the setter runs (`c.P += Bump(c)` where `Bump` takes `ref C`, or any call when the receiver is reached through a `Shared<T>` handle; compute the value into a variable first); a computed property set in an object initializer or marked `required`; a computed property inside a property pattern (`c is { P: > 0 }`: such a pattern reads fields and auto-properties; test `c.P is > 0` instead, which calls the getter once); static properties; accessor bodies in an interface.

#### Properties in interfaces

An interface may ask for a property: its type and its accessors, without bodies. A class or struct implements it with an auto-property, a computed one or an inherited one, which has the same type, is `public` and has at least the accessors asked for. A default method of the interface may use the property by its name:

```nz output="Rex weighs 7\nRex weighs 8\n"
package main;

import std.io.Console;

interface IPet {
    string Name { get; }
    int Weight { get; set; }
    string Text() => $"{Name} weighs {Weight}";
}

class Dog : IPet {
    public string Name => "Rex";
    public int Weight { get; set; } = 7;
}

void Feed<T>(ref T pet) where T : IPet { pet.Weight += 1; }

void Main() {
    mut var d = new Dog();
    Console.WriteLine(d.Text());
    Feed(ref d);
    Console.WriteLine(d.Text());
}
```

Through an interface a read calls the getter and a write the setter, so a write needs a receiver that may be changed (`mut` or `ref`), as a call of a `mut` method does. The accessors ask for values that can be copied: numbers, strings, enums, `[#Copy]` structs. An auto-property cannot give away a value that moves, such as a `List<T>`; ask for a borrow with `in`, and return the field:

```nz output="2\n"
package main;

import std.io.Console;
import std.collections.List;

interface IBag { in List<string> Items { get; } }

class Bag : IBag {
    List<string> items = ["a", "b"];
    public in List<string> Items => in items;
}

void Main() {
    IBag b = new Bag();
    Console.WriteLine(b.Items.Count);
}
```

#### Virtual and abstract properties

A property of a class may be `virtual`, `abstract` or `override`, as a method may. A use calls the accessor of the object's own class, and `base.P` that of the base class:

```nz output="square 4\nsmall square 4\n"
package main;

import std.io.Console;

abstract class Shape {
    public abstract int Area { get; }
    public virtual string Name { get; set; } = "shape";
    public string Text() => $"{Name} {Area}";
}

class Square : Shape {
    public override int Area => 4;
    public override string Name { get => base.Name; set { base.Name = "small " + value; } }
}

void Main() {
    mut Shape s = new Square();
    Console.WriteLine($"square {s.Area}");
    s.Name = "square";
    Console.WriteLine(s.Text());
}
```

An override has the type, the accessors and the visibility of the property it overrides: with both `get` and `set` in the base class, write both. Not supported yet: a constructor that sets a `virtual` property with `set` of its own class when another class derives from it (the setter could be one that runs before the derived object is ready), `init` on a virtual property or one of an interface, and an interface property implemented by a parameter of a `[#Record]`.

### Indexers

An **indexer** lets a class or struct be indexed like an array: `T this[P p] { get { ... } set { ... } }`. Its accessors need bodies (it has no storage), the setter receives `value`, and it is private when no access keyword is written, as every member. A user indexer does not make a type usable in `foreach`.

```nz output="16 0 n3\n"
package main;
import std.io.Console;

class Grid {
    int[] cells = new int[4];

    public int this[int i] {
        get { return cells[i]; }
        set { cells[i] = value; }
    }
}

class Names {
    public string this[int i] => $"n{i}";
}

void Main(string[] args) {
    mut var g = new Grid();
    g[1] = 5;
    g[1] += 2;
    g[1]++;
    g[1] *= 2;
    var n = new Names();
    Console.WriteLine($"{g[1]} {g[0]} {n[3]}");
}
```

### Operator overloading

**Operators** can be declared by a class or struct: `public static T operator +(A a, B b)`. The operators that can be declared are `+ - ! ~ ++ --` (unary) and `+ - * / % == != < > <= >= & | ^ << >>` (binary); `==` and `!=`, `<` and `>`, `<=` and `>=` are declared in pairs, at least one parameter has the declaring type, and `++`/`--` take and return it. The operands are lent with `in` and never moved; the result is a new value. `a += b` uses `+`, and `a == null` stays the null test.

```nz output="8 6 -6 False True\n"
package main;
import std.io.Console;

struct Vec {
    public int x;

    public static Vec operator +(Vec a, Vec b) => Make(a.x + b.x);
    public static Vec operator *(Vec a, int k) => Make(a.x * k);
    public static Vec operator -(Vec a) => Make(-a.x);
    public static Vec operator ++(Vec a) => Make(a.x + 1);
    public static bool operator ==(Vec a, Vec b) => a.x == b.x;
    public static bool operator !=(Vec a, Vec b) => a.x != b.x;

    public static Vec Make(int x) {
        mut var v = new Vec();
        v.x = x;
        return v;
    }
}

void Main(string[] args) {
    mut var a = Vec.Make(2);
    var b = Vec.Make(3);
    var c = a + b * 2;
    a += b;
    a++;
    Console.WriteLine($"{c.x} {a.x} {(-a).x} {a == b} {a != b}");
}
```

Not supported yet: an indexer with several parameters, more than one indexer or more than one operator with the same symbol in a type, an indexer or operator in an interface, operators of a generic type, conversion operators (`implicit`, `explicit`) and `true`/`false`, and using the value of a user `++` or `--` (write it as a statement).

## 5.4 Access modifiers

The visibility rules are in [20.3 Access modifiers](20-module-system-and-visibility.md#203-access-modifiers).

## 5.5 Namespace (NZ: packages)

Packages and imports are in [20. Module system and visibility rules](20-module-system-and-visibility.md#20-module-system-and-visibility-rules).

## 5.6 Encapsulation

This section is not written yet.

Outline:

- Private fields
- Properties as the public surface

## 5.7 Constructor

A **constructor** is a member named after its type, with no return type. A type may declare several; `new` picks the one whose parameters take the arguments (named and default arguments work as in calls), and when several do, the one whose parameter types equal the argument types. A type that declares a constructor has only the ones it declares; a type that declares none has the implicit `new T()`. A constructor is as visible as its type unless it is written `private`.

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

`: this(...)` runs another constructor of the same type first. A field without an initial value whose type has no default (`Name` above, a class) must be assigned on **every path** of every constructor that does not chain, before it is read and before `this` is used (a method call, `this` passed as a value). A local function called, or a `defer` that runs, while such a field is unassigned counts as a read; so does a lambda, or a local function used as a value, written where the field is unassigned, since it may be called at once. The arguments of `: this(...)` run before any constructor, so they may use the parameters and constants but no member of the object and no `this`. After `: this(...)` every field is assigned, except the `required` ones, which the object initializer sets later (below):

```nz error="is not assigned on every path"
package main;

class Label { }

class Token {
    Label text;

    Token(bool empty) {
        if (!empty) {
            text = new Label();
        }
    }
}

void Main(string[] args) { }
```

Creating an object runs, in order: the arguments of `new` from left to right, the field initializers (once, in the constructor that does not chain), the constructor bodies (a chained one first), then the object initializer.

A **primary constructor** writes the parameters after the type's name; the field initializers read them. Every other constructor of the type chains to it with `: this(...)`. Using a primary-constructor parameter in a method is not supported yet: store it in a field.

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

### Object initializers

`new T(args) { A = a, B = b }` sets fields and settable properties after the constructor ran, in the order written; `new T { ... }` uses the parameterless constructor. A member is set once per initializer.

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

A `required` member is set by the object initializer of every `new`, an inherited one too; it has no initial value. Until the initializer has finished, no code reads the member: a constructor of the type or of a class derived from it may read it only after assigning it itself, a type with a `required` member does not satisfy `where T : new()` (`new T()` could not set it), and when a value of the initializer throws, the object is freed without running its `Dispose`. A `readonly` field is assigned only by its initial value and by the constructors of its type (through `F` or `this.F`), and never by an object initializer. The parts of a `readonly` struct field are the field: they are not assigned or passed by `ref` elsewhere either. Outside those constructors a `mut` method cannot be called on a `readonly` struct field (NZ1981), while a method that only reads can. A `new` that leaves a `required` member out is an error:

```nz error="must set the required member"
package main;

class User {
    required string id;
    readonly int created;

    public User() {
        created = 1;
    }
}

void Main(string[] args) {
    var u = new User();
}
```

## 5.8 Variable shadowing

This section is not written yet.

Outline:

- Locals
- Fields and locals
- Local functions

## 5.9 Inheritance

A class may derive from one base class, written first after the colon, before any interfaces (`class Dog : Animal, IPet`). The derived class has every field and method of its base except the private ones and the constructors. A member marked `virtual` or `abstract` may be replaced in a derived class with `override`; a call then runs the method of the object's real class, whatever the type of the variable holding it. `abstract` members have no body and live in `abstract` classes, which cannot be created with `new`; a class that is not abstract must override every abstract member it inherits. `sealed` on a class stops further derivation, and `sealed override` stops further overriding. `base.M()` calls the base class's method directly, and `base.X` reads its field. A member declared again without `override` hides the inherited one (write `new` to say so; without it the compiler warns); a hidden member is chosen by the static type. A `protected` member is visible in its class and in derived classes.

A class that lists an interface maps each member of the interface to one of its members, declared or inherited, and a call through the interface runs that member. A derived class inherits the mapping. A member it hides with `new` hides the base's member from calls on the derived class only: a call through the interface still runs the member of the class that lists the interface (when that member is virtual, its override in the object's class). To map the interface to its own members, the derived class lists the interface again. A member that implements nothing may have another signature, or be `mut` where the interface member is not; once the class lists the interface again, its member must match the interface member and cannot be `mut` when that one is not. The same holds for a default member of the interface that the base takes: a derived class that declares a member of that name and does not list the interface again leaves the default body in place.

```nz output="A Lists A Hides\n"
package main;

import std.io.Console;

interface IShape { string Name(); }

class A : IShape {
    public string Name() => "A";
}

class Hides : A {
    public new string Name() => "Hides";
}

class Lists : A, IShape {
    public new string Name() => "Lists";
}

string Call(in IShape s) => s.Name();

void Main(string[] args) {
    IShape h = new Hides();
    IShape l = new Lists();
    A a = new Hides();
    Hides own = new Hides();
    Console.WriteLine($"{Call(in h)} {Call(in l)} {a.Name()} {own.Name()}");
}
```

A derived class converts to each of its ancestors: `Animal a = new Dog();` moves the object into `a`, an `in Animal` parameter borrows a `Dog`, and a `ref Animal` parameter takes only an `Animal` variable. An object is always dropped as its real class: dropping `a` above frees the `Dog` and everything it owns. Along a chain, each class that implements `IDisposable` runs the `Dispose` that implements it, the most derived first: the one it declares, or the one it inherits when it lists `IDisposable` without declaring its own (a `Dispose` that two levels share runs once). The values those `Dispose` methods release wait in one queue for the whole object. The object is freed first, then its fields are dropped, the base class's first; then the queued values are dropped in the order they were released, whichever level released them.

Constructors run in this order: the derived class's field initializers, then the arguments of `: base(...)`, then the base class's field initializers and constructor body, then the derived constructor body. A constructor without `: base(...)` calls the base's parameterless constructor. After a primary constructor, the base arguments go in the base list: `class Puppy(string name) : Animal(name)`.

```nz output="I say woof\nsmall I say yip\nrex\nTrue False\n"
package main;

import std.io.Console;
import std.collections.List;

abstract class Animal {
    public string Name { get; }
    public Animal(string name) { Name = name; }
    public abstract string Speak();
    public virtual string Describe() { return $"I say {Speak()}"; }
}

class Dog : Animal {
    public Dog(string name) : base(name) { }
    public override string Speak() { return "woof"; }
}

class Puppy(string name) : Dog(name) {
    public override string Speak() { return "yip"; }
    public override string Describe() { return "small " + base.Describe(); }
}

void Main(string[] args) {
    mut var zoo = new List<Animal>();
    zoo.Add(new Dog("rex"));
    zoo.Add(new Puppy("bit"));
    foreach (var a in zoo) {
        Console.WriteLine(a.Describe());
    }
    Animal first = new Dog("rex");
    if (first is Dog d) {
        Console.WriteLine(d.Name);
    }
    Console.WriteLine($"{first is Animal} {first is Puppy}");
}
```

```nz output="rex -1\n"
package main;

import std.io.Console;

class Animal { public string Name { get; set; } = "rex"; }
class Dog : Animal { public int Bark { get; set; } = 3; }
class Cat : Animal { }

int BarkOf(Animal a) {
    if (a is not Dog d) {
        return -1;
    }
    return d.Bark;
}

void Main(string[] args) {
    Animal a = new Dog();
    Animal c = new Cat();
    Console.WriteLine($"{a.Name} {BarkOf(c)}");
}
```

A constructor of a class that has derived classes runs before the derived constructor has assigned its fields, so it may not call on `this` a method that could reach an override (directly or through other methods), nor pass `this` on:

~~~nz error="cannot call `Describe` on `this`"
package main;

class Animal {
    string label = "";
    public Animal() { label = Describe(); }
    public virtual string Describe() { return "animal"; }
}

class Dog : Animal {
    string breed;
    public Dog() { breed = "collie"; }
    public override string Describe() { return breed; }
}

void Main(string[] args) {
    var d = new Dog();
}
~~~

`x is T` and `x is T v` test the real class of an object (`T` a class related to the type of `x`, or a class that implements the interface of an interface value); `v` borrows the object for reading, and `x is ref T v` borrows it for writing ([Ownership](+/Ownership.md#what-a-pattern-variable-may-do)). `x is not T` is the negation, and `x is not T v` binds `v` where the test fails: after `if (x is not Dog d) return;` the variable `d` is in scope and assigned for the rest of the block, as it is in the other branch of the `if` and in the right operand of `||` (it is not after an `if` whose branch can complete, nor after `&&`, and a loop condition's variable ends with the loop). Inside a generic function the test is judged at each call, with the call's type arguments: `IsDog(5)` for `bool IsDog<U>(in U u) { return u is Dog; }` is an error at the call (an `int` can never be a `Dog`), and a union value tested through a type parameter is not supported yet. A type pattern on a class works wherever a pattern stands: in a `switch` arm (`Dog d =>`, `case Cat:`), under `or`, `and` and `not` (`a is Dog or Cat`, `a is not Dog and not Cat`), and as the type of a property pattern (`Dog { Age: > 2 } d`); a variable of it borrows the object, as `x is T v` does. The classes a program declares can grow, so a `switch` expression over classes needs `_` (or an arm of the tested type itself) to cover every object, and an arm for a class derived from the class of an earlier arm is an error, since the earlier arm takes its objects. Not supported yet: `as`, casts between classes (`(Dog)a`), `is` with an interface as the target, virtual indexers, generic virtual methods and `private protected`. Also not supported yet: an explicit upcast `(Animal)d`, `foreach (Animal a in dogs)` over a list of a derived class, `Dog? ?? Animal`, a tuple converted element by element to a tuple of base classes, `abstract override`, covariant return types, overriding `ToString`, and a class chain of more than 2000 levels (code generation refuses it: the C compiler runs out of stack on the nested base structs somewhere past 4000). A base class that uses itself with ever larger type arguments (`class A<T> : B<A<A<T>>>`) is stopped by code generation, not by the check, and an `Arc<B>` that could hold an object of a generic derived class with a `Shared<_>` or `WeakReference<_>` inside (`D<Shared<B>>`) is refused by code generation too.

```nz output="old dog rex\ncat or fish\nanimal\nTrue\n"
package main;

import std.io.Console;
import std.collections.List;

class Animal {
    public string Name { get; set; } = "";
    public int Age { get; set; }
}

class Dog : Animal { }

class Cat : Animal { }

class Fish : Animal { }

class Bird : Animal { }

string Describe(in Animal a) => a switch {
    Dog { Age: > 2 } d => $"old dog {d.Name}",
    Dog => "young dog",
    Cat or Fish => "cat or fish",
    _ => "animal",
};

void Main(string[] args) {
    mut List<Animal> all = new List<Animal>();
    all.Add(new Dog { Name = "rex", Age = 3 });
    all.Add(new Fish());
    all.Add(new Bird());
    foreach (var a in all) Console.WriteLine(Describe(in a));
    Animal b = new Bird();
    Console.WriteLine(b is not Dog and not Cat);
}
```

## 5.10 Abstract

This section is not written yet.

Outline:

- Abstract classes
- Abstract members

## 5.11 Enumerated types

Enums are described in [1.4.6 Enum](01-basic-data-structures.md#146-enum).

## 5.12 Extension methods

**Extension methods.** A top-level function whose first parameter is marked `this` can also be called as if it were a member of that parameter's type: `5.Double()` calls `Double(5)`. The receiver is evaluated first, then the arguments. On a copied type the receiver is a plain `this` parameter (a copy); on a type that moves (a class, a list, an array, a struct or union without `[#Copy]`, a type parameter) it must say how it borrows the receiver, `this in T` (read) or `this ref T` (write), so calling an extension never moves the receiver. A `this ref` receiver must be a variable, field or element, as any `ref` argument.

```nz output="20 hi!! 5 2 3\n"
package main;

import std.io.Console;
import std.collections.List;

int Double(this int x) {
    return x * 2;
}

string Exclaim(this string s, int times = 1) {
    mut string r = s;
    for (int i = 0; i < times; i++) {
        r = r + "!";
    }
    return r;
}

int Total(this in List<int> xs) {
    mut int t = 0;
    foreach (var x in xs) {
        t += x;
    }
    return t;
}

void Bump(this ref int x) {
    x++;
}

void Main(string[] args) {
    mut List<int> l = new List<int>();
    l.Add(2);
    l.Add(3);
    mut int n = 1;
    n.Bump();
    n.Bump();
    Console.WriteLine($"{5.Double().Double()} {"hi".Exclaim(times: 2)} {l.Total()} {l.Count} {n}");
}
```

```nz error="must borrow its receiver"
package main;

import std.collections.List;

int Size(this List<int> xs) {
    return xs.Count;
}

void Main(string[] args) { }
```

How an extension is found: a member of the receiver's type always wins over an extension of the same name; otherwise the function must be visible in the file (declared in the package or imported) and its first parameter marked `this`. There is no overloading: one name names one function. The receiver's type must be exactly the extended type once type parameters are inferred: no numeric widening (`5.Twice()` does not reach `this long x`) and no `int` to `int?`; an optional variable narrowed by `!= null` still reaches an extension on its optional type. Through a `Shared<T>` or `Arc<T>` handle an extension on `T` is reached as a member of `T` is, lending the object for the call (`this ref` through an `Arc<T>` is refused: its object never changes). An extension through `?.` and an extension on a type name (`Color.F()`) are not supported yet. An extension can always be called as a plain function too (`Double(5)`).

## 5.13 The `base` keyword

This section is not written yet.

Outline:

- Calling a base constructor
- Calling a base member

## 5.14 Polymorphism

This section is not written yet.

Outline:

- Virtual calls
- Interfaces

## 5.15 Meta-programming

Attributes and reflection are in [24. Reflection and meta-programming](24-reflection-and-meta-programming.md#24-reflection-and-meta-programming).

## 5.16 Static

A class or struct can have member constants, static fields and static methods. A static member belongs to the type, not to an object: it is reached as `Type.Name`, or by its bare name inside the type. A static method has no `this`; inside it, an instance member is an error.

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

A static member is never reached through an object:

~~~nz error="`Twice` is static"
package main;

class Counter {
    public static int Twice(int x) => x * 2;
}

void Main(string[] args) {
    int n = new Counter().Twice(1);
}
~~~

- A **static field** is a static (see [Statics](#static-variables)): the same initializer rules, `unsafe` for a mutable one, and an owned one is dropped at exit. It is not part of the object.
- A **member constant** is static already: `static const` is an error.
- A **static method** may use the static members and constants of its type by bare name, and is called by bare name from the type's other methods and local functions.
- A plain `readonly` field (not `static`) is assigned only by its initial value and the constructors of its type (see [Object initializers](#object-initializers)).
- Static members of generic types, static properties, and static members of interfaces are not supported yet.

### Static classes

`static class` is a class whose members are all static: it groups functions and constants and has no instances. An instance field, property, method, indexer, constructor or operator in it is an error, and so is using it as a type (a variable, parameter, return value, field, array element or type argument) or writing `new` on it. Call its members as `Type.Name`:

```nz output="True\nFalse\n8\n"
package main;

import std.io.Console;

static class Chars {
    public const int Base = 4;
    public static bool IsDigit(char c) { return c >= '0' && c <= '9'; }
    public static int Twice(int x) => x * 2;
}

void Main(string[] args) {
    Console.WriteLine(Chars.IsDigit('5'));
    Console.WriteLine(Chars.IsDigit('x'));
    Console.WriteLine(Chars.Twice(Chars.Base));
}
```

An extension method (`this` on the first parameter) is still declared as a top-level function, not inside a static class; the compiler says so. A static class cannot be a base class or derive from one.

### Static variables

A `static` is one variable for the whole program, declared at the top level or as a [static field](#516-static). A mutable static can be read and written only inside `unsafe`: an `unsafe { ... }` block, or an `unsafe` function, method, class or struct. A `static readonly` is never written and can be read anywhere.

```nz output="hi 2\n"
package main;

import std.io.Console;

static mut int counter;
static readonly string greeting = "hi";

unsafe void Bump() {
    counter++;
}

void Main(string[] args) {
    unsafe {
        Bump();
        Bump();
        Console.WriteLine($"{greeting} {counter}");
    }
}
```

~~~nz error="can only be used inside `unsafe`"
package main;

static int counter = 0;

void Main(string[] args) {
    counter = 1;
}
~~~

- **Initializers are constant.** A static starts with a constant expression, a `char`, `float` or `double` literal (`static readonly char sep = ',';`), `null` (optional types), `default`, or nothing when its type has a default value (numbers, `bool`, `char`, `string`, optionals). An array static starts with an array of such values, written as a collection expression or in braces (`static readonly string[] keywords = ["if", "else"];`): its values are known when the program is compiled, so no code runs before `Main`; the array is made before `Main`, as the same expression in a function makes it, and freed at exit. A spread (`[..xs]`) and any other value computed when the program starts (`static List<int> xs = new List<int>();`) are not supported yet. A static of an enum type starts with a member of that enum (`static readonly Color c = Color.Red;`, `static Color? d = Color.Red;`) or is optional (`static Color? e = null;`; enums have no default). A member keeps its enum's type there too: `static int n = Color.Red;` and `const int K = Color.Red;` are errors (``cannot implicitly convert `Color` to `int`; write `(int)Color.Red` ``), and `(int)Color.Red` works. The same holds for a tuple: `(int, int)` needs `(int, int)?`, as a tuple field needs an initializer.

```nz output="Green 1\n"
package main;

import std.io.Console;

enum Color { Red, Green }

static readonly Color start = Color.Green;
static readonly int index = (int)Color.Green;

void Main(string[] args) {
    Console.WriteLine($"{start} {index}");
}
```

~~~nz error="cannot implicitly convert `Color` to `int`"
package main;

enum Color { Red, Green }

static readonly int index = Color.Green;

void Main(string[] args) {
}
~~~

A `static readonly` array can be read anywhere, walked with `foreach` while the loop calls functions (nothing can assign a `static readonly`, so no call can free it), and lent with `in`; its elements cannot be written, and it cannot be moved out:

```nz output="1\n|ab|\n"
package main;

import std.io.Console;

static readonly string[] keywords = ["if", "else", "while"];
static readonly char[] blanks = [' ', '\t'];

int Find(string word) {
    for (int i = 0; i < keywords.Length; i++) {
        if (keywords[i] == word) {
            return i;
        }
    }
    return -1;
}

void Main(string[] args) {
    Console.WriteLine(Find("else"));
    Console.WriteLine("|" + " ab \t".Trim(blanks) + "|");
}
```
- **Never narrowed.** A static is not narrowed, `readonly` or not, so `if (s != null) { ... }` does not make `s` non-null inside; test it with a pattern (`if (s is int v)`) or copy it into a local first.

- A static is a place: it can be passed by `ref`, and two `ref` arguments naming one static are an overlapping borrow.

#### Owned statics

A static of an owned type (a class, a list, an array, or a struct or tuple that owns something) is always optional, since such a type has no constant and no default. The static owns its value for the whole program:

- assigning a new value drops the old one;
- moving out of it is an error (pass it with `in`, or assign it a new value);
- the program drops every owned static when `Main` returns, in reverse declaration order (static fields included), before the `NZ_ALLOC_REPORT=1` report. `nzc test` drops them after each test. An `Abort`, a failed `Assert` or another runtime stop drops nothing, as everywhere.

```nz output="0\n"
package main;

import std.io.Console;

class Node {
    public int V { get; set; }
}

static mut Node? head;

void Main(string[] args) {
    unsafe {
        mut Node n = new Node();
        n.V = 1;
        head = n;
        head = new Node();
        if (head is Node h) {
            Console.WriteLine($"{h.V}");
        }
    }
}
```

~~~nz error="cannot move out of static `head`"
package main;

class Node {
    int v;
}

static Node? head;

void Main(string[] args) {
    unsafe {
        Node? n = head;
    }
}
~~~

**Any call may replace a static.** A function the compiler does not see at this point could assign `head = null`, which drops the node. So while something an owned static holds is in use, a call that may run NZ code is checked. Such a call is any call of a function, method, local function or static method, and `new T()` when a field initializer or the constructor of `T` may replace a static. So does a `Dispose` that may replace one, where its value is dropped. Calls of the standard library (`Console`, `List`, `Diag`, `string`) and `Abort`/`Assert` are not.

- Inside a `foreach` over a collection an owned static holds, such a call is an error.
- A pattern variable that borrows from an owned static (`if (head is Node h)`) can no longer be used after such a call. Test the static again after the call.
- When a call already holds part of an owned static (an `in` argument, the receiver of `head?.M(...)`, a `ref` to a field inside it), a later argument with such a call is an error. A `ref` to the whole static is allowed: it passes the static's address, read when the callee runs.
- The same for an assignment into an object a static holds (`h.V = F();`) and for an index into a list a static holds (`l[F()]`).

These rules also refuse some safe code. The fix is the same each time: compute the value in a statement of its own first.

~~~nz error="may replace static `head` while a borrow of it is still used"
package main;

class Node {
    public int V { get; set; }
}

static mut Node? head;

int Next() {
    return 2;
}

void Main(string[] args) {
    unsafe {
        head = new Node();
        if (head is ref Node h) {
            h.V = Next();
        }
    }
}
~~~

```nz output="2\n"
package main;

import std.io.Console;

class Node {
    public int V { get; set; }
}

static mut Node? head;

int Next() {
    return 2;
}

void Main(string[] args) {
    unsafe {
        head = new Node();
        int v = Next();
        if (head is ref Node h) {
            h.V = v;
            Console.WriteLine($"{h.V}");
        }
    }
}
```

**What `unsafe` vouches for.** The analysis checks one function at a time. A function that receives a lent static (`Count(in head)` with `int Count(in Node? n)`) cannot free it from safe code: a write to the static, or a call of a function that may write one, needs `unsafe` (see above). Inside `unsafe` code the programmer vouches for these:

- an `unsafe` function or method that receives a static by `in` or `ref`, or as its receiver (`head?.M()`), and calls something that assigns that static;
- an `unsafe` method of an object an owned static holds that frees the static (`ee?.M()` where `M` sets `ee = null`);
- an `unsafe` callee given a field inside a static by `ref` (`Rf(ref h.Next)` where `Rf` frees the static).

The checks above still refuse every such call that is visible where the static is held.

## 5.17 Metadata

Attributes are in [24.1 Attributes](24-reflection-and-meta-programming.md#241-attributes).

## 5.18 Nested types

A `class`, `struct`, `enum` or `union` (also a `[#Record]` class or struct) may be declared inside a class, struct or union. Inside the enclosing type its bare name is enough; from outside it is written `Outer.Inner`, as a type and in expressions (`new Outer.Inner()`, `Outer.Inner.Make()`, `Outer.Mode.Fast`). A nested type is an ordinary type: it has its own members, constructors and static members, it is owned, copied and dropped like a top-level one, and it may be nested further.

```nz output="1 2\n"
package main;

import std.io.Console;

public class Shape {
    public class Point {
        public int X { get; set; } = 1;
        public int Y { get; set; } = 2;
    }

    public Point Origin() { return new Point(); }
}

void Main(string[] args) {
    var p = new Shape().Origin();
    Shape.Point q = p;
    Console.WriteLine($"{q.X} {q.Y}");
}
```

A nested type is a member of its class, so a derived class inherits it: inside the derived class its bare name is enough, and from outside `Derived.Inner` names the same type as `Base.Inner`. A name is looked up in the class's own nested types first, then in those of its bases, nearest first, then in the types around the class. A private nested type of a base is not inherited, and a type nested in a generic base is not supported yet through a derived class (write `Base<int>.Inner`).

```nz output="7 1\n"
package main;

import std.io.Console;

class Shape {
    public enum Kind { Round, Square }
    public class Tag { public int Id { get; set; } = 7; }
}

class Circle : Shape {
    public Kind KindOf() => Kind.Square;
    public Tag Label { get; set; } = new Tag();
}

void Main(string[] args) {
    var c = new Circle();
    Circle.Tag t = new Circle.Tag();
    Console.WriteLine($"{t.Id} {(int)c.KindOf()}");
}
```

A nested type is **private to its enclosing type** unless it is written `public`: only the enclosing type, and the types declared inside it, can name it. A nested type can also use every private member of the types around it; the enclosing type cannot use the private members of a nested type. A type name written inside the enclosing type finds the nested types before the top-level ones, so a nested `Node` hides a top-level `Node` there. Two enclosing types may each declare a nested type of the same name.

~~~nz error="nested type `Hidden` is private to `Outer`"
package main;

class Outer {
    class Hidden { }
}

void Main(string[] args) {
    var h = new Outer.Hidden();
}
~~~

```nz output="9\n"
package main;

import std.io.Console;

class Outer {
    int secret = 9;

    public class Peek {
        public int Read(in Outer o) { return o.secret; }
    }
}

void Main(string[] args) {
    Console.WriteLine($"{new Outer.Peek().Read(in new Outer())}");
}
```

The nested type of a **generic** type takes the type parameters of the enclosing type first: `Box<int>.Cell` and `Box<string>.Cell` are different types, and inside `Box<T>` the name `Cell` means `Box<T>.Cell`. A nested type may declare parameters of its own (`Outer<int>.Pair<string>`).

```nz output="12\n"
package main;

import std.io.Console;

public class Box<T> {
    public class Cell {
        public T? Value { get; set; }
    }

    public Cell C { get; set; } = new Cell();
}

void Main(string[] args) {
    mut var b = new Box<int>();
    b.C.Value = 12;
    Console.WriteLine($"{b.C.Value}");
}
```

A dotted path written inside the generic type gets the same arguments (`I.K` inside `O<T>` is `O<T>.I.K`), and a nested type is reached through an alias of an instantiated type (`type A = O<int>;`, `A.I`).

```nz output="3 5\n"
package main;

import std.io.Console;

class O<T> {
    public class I {
        public class K { public int V { get; set; } = 3; }
        public T? A { get; set; }
    }

    public int Get() {
        var k = new I.K();
        return k.V;
    }
}

type Alias = O<int>;

void Main(string[] args) {
    mut var i = new Alias.I();
    i.A = 5;
    Console.WriteLine($"{new O<string>().Get()} {i.A}");
}
```

A bare name inside a nested type finds the member of the nearest enclosing type that has that name. A static member (a constant, a static field or method) is used as it stands; an instance member there is an error, because a nested type has no object of its enclosing type of its own. A nested enum may use the constants of its enclosing type by their bare names.

An `import` names a top-level declaration only: import `geo.Shape` and write `Shape.Point`. Importing `geo.Shape.Point` is an error that says so. A nested type cannot have the name of its enclosing type, of a member of it, or of a type parameter of the types around it. A package whose path equals the path of a type that has nested types is an error (the path `a.b.C` would name two things). In the generated C a nested type has its own name, built from its whole path, so it never meets a top-level type such as `Outer_Inner`.

Not supported yet: a type nested in an interface, a `static` nested type, an enum nested in a generic type, and static members of a type nested in a generic type (a static member of a generic type is not supported at all yet).

Previous: [4. Struct](04-struct.md#4-struct) · [Contents](README.md) · Next: [6. Exceptions and error handling](06-exceptions-and-error-handling.md#6-exceptions-and-error-handling)
