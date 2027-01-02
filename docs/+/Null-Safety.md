# Null Safety

The rule: **a non-optional type never holds `null`, and a `T?` cannot be used without a check.** This page details how the compiler enforces it.

## Basic rules

- `null` can only be assigned to a `T?`.
- A local variable must have a value before it is used.
- A field, a static or an array element that is not given a value starts with the default value of its type: zero for numbers, `bool` and `char`, and the empty string `""` for a `string`. `null` is the default only of a `T?`.
- A class, a struct, an array or a list has no default value, so `new Node[3]` is rejected for a class `Node`; `new Node?[3]` is accepted.
- An empty `T?` is never turned into a `T` by itself. Say it: `x ?? 0`, `s ?? ""`, or `x.Value`, which stops the program on an empty optional.

```nz error="no default value"
package main;

class Node { public int V { get; set; } }

void Main(string[] args) {
    var a = new Node[3];
}
```

```nz fragment
var a = new string[3];
var b = new string?[3];
var c = new int[3];
string s = default;
```

Here `a[0]` is `""` and `b[0]` is `null`. NZ has no `null` in a non-optional type, so the default of a `string` is the empty string, as the default of an `int` is `0`.

## What makes a `T?` safe to use (narrowing)

The compiler tracks, syntactically, the local variables and parameters (except `ref` parameters) that are certainly not `null` at a given point, and the fields reached from them through other fields (section [Fields](#fields)).

| Form | Safe in |
|---|---|
| `if (x != null)` | the `then` branch |
| `if (x == null) ... else` | the `else` branch |
| `if (x is T v)` | the `then` branch, and `v` has a non-optional type |
| `x != null && ...` | the right operand of `&&` |
| `x == null \|\| ...` | the right operand of `\|\|` |
| `x != null ? ... : ...` | the first arm of the ternary |
| `while (x != null)`, `for (...; x != null; ...)` | the loop body, not the step of the `for` |
| `x ??= v;` as a single statement inside a block | the rest of that block, for local variables and for fields (see below) |
| `x = value;` as a single statement inside a block, `value` not optional | the rest of that block, for local variables and for fields (see below) |
| `if (x == null) { return; }` (any test that fails to hold on the path that continues) | the statements after the `if`, in the same block; never past the end of a loop body or of a `defer`red statement, braced or not |
| `while (x == null) { ... }`, `for`, `do ... while` with no `break` | the statements after the loop, in the same block |

`?.`, `?[` and `??` are always allowed on an optional value, also on a variable that is narrowed, and so are `== null`, `is null` and `is not null` (a narrowed variable is tested as the optional it was declared). `x ?? y` on a narrowed variable is `x` (an owned `x` is moved, as any use of it moves it, and `y` never runs).

### Early exits and joins

A test that ends in an exit narrows the code after it. `return`, `break`, `continue` and `Abort(...)` leave the path, so only the path where the test failed goes on:

```nz output="3\nnone\n"
package main;

import std.io.Console;

double? Find(int k) {
    if (k > 0) { return k * 1.5; }
    return null;
}

string Show(int k) {
    var v = Find(k);
    if (v == null) { return "none"; }
    return $"{v}";
}

void Main(string[] args) {
    Console.WriteLine(Show(2));
    Console.WriteLine(Show(0));
}
```

```nz output="7\n"
package main;

import std.io.Console;

public class Node {
    public int V { get; set; }
    public Node? Next { get; set; }
    public Node(int v) { this.V = v; }
}

Node? Find(int k) {
    if (k > 0) { return new Node(k); }
    return null;
}

int Total(int count) {
    mut int total = 0;
    for (int i = 0; i < count; i++) {
        var n = Find(i);
        if (n == null) { continue; }
        total += n.V;
    }
    return total;
}

void Main(string[] args) {
    var n = Find(args.Length + 1);
    if (n == null || n.V > 5) { return; }
    Console.WriteLine(n.V + Total(4));
}
```

After an `if` the compiler knows what every path that continues proved (a join): `if (a == null) { return; } else if (b == null) { return; }` leaves both non-null, and `if (c) { x = new Node(1); } else { x = new Node(2); }` leaves `x` non-null. A name stays unknown when a continuing path did not prove it, when any path assigns `null` or an optional value to it, passes it by `ref`, or when a loop that writes it runs again (narrowing from before a loop is forgotten inside the loop for names the loop writes). The decision is conservative: where the compiler cannot tell, the name is not narrowed. A name an `is` pattern declares (`if (n is not Node m) { return; }`) can be used after the `if`, which every path without a match has left, and `n` itself is non-null there too.

```nz error="possibly null"
package main;

import std.io.Console;

public class Node {
    public int V { get; set; }
    public Node(int v) { v = v; }
}

Node? Find(int k) {
    if (k > 0) { return new Node(k); }
    return null;
}

void Main(string[] args) {
    Node? n = Find(1);
    if (args.Length > 0) {
        if (n == null) { return; }
    }
    Console.WriteLine(n.V);
}
```


`?.` needs a value on its left. A type name is not a value, so `Counter?.Hit()` is an error (write `Counter.Hit()`):

~~~nz error="`?.` cannot be used on the type `Counter`"
package main;

class Counter {
    public static void Hit() { }
}

void Main(string[] args) {
    Counter?.Hit();
}
~~~

```nz fragment
string? s = null;
bool ok = s != null && s.Length > 0;
bool empty = s == null || s.Length == 0;
var n = s != null ? s.Length : 0;
```

### Fields

The same tests narrow a field of a local variable, of a parameter or of `this`, and a field reached from one of them through other fields: `this.Head`, `Head` written without `this.`, `h.Head`, `h.Head.Next`. The field stays narrowed until something in between may write it:

- an assignment to the field or to what holds it (`h.Head = ...`, `h = ...`);
- a call of a `mut` method (or `Dispose()`) on what holds it; such a call ends what is below its receiver, so `h.Head.Cut()` keeps `h.Head` and ends `h.Head.Next`;
- `ref` or `out` of the field or of what holds it, and a `ref` borrow of them;
- a call that may run a lambda or a local function that writes it;
- a write or a `mut` call through a variable a pattern binds (`h is Holder q`, a `case` or a `switch` arm): it may name the same object as the field's path, so it ends every narrowed field; a write of a number, a `bool`, a `char` or a string through it ends none;
- a write or a `mut` call through a cast or a choice of objects (`((Holder)h).Head = null;`, `(b ? h : g).Clear();`), which also ends every narrowed field;
- any assignment or call inside `unsafe`.

A method without `mut` only reads its object, also a virtual or interface method (no override or implementation of it may be `mut`), and an `in` parameter cannot be written while the call lasts, so calls of such methods keep the field narrowed. A plain property (`{ get; set; }`) is narrowed as a field is. A property with a body, a virtual one and one of an interface are never narrowed, since each read may give another value; neither is a static, nor a field reached through a `Shared<T>` or `Arc<T>`, whose object another handle may share.

As for a local, an assignment of a value that is never null (`h.Head = new Node(1);`, `Head = n;` inside a method) or a `??=`, written as a whole statement, narrows the field too, until something may write it as above and to the end of the block the statement is in:

```nz output="1\n5\n"
package main;

import std.io.Console;

public class Node {
    public int V { get; set; }
    public Node(int v) { this.V = v; }
}

public class Holder {
    public Node? Head { get; set; }

    public mut int Fill() {
        Head ??= new Node(5);
        return Head.V;
    }
}

void Main(string[] args) {
    mut var h = new Holder();
    h.Head = new Node(1);
    Console.WriteLine(h.Head.V);
    h.Head = null;
    Console.WriteLine(h.Fill());
}
```

```nz output="3\n5\n"
package main;

import std.io.Console;

public class Node {
    public int V { get; set; }
    public Node? Next { get; set; }
    public Node(int v) { this.V = v; }
}

public class List2 {
    public Node? Head { get; set; }

    public int First() {
        if (Head == null) { return 0; }
        return Head.V;
    }
}

void Main(string[] args) {
    mut var l = new List2();
    l.Head = new Node(3);
    Console.WriteLine(l.First());
    if (l.Head != null && l.Head.Next == null) {
        l.Head.Next = new Node(5);
        if (l.Head.Next != null) { Console.WriteLine(l.Head.Next.V); }
    }
}
```

```nz error="possibly null"
package main;

public class Node {
    public int V { get; set; }
    public Node(int v) { v = v; }
}

public class Holder {
    public Node? Head { get; set; }
    public mut void Clear() { Head = null; }
}

void Main(string[] args) {
    mut var h = new Holder();
    if (h.Head != null) {
        h.Clear();
        int v = h.Head.V;
    }
}
```

## Null-conditional indexing `?[`

`a?[i]` indexes a `List<T>` or a `string` when `a` is not null, and is `null` otherwise. An array has no optional form, but one reached through `?.` is indexed the same way (`box?.Items?[0]`). The collection is evaluated once; the index is evaluated only when the collection is not null. The result is the element type made optional (unchanged when the element is already optional), so it is checked like any other optional:

```nz fragment output="True 0\n"
string? s = null;
byte? c = s?[0];
List<string>? names = null;
string shown = names?[0] ?? "none";
Console.WriteLine($"{c == null} {shown.Length - 4}");
```

`a?[i]` is a value, not a variable: assigning to it, `++` and passing it to a `ref` parameter are errors, and so is a range (`a?[1..]`). An index that is out of range throws `IndexOutOfRangeException`, as `a[i]` does, which a `catch` takes.

```nz fragment error="cannot assign to a null-conditional element"
List<int>? l = null;
l?[0] = 1;
```

## When a check stops applying

The compiler withdraws the "certainly not null" status when the value may change.

**Assignment**, including inside a block that was already checked:

```nz fragment error="possibly null"
string? s = null;
if (s != null) {
    s = null;
    int n = s.Length;
}
```

**A loop** that writes the variable, because the next iteration reads it again:

```nz fragment error="possibly null"
string? s = null;
if (s != null) {
    for (int i = 0; i < 3; i++) {
        int n = s.Length;
        s = null;
    }
}
```

**A `ref` argument**, because the called function may write it:

```nz error="possibly null"
package main;

void Clear(ref string? p) {
    p = null;
}

void Main(string[] args) {
    string? s = null;
    if (s != null) {
        Clear(ref s);
        int n = s.Length;
    }
}
```

**`defer`**: a deferred statement runs when the block that contains it ends, so it does not inherit checks from outside. A name written by a block's `defer` is no longer considered checked after that block ends, even if `??=` narrows it again inside the block. Inside the block, after the `defer` statement, the name is still considered checked because the deferred code has not run yet.

```nz fragment error="possibly null"
int? a = args.Length + 1;
if (a != null) {
    {
        defer { a = null; }
    }
    int b = a;
}
```

```nz fragment error="possibly null"
int? a = args.Length + 1;
if (a != null) {
    {
        defer { a = null; }
        a ??= 7;
    }
    int b = a;
}
```

```nz fragment output="1\n"
mut int? a = args.Length + 1;
if (a != null) {
    defer { a = null; }
    int b = a;
    Console.WriteLine($"{b}");
}
```

A `defer` cannot directly contain another `defer`; write `defer { defer X; }`:

~~~nz fragment error="cannot be the direct body of `defer`"
int x = 0;
defer defer x = 1;
~~~

**A condition that writes the checked variable**, for example `s != null && (s = null) == null`, proves nothing when the write runs after the check. A write that runs before it ends nothing: `Find(out s) && s != null` proves `s`.

## `??=` as a check

`x ??= v` assigns `x` only when `x` is `null`, and `v` is evaluated only then. As a single statement directly inside a block, `??=` on a local variable makes that variable certainly not null until the block ends.

```nz fragment output="5\n"
mut int? a = null;
a ??= 5;
int b = a;
Console.WriteLine($"{b}");
```

`??=` does not narrow when it is inside a branch that the other path does not repeat, a loop, an inner block or an expression (`if (c) { a ??= 5; }`, `(a ??= 5)`, `c && (a ??= 5) > 0`), or when its target is a property, a static, an element or a `ref` parameter (a field narrows as a local does, section [Fields](#fields)):

```nz fragment error="possibly null"
int? a = args.Length;
if (args.Length == 0) {
    a ??= 5;
}
int b = a;
```

```nz fragment error="possibly null"
int? a = null;
{
    a ??= 5;
}
int b = a;
```

```nz fragment error="possibly null"
int? a = null;
bool ok = args.Length == 0 && (a ??= 5) > 0;
int b = a;
```

The value of `??=` itself has type `T` when `v` has type `T`, so `int d = (c ??= 7) + 1;` is accepted.

## Lifted operators

Operators on `T?` where `T` is a number, `char`, `bool` or an enum are **lifted**. An arithmetic, bitwise, shift or unary operator gives `null` when an operand is `null`, and otherwise the plain operator's result as an optional (`int? + int` is an `int?`). The operation on the values runs only when every operand has a value, with the same promotion and checked arithmetic. `<`, `>`, `<=` and `>=` give a `bool`: `false` when an operand is `null`. On `bool?`, `&` and `|` follow a three-valued table (`false & null` is `false`, `true | null` is `true`); `&&` and `||` take only `bool`. Compound assignment and `++`/`--` are lifted too. The result stays optional, so it must be checked before it is used as a `T`:

```nz fragment output="11 [] False\n"
mut int? a = 10;
int? b = null;
a++;
bool small = b < 5;
Console.WriteLine($"{a} [{a * b}] {small}");
```

```nz fragment error="possibly null"
int? a = 10;
int b = a + 1;
```

A `string?` is not lifted, but `+` with a string operand is concatenation: a `null` operand counts as `""`. So `s + "x"` on a null `s` is `"x"` (a `string`, never `null`), and `s += "x"` on a null `string?` stores `"x"`. Other uses of a `string?` (`-`, `.Length`) still need a check. Objects and structs are not lifted, and an optional one cannot be concatenated yet.

```nz fragment output="[x] [x] [ab]\n"
string? s = null;
mut string? t = null;
t += "x";
string? u = "a";
Console.WriteLine($"[{s + "x"}] [{t}] [{u + "b" + s}]");
```

## The checked unwrap `x!`

`x!` is the value of `x`, an optional of a reference type: a `string?`, a class or interface, a collection, a `Shared<T>` or `Arc<T>` handle, or a function value. Its type is `T`. The check runs where the `!` is written: when `x` is null, `x!` throws `NullReferenceException` with the message `Object reference not set to an instance of an object.`, and nothing after it in the expression runs. A `catch` can take the exception; uncaught, it stops the program with `nz: NullReferenceException: Object reference not set to an instance of an object.` and exit status 1.

- In a chain, each `!` checks the value on its left: `a!.Next!.V` throws at the first null.
- `x!` works where a check cannot narrow: on a property, a static, a field reached through a handle, a `ref` parameter, an element, a call result.
- `x!` is the place `x`: `x!.M()` and `F(in x!)` borrow `x`, and `var y = x!;` or a by-value argument `F(x!)` moves the value out of `x`, so a later use of `x` is a use of a moved value. On a call result, `F()!.M()` uses the temporary, which is dropped at the end of the statement, and `var y = F()!;` takes it over.
- On a local declared `T?` that a test narrowed, `!` checks nothing more.
- On an optional value type (`int?`, a struct, an enum, a tuple), `!` is an error: `.Value` (which throws `InvalidOperationException`) and `??` are the ways to read it.
- On a value that is not optional, `!` does nothing, and the compiler warns: `` `s` is not optional, so `!` does nothing ``.
- `x! = v` is an error: assign `x` itself.

```nz fragment output="7\nObject reference not set to an instance of an object.\n"
List<string?> names = ["Ada", null];
Console.WriteLine(names[0]!.Length + 4);
try {
    Console.WriteLine(names[1]!.Length);
} catch (NullReferenceException e) {
    Console.WriteLine(e.Message);
}
```

~~~nz fragment error="`!` is not available on `int?`"
int? n = 3;
int m = n!;
~~~

~~~nz fragment warning="`s` is not optional, so `!` does nothing" output="2\n"
string s = "hi";
Console.WriteLine(s!.Length);
~~~

## `Value` and `HasValue`

An optional of a value type is a `Nullable<T>`: `int?`, `long?`, `double?`, `bool?`, `char?`, an enum, a struct or a tuple. `HasValue` tells whether it holds a value and `Value` is the value. Both are read-only, and `Value` gives the value for reading, not a variable: a write to a part of it (`p.Value.X = 5`, `p.Value.X++`, `p.Value.X += 2`, passing `p.Value.X` by `ref`) is an error; and so is a call on `p.Value` of a method that changes its receiver, since the change would be lost (NZ1980). A struct that moves is read in place (a class or a list is a reference, so changing the object it refers to changes the optional's own object too); a method that may change such a struct is refused on `Value` for now, since it is not copied. The optional's members hide a struct's own fields of the same names: on `V? v`, where `struct V` has fields `Value` and `HasValue`, `v.Value` is the whole `V` and `v.HasValue` tells whether `v` is null; read the fields as `v.Value.Value` and `v.Value.HasValue`. `Value` of a `null` optional stops the program with `InvalidOperationException: Nullable object must have a value.` A null test or `HasValue` in a condition narrows the variable as `!= null` does, and `Value` is still allowed on it. A `string?` or an optional object is no `Nullable<T>`, so it has neither member; check it with `!= null`.

```nz fragment output="3 True\nFalse\n"
int? q = 3;
int? none = null;
int r = q.Value;
Console.WriteLine($"{r} {q.HasValue}");
Console.WriteLine(none.HasValue);
```

```nz fragment
int? none = null;
Console.WriteLine(none.Value);   // stops the program
```

## Current limits

- **A property with a body, a virtual or interface property, a static and a field reached through a handle are never narrowed** (section [Fields](#fields)). Copy to a local variable first, or read the value with `!`.
- **`ref` parameters are never narrowed either**, because they can alias a field or another `ref` argument that is written in the middle of the block. Use `?.`, `??`, or copy to a local variable first.

```nz error="possibly null"
package main;

void LengthOf(ref string? p) {
    if (p != null) {
        int n = p.Length;
    }
}

void Main(string[] args) {
}
```

```nz
package main;

int LengthOf(ref string? p) {
    string? copy = p;
    if (copy != null) {
        return copy.Length;
    }
    return p?.Length ?? 0;
}

void Main(string[] args) {
}
```
