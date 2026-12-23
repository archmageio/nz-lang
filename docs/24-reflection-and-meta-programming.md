# 24. Reflection and meta-programming

> NZ is still in development and is not stable. Anything in this documentation can change.

## 24.1 Attributes

An **attribute** is a note in square brackets in front of a declaration. It is compile-time data. The compiler knows `[Test]` (below) and the interop attributes of [23.1](23-serialization-and-interoperability.md#231-c-interop), `StructLayout`, `FieldOffset`, `Link` and `Export`, which come from `std.interop` and need `import std.interop.*;` or an import of the name. They may also be written with the `Attribute` suffix (`[LinkAttribute(...)]`) or with the whole name (`[std.interop.Link(...)]`, which needs no import). Each built-in attribute is given once per declaration, only where it applies. Any other name is accepted by the parser, kept in the syntax tree (`nzc parse` shows it), warned about, and read by nothing yet. An attribute is a marker and adds no members; code that the compiler writes for a type comes from a macro, written `[#Name]` ([Macros](+/Syntax-Declarations.md#114-macros)).

**Where.** Before a top-level function, `class`, `struct`, `interface` or `enum`, and before a member: a method, a field, a property or an interface member. After the `///` comment of the declaration and before `public` or `private`. Anywhere else is a syntax error: on an enum variant, a parameter, a statement. A local function gets its own message:

```nz fragment error="attributes on local functions are not supported yet"
[Test]
int Twice(int x) {
    return x * 2;
}
Console.WriteLine($"{Twice(2)}");
```

**One per line.** Each attribute stands on a line of its own before the declaration, one name per `[...]`. The parser also reads a list of several, `[A, B]`, and lists on one line, `[A] [B] void F()`; `nzc fmt` writes each attribute on its own line. An empty list `[]` and a trailing comma in a list are errors. A name may be qualified, `[geo.Tag]`, which is never the built-in `Test`.

**Arguments.** `[Route("/users", method: "GET")]`: arguments are positional or named, and the two may be mixed. A named argument has two forms: `name: value` names a constructor parameter and `Name = value` sets a field or property. The built-in attributes say which is which: `EntryPoint` and `Pack` are fields, so `EntryPoint = "puts"` is right and `EntryPoint: "puts"` is an error; a named argument is given once. Each argument is a literal (a number may have a sign), a constant expression of `int`, `long` and `bool` values such as `60 * 60`, or, for `StructLayout`, a member of `LayoutKind`. A call, a variable, a string built with `+` or a real-number expression is an error.

**Targets.** `[return: Tag]` names what the attribute is for. The target is parsed, then refused: `attribute targets are not supported yet`.

```nz error="attribute targets are not supported yet"
package main;

[return: Tag]
string Name() { return "n"; }

void Main(string[] args) { }
```

**Unknown names.** A name that is not a built-in attribute (`Test`, and the interop attributes `StructLayout`, `FieldOffset`, `Link` and `Export`, which, need their import, `import std.interop.*;`, or their whole name, `[std.interop.StructLayout(...)]`; the `Attribute` suffix may be written) is a warning, `unknown attribute`, and `-Werror` turns it into an error. The warning is there because the attribute has no effect yet; how attributes will be read is still open.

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

## 24.2 Reflection

NZ names types at run time and has a top type for class objects; there is no reflection beyond that: no list of members, no reading or calling a member by its name, and no attributes read at run time.

### `typeof` and `Type`

`typeof(T)` gives a `Type`, the type `T` as a value. `T` is any type a declaration can name: `int`, `string`, `List<string>`, `Point?`, `int[]`, a tuple, a declared class, struct, enum or union, `object`, or a type parameter, which names the type argument of the instance. `typeof(void)` is an error.

A `Type` is plain data that copies. `Name` is the type as NZ writes it without its package (`List<string>`); `FullName` adds the package of each declared type (`std.collections.List<string>`, `main.Point`); a built-in type is its keyword in both. `ToString()`, string interpolation and `+` with a string give `FullName`. `==` and `!=` tell whether two `Type`s name the same type.

```nz output="List<string>\nstd.collections.List<string>\nmain.Point\nlong\nTrue\nFalse\n"
package main;

import std.io.Console;
import std.collections.List;

struct Point {
    public int x;
}

string Kind<T>() => typeof(T).FullName;

void Main(string[] args) {
    Type t = typeof(List<string>);
    Console.WriteLine(t.Name);
    Console.WriteLine(t);
    Console.WriteLine(typeof(Point).FullName);
    Console.WriteLine(Kind<long>());
    Console.WriteLine(typeof(int) == typeof(int));
    Console.WriteLine(t == typeof(List<int>));
}
```

`typeof(T)` is not a constant, so it is not a pattern: a `switch` tests it in a `when` guard.

```nz output="an int\nother Point\n"
package main;

import std.io.Console;

struct Point {
    public int x;
}

string Describe(Type t) {
    switch (t) {
        case var x when x == typeof(int):
            return "an int";
        default:
            return "other " + t.Name;
    }
}

void Main(string[] args) {
    Console.WriteLine(Describe(typeof(int)));
    Console.WriteLine(Describe(typeof(Point)));
}
```

No value has a `GetType()` member. To find out which class an object is, test it with `is` or a `switch` (below); to name a type, write `typeof(C).Name`.

### `object`

`object` is the top type of class objects. A variable, parameter, field or element of type `object` owns one object of any class, as a variable of an interface type does. Converting a class value to `object` moves it; `in object` lends one; `object?` may be null. An interface value converts to `object` too.

A value of any other type never converts to `object`: NZ does not box values. A number, `bool`, `char`, `string`, an enum, a struct, a union, a tuple, an array, a collection or a function value is refused; to hold one in an `object`, put it in a class, such as the library's `Box<T>`.

```nz fragment error="cannot convert `int` to `object`: only class objects convert to `object`, and a value is never boxed"
object o = 5;
```

```nz fragment output="5\n"
object o = new Box<int>(5);
if (o is Box<int> b) {
    Console.WriteLine(b.value);
}
```

Three ways take a class out of an `object`:

- `o is C` tests the object's class; a class derived from `C` matches. `o is C c` lends the object as `c` where the test holds, and `o` keeps it.
- `(C)o` moves the object out as a `C`. When it is no `C`, the cast throws `InvalidCastException` and the object is dropped.
- `o as C` moves the object out as a `C?`: null when it is no `C` (the object is then dropped) or when `o` is null.

After `(C)o` or `o as C` the variable `o` is moved, as after any move; to keep the object where it is, test it with `is`.

```nz output="dog Rex\ncat 9\nRex\ncaught\n"
package main;

import std.io.Console;

class Dog {
    public string Name { get; set; }

    public Dog(string name) {
        this.Name = name;
    }
}

class Cat {
    public int Lives { get; set; } = 9;
}

string What(in object o) {
    if (o is Dog d) {
        return "dog " + d.Name;
    }
    if (o is Cat c) {
        return $"cat {c.Lives}";
    }
    return "something";
}

void Main(string[] args) {
    object a = new Dog("Rex");
    object b = new Cat();
    Console.WriteLine(What(in a));
    Console.WriteLine(What(in b));
    Dog d = (Dog)a;
    Console.WriteLine(d.Name);
    try {
        Dog wrong = (Dog)b;
    } catch (InvalidCastException e) {
        Console.WriteLine("caught");
    }
}
```

An `object` has no members: no `ToString()`, `Equals`, `GetHashCode()`, `GetType()` or any other. A call on an `object` would run code of a class the line does not name, so NZ asks the code to name it: take the class out first, then use the class's own members. For the same reason an `object` has no text: string interpolation, `+` with a string and `Console.WriteLine` refuse it.

```nz fragment error="`object` has no members, so it has no `Equals`"
object a = new Box<int>(5);
object b = new Box<int>(5);
bool same = a.Equals(b);
```

`==` and `!=` on two `object`s compare identity. `List<object>` and `Dictionary<string, object>` hold objects of any class, each owned by the collection. A `switch` on the class reads the objects back:

```nz output="Money { Cents = 5 }\nTrue\nFalse\nplain\n2\n"
package main;

import std.io.Console;
import std.collections.List;

[#Equals]
[#Format]
class Money {
    public long Cents { get; set; }

    public Money(long cents) {
        this.Cents = cents;
    }
}

class Plain {
}

string Text(in object o) => o switch {
    Money m => m.ToString(),
    Plain => "plain",
    _ => "?",
};

void Main(string[] args) {
    object a = new Money(5);
    object b = new Money(5);
    Console.WriteLine(Text(in a));
    if (a is Money x && b is Money y) {
        Console.WriteLine(x.Equals(y));
    }
    Console.WriteLine(a == b);
    mut var items = new List<object>();
    items.Add(new Plain());
    items.Add(a);
    Console.WriteLine(Text(in items[0]));
    Console.WriteLine(items.Count);
}
```

What it costs: an object carries a pointer to its class only when its class needs one at run time (a class with a base or a derived class, a class that implements an interface, or a class whose values are converted to `object` somewhere in the program), which `is`, `as` and a cast read. A program that never converts a class to `object` pays nothing for it.

`object` is not written after `:` in a class (every class converts to it) and is no constraint of a type parameter. A `Type` is made only by `typeof(T)`, never by `new`. A program built with `--no-runtime` cannot use `Type` or `object`.

Not supported yet: converting a type parameter to `object`; `(C)o` to a generic class (`(Box<int>)o`; use `o as Box<int>` or `is`); a cast or `as` from `object` to an interface; `(object)x` written as a cast (a class value converts to `object` without one); `?.` and `==` on a `Type?`; a `Type` as a `Dictionary` key.

## 24.3 Meta-programming

This section is not written yet.

Previous: [23. Serialization and interoperability](23-serialization-and-interoperability.md#23-serialization-and-interoperability) · [Contents](README.md) · Next: [25. Ecosystem and frameworks](25-ecosystem-and-frameworks.md#25-ecosystem-and-frameworks)
