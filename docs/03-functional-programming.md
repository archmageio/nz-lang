# 3. Functional programming

> NZ is still in development and is not stable. Anything in this documentation can change.

## 3.1 Functions are first-class and can be higher-order

This section is not written yet, apart from delegates and events below.

Outline:

- Lambdas
- Closures
- Delegates (`Action`, `Func`)
- Events

### Delegates

A `delegate` declaration names a function type: its parameters and its result. It is written at the top level of a file.

```nz output="5 6 10\n"
package main;

import std.io.Console;

delegate int Op(int a, int b);

int Add(int a, int b) => a + b;

int Twice(Op op, int x) => op(x, x) + op.Invoke(1, 1);

void Main(string[] args) {
    Op add = Add;
    Op mul = (a, b) => a * b;
    Console.WriteLine($"{add(2, 3)} {mul(2, 3)} {Twice(mul, 3)}");
}
```

A lambda, a function or a static method named as a value, or `null` for an optional `Op?`, converts to a delegate. For a method of an object write a lambda that calls it, `x => c.F(x)`. A delegate is a type of its own: a `Func<int, int, int>` value does not convert to `Op`, and neither does a value of another delegate with the same parameters. Write a lambda that calls it, `Op g = (a, b) => f(a, b);`.

A delegate value is a function value, so it follows the rules of [Closures borrow or own what they capture](+/Ownership.md#closures-borrow-or-own-what-they-capture): a lambda borrows what it captures unless it is written `move`, a closure that is kept must be a `move` closure, which owns what it captures, and an owned argument is lent to the function.

A `delegate` is called through a shared borrow, so a lambda given to it may only read what it captures. A `mut delegate` is called through a mutable borrow: a lambda given to it may change what it captures, and a variable that holds one is `mut`:

```nz output="3\n"
package main;

import std.io.Console;

mut delegate void Step();

void Run(int n, mut Step s) {
    for (int i = 0; i < n; i++) {
        s();
    }
}

void Main(string[] args) {
    mut int count = 0;
    Run(3, () => count++);
    Console.WriteLine(count);
}
```

A delegate may have type parameters. Each instance, such as `Map<int>` or `Map<string>`, is a function type of its own, and a generic function can take one:

```nz output="8 hi! 10\n"
package main;

import std.io.Console;

delegate T Map<T>(T x);

T Apply<T>(Map<T> f, T x) => f(x);

void Main(string[] args) {
    Map<int> twice = x => x * 2;
    Map<string> shout = s => s + "!";
    Console.WriteLine($"{twice(4)} {shout("hi")} {Apply(twice, 5)}");
}
```

`Map<int>` does not convert to `Map<long>`, as two delegates do not convert to each other. Each type parameter of a delegate must appear in its parameters or its result.

Not supported yet: a parameter with `in`, `ref` or `out` (a function value has no parameter modes; the call says what happens to an argument that moves: `f(x)` moves it, `f(in x)` lends it), a default value or `params`, a constraint (`where`) on a type parameter of a delegate, and a delegate declared inside a type.

### Events

An `event` is a member of a class that holds a list of handlers. It starts empty. Code that sees the event adds a handler with `+=` and removes one with `-=`; only the class that declares the event raises it, by calling it like a function. Raising it calls every handler in the order they were added; raising an empty event does nothing.

```nz output="saved 1\nlog 1\nsaved 2\n"
package main;

import std.io.Console;

delegate void Saved(int version);

class Document {
    public event Saved OnSaved;
    int version = 0;

    public mut void Save() {
        version++;
        OnSaved(version);
    }
}

void Main(string[] args) {
    mut Document doc = new Document();
    Saved log = v => Console.WriteLine($"log {v}");
    doc.OnSaved += v => Console.WriteLine($"saved {v}");
    doc.OnSaved += log;
    doc.Save();
    doc.OnSaved -= log;
    doc.Save();
}
```

The type of an event is a delegate or a function type that returns `void`, such as `Action` or `Action<string>`.

`-=` removes the last added handler that is the same function value: the same code with the same captured values. A copy of a function value is the same value, as `log` above. A lambda written again is a new value, so `doc.OnSaved -= v => ...` removes nothing; a function or a static method named twice is the same value. Removing a handler that is not there does nothing.

Outside its class an event can only be added to and removed from: reading it, assigning it, passing it or raising it is an error.

~~~nz error="can only be raised inside `Document`"
package main;

class Document {
    public event Action OnSaved;
}

void Main(string[] args) {
    Document doc = new Document();
    doc.OnSaved();
}
~~~

A raise is a statement of its own, `OnSaved(version);`, or the whole body of a method, a local function or a lambda that returns nothing: `void Fire() => OnSaved(1);` and `Action fire = () => OnSaved(1);` both raise the event.

A raise reads each argument once, before the first handler runs. An argument that moves, such as a class object or a struct without `[#Copy]`, is lent to every handler, and the caller keeps it.

**Ownership.** An event is a list that its object owns, and a handler is a kept function value: a handler that captures something is a `move` lambda, which holds copies of what it captures and owns the objects it captures. Such an object is dropped once, when its handler is removed with `-=` and no copy of the handler is left, or when the object that holds the event is dropped. Nothing is collected in the background.

```nz output="tick timer\nremoved\ndrop timer\n"
package main;

import std.io.Console;

public class Timer : IDisposable {
    public string Name { get; set; }
    public Timer(string name) { this.Name = name; }
    public void Dispose() { Console.WriteLine("drop " + Name); }
}

class Clock {
    public event Action OnTick;
    public void Tick() { OnTick(); }
}

void Main(string[] args) {
    mut Clock clock = new Clock();
    Timer timer = new Timer("timer");
    Action handler = move () => Console.WriteLine("tick " + timer.Name);
    clock.OnTick += handler;
    clock.Tick();
    clock.OnTick -= handler;
    Console.WriteLine("removed");
}
```

A raise calls each handler through a shared borrow, so the type of an event is a `delegate` or a `Func` or `Action` type, not a `mut delegate`, and a handler cannot change what it captures; it cannot borrow the object that raises it either. To let a handler reach shared state, capture a `Shared<T>` whose object keeps what changes in a `Cell<T>` or `RefCell<T>` (such as a `Shared<Cell<int>>` counter). A handler that throws ends the raise: the exception leaves the raising statement, and the handlers after it are not called.

**Static events.** A `static event` belongs to its class, not to an object: one list of handlers for the whole program, empty when the program starts and dropped when it ends. It is a mutable static, so adding a handler, removing one and raising the event happen inside `unsafe`, as every use of a mutable static does. A raise of a static event reads the handlers one at a time, so a handler that adds or removes handlers does not stop the program; the raise goes on over the list as it is then: a handler added during the raise runs in it, and a handler that removes itself makes the next one be skipped. A static event is raised through its class (`Changed(...)` or `Settings.Changed(...)`), never through an object.

```nz output="changed 1\nchanged 2\n"
package main;

import std.io.Console;

class Settings {
    public static event Action<int> Changed;

    public static void Set(int value) {
        unsafe {
            Changed(value);
        }
    }
}

void Main(string[] args) {
    unsafe {
        Settings.Changed += v => Console.WriteLine($"changed {v}");
    }
    Settings.Set(1);
    Settings.Set(2);
}
```

A static event in a generic class is not supported yet, as no static member of a generic type is.

Not supported yet: `add` and `remove` accessors, an event in an interface, and a virtual or abstract event.

## 3.2 Main function

This section is not written yet.

Outline:

- The forms of `Main`
- The exit code

## 3.3 Pure functions

This section is not written yet.

## 3.4 Recursion

This section is not written yet.

Outline:

- Recursive functions
- Recursion depth and the stack

## 3.5 Immutable variables in functions

This section is not written yet.

Outline:

- `in` parameters
- Local constants
- `readonly` fields

## 3.6 Functions with and without a return value

Functions are declared: **the return type goes in front of the name**, and `void` stands for "returns nothing" (it is only valid as a return type). The entry point of a program is `void Main(string[] args)`.

```nz output="Hello, NZ\n3\n"
package main;

import std.io.Console;

int Add(int a, int b) {
    return a + b;
}

void Greet(string name) {
    Console.WriteLine($"Hello, {name}");
}

void Main(string[] args) {
    Greet("NZ");
    Console.WriteLine($"{Add(1, 2)}");
}
```

A non-void function must return a value on **every path**:

```nz error="not all code paths return"
package main;

int Positive(bool b) {
    if (b) {
        return 1;
    }
}

void Main(string[] args) { }
```

## 3.7 Function parameters



### `ref` parameters

**`ref` parameters** are used when a function writes to the caller's variable. The argument must be a variable of exactly the same type:

```nz output="x = 2, y = 1\n"
package main;

import std.io.Console;

void Swap(ref int a, ref int b) {
    var tmp = a;
    a = b;
    b = tmp;
}

void Main(string[] args) {
    mut int x = 1;
    mut int y = 2;
    Swap(ref x, ref y);
    Console.WriteLine($"x = {x}, y = {y}");
}
```

### Default parameter values

**Default values.** A parameter can have a default value; a call may leave it out. A default is a constant expression (see [1.8 Constants](01-basic.md#constants); `string` constants and the constants of the declaring type count), `null` for an optional parameter, `default`/`default(T)` where the type has a default, or a `float`, `double` or `char` literal (with a sign or casts: `-0.5`, `2F`, `'x'`, `(char)120`). Every parameter after one with a default needs a default too. A `ref`, `this` or `params` parameter has none; an `in` parameter may have one (the caller stores it in a temporary and passes its address). A default is stored with the function, so a call from another package uses the declaring package's constants.

### Named arguments

**Named arguments.** An argument can name its parameter: `Sub(b: 1, a: 5)`. Positional arguments come first; a name may not repeat, nor name a parameter already given by position; every parameter without a default must receive a value.

```nz output="6 4 a, z a, c 1.5 x\n"
package main;

import std.io.Console;

const int Step = 1;

int Sub(int a, int b = Step) {
    return a - b;
}

string Join(string a, string sep = ", ", string b = "z") {
    return a + sep + b;
}

string Show(double x = 1.5, char c = 'x') {
    return $"{x} {c}";
}

void Main(string[] args) {
    Console.WriteLine($"{Sub(7)} {Sub(b: 1, a: 5)} {Join("a")} {Join("a", b: "c")} {Show()}");
}
```

Arguments are evaluated **in the order they are written**, whatever parameters they bind to; moves and borrows follow the same order:

```nz output="ba 4\n"
package main;

import std.io.Console;

int Log(string s, int v) {
    Console.Write(s);
    return v;
}

int Sub(int a, int b) {
    return a - b;
}

void Main(string[] args) {
    Console.WriteLine($" {Sub(b: Log("b", 1), a: Log("a", 5))}");
}
```

```nz error="positional argument after a named argument"
package main;

int Sub(int a, int b) {
    return a - b;
}

void Main(string[] args) {
    int x = Sub(b: 1, 2);
}
```

A named argument in its own position followed by positional ones (`Sub(a: 1, 2)`) is refused too: every positional argument comes before the first named one.

Named arguments on built-in members (`Console.WriteLine(value: x)`, `List.Add`) and on `Abort` and `Assert` are not supported yet. On `new` they name the parameters of the constructor, as on a call.

### `params`

The last parameter can be `params Span<T>` or `params T[]`. A call then passes either one array, span or collection expression for it, or any number of values of type `T`, which are put in a new array. One array or span for a `params Span<T>` is lent for writing, so it takes `ref`:

```nz output="0 6 9 2\n2 0\n"
package main;
import std.io.Console;

int Sum(params Span<int> xs) {
    mut int t = 0;
    foreach (int x in xs) {
        t += x;
    }
    return t;
}

int Count(params string[] words) {
    return words.Length;
}

void Main(string[] args) {
    mut int[] a = [1, 1];
    Console.WriteLine($"{Sum()} {Sum(1, 2, 3)} {Sum([4, 5])} {Sum(ref a)}");
    Console.WriteLine($"{Count("x", "y")} {Count()}");
}
```

The values are moved into the new array (or counted, for strings and handles). For a `params Span<T>` the array is a temporary, freed with its elements at the end of the statement; a `params T[]` array is given to the function, as any array passed by value. `params` on any other parameter, or on a type that is not a span or an array, is an error.

## 3.8 Main function parameters

This section is not written yet.

Outline:

- `string[] args`
- Passing arguments with `nzc run`

## 3.9 Short expression bodies

A function or method whose body is one `return` can be written `=> expression;`.

```nz output="16 0 8 4 X Green 0 0 True\n"
package main;

import std.io.Console;

enum Color { Red, Green }

class P {
    public int X { get; set; }
    public int Twice() => X * 2;
}

int Square(int n) => n * n;

void Main(string[] args) {
    P p = new P();
    int zero = default;
    long big = default(long);
    string? s = default;
    Console.WriteLine($"{Square(4)} {p.Twice()} {sizeof(long)} {sizeof(Color)} {nameof(p.X)} {nameof(Color.Green)} {zero} {big} {s == null}");
}
```

## 3.10 Higher-order functions

A function can take a function value (`Func<...>`, `Action<...>`, `Predicate<T>`, `Comparison<T>` or `Converter<TInput, TOutput>`) and a lambda or a function name can be passed for it. The collections take them too: `List<T>` has `Sort(Comparison<T>)`, `ForEach`, `Find`, `FindLast`, `FindIndex`, `FindLastIndex`, `FindAll`, `Exists`, `TrueForAll`, `RemoveAll` and `ConvertAll`, `HashSet<T>` has `RemoveWhere`, and `Array` has the same searching, ordering and converting members as static methods (`Array.Sort(ref a, cmp)`, `Array.Find(a, p)`).

```nz output="25 4 3,1,2 2 c-b-a-\n"
package main;

import std.io.Console;
import std.collections.List;
import std.collections.Array;

void Main(string[] args) {
    mut List<int> xs = [3, 1, 2, 4];
    mut int total = 0;
    xs.ForEach(x => total += x * x);
    int evens = xs.RemoveAll(x => x % 2 == 0);
    xs.Sort((a, b) => b - a);
    List<string> names = ["a", "b", "c"];
    mut string[] words = Array.ConvertAll(names.ToArray(), s => s + "-");
    Array.Sort(ref words, (a, b) => string.CompareOrdinal(b, a));
    Console.WriteLine($"{total - 5} {evens + 2} {xs[0]},{xs[1]},{xs.Count} {xs.FindIndex(x => x == 1) + 1} {words[0]}{words[1]}{words[2]}");
}
```

A library member calls the function during the call and keeps nothing, so the lambda may change the variables around it (`total` above). The list the member works on is lent for the call: a lambda cannot change the same list (`xs.ForEach(x => xs.Add(x))` is an error); reading it is fine, and for a list inside a `RefCell<T>` (also one a `Shared<T>` holds) a change made through `BorrowMut()` during the call stops the program with `nz: RefCell changed while it is borrowed` (a read is allowed). A function is lent each element: an owned element (a class object) can be read, not kept or moved. `Find`, `FindLast` and `FindAll` give copies of elements, so they are available for elements that are copied (numbers, `bool`, `char`, enums, structs of them, `string`, and for `FindAll` also optionals such as `string?`); for owned elements use `FindIndex` and the indexer, or `Exists`. `Find` and `FindLast` give a `T?`, which is `null` when no element matches (`int? hit = numbers.Find(n => n > 9);`). On elements that are optional themselves they are refused (NZ2647), since null would have two meanings: use `FindIndex` or `Exists`. The order of elements that compare equal after a `Sort` with a comparison is not specified.

```nz output="fig none\n"
package main;

import std.io.Console;
import std.collections.List;

void Main(string[] args) {
    List<string> names = ["apple", "fig", "banana"];
    string? brief = names.Find(n => n.Length < 4);
    string? lengthy = names.Find(n => n.Length > 9);
    Console.WriteLine($"{brief ?? "none"} {lengthy ?? "none"}");
}
```

## 3.11 Method references

This section is not written yet.

Outline:

- Method groups as delegates

## 3.12 Local functions

A function can be declared inside a block. It is written like any other function, the return type first, and it is visible only in that block. It can be called before or after its declaration, and it can read the variables around it.

```nz output="26\n120\n"
package main;

import std.io.Console;

int Total(int n) {
    int bonus = 10;

    int sum = Add(n);

    int Add(int x) {
        return x + bonus;
    }

    return sum + Add(1);
}

int Fact(int n) {
    int Fact(int k) {
        if (k <= 1) {
            return 1;
        }
        return k * Fact(k - 1);
    }
    return Fact(n);
}

void Main(string[] args) {
    Console.WriteLine($"{Total(5)}");
    Console.WriteLine($"{Fact(5)}");
}
```

`add` is called before its declaration, reads `bonus`, and `fact` calls itself. The rules:

- **Where.** A local function is a statement directly inside a braced block: a function body, the body of an `if` or a loop, a plain block, a `defer` block. It cannot be the unbraced body of an `if`, `else`, `while`, `for`, `foreach` or `using`, a `for` initializer, or follow `defer`:

```nz fragment error="a local function must be declared directly inside a block"
if (args.Length == 0) int G() { return 1; }
```

- **Visible only in its block.** The name is known from the start of the block to its end, and nowhere else:

```nz fragment error="unknown name"
{
    int G() { return 8; }
    Console.WriteLine($"{g()}");
}
int h = G();
```

- **What it can read.** The variables declared before it, in its own block or an enclosing one: locals, parameters, loop variables and `is` bindings. A variable or constant of the block declared later cannot be used inside the function (``cannot use local `x` before it is declared``, the block-scope rule of [Variables](01-basic.md#variables)). In a method it can also read the fields and properties of the object and call methods that do not change it. A local function that calls another local function reads what that one reads, too.
- **Calls before the declaration.** A function that reads no variable can be called anywhere in its block. One that does can be called only where every variable it reads is already declared; the same holds for a call from inside another local function:

```nz fragment error="which is not declared at this point"
int r = Early();
int x = 1;
int Early() { return x; }
```

- **Read-only.** A local function only reads what it captures. It cannot assign a captured variable (also with `++` or `+=`), pass it by `ref`, move it, write a field or element of it, or call a method on it that changes it. The same holds for `this` in a method:

~~~nz error="cannot assign to `count`: local function `Bump` captures it"
package main;

void Main(string[] args) {
    int count = 0;
    void Bump() {
        count = count + 1;
    }
    Bump();
}
~~~

  To change a variable, give the function a `ref` parameter and pass the variable at the call (as with any function, `ref` is written at the call too):

```nz output="2 1\n7\n"
package main;

import std.io.Console;

void Swap(ref int a, ref int b) {
    int t = a;
    a = b;
    b = t;
}

void Main(string[] args) {
    mut int x = 1;
    mut int y = 2;
    void SwapThem(ref int p, ref int q) {
        Swap(ref p, ref q);
    }
    SwapThem(ref x, ref y);
    Console.WriteLine($"{x} {y}");
    void AddTo(ref int total, int amount) {
        total = total + amount;
    }
    AddTo(ref x, 5);
    Console.WriteLine($"{x}");
}
```

  Assigning a variable **outside** the local function is fine; each call reads the value the variable has at that call:

```nz fragment output="5\n"
mut int x = 1;
int F() { return x; }
x = 5;
Console.WriteLine($"{F()}");
```

- **Optionals are not narrowed inside.** The body is checked once, so a captured `T?` is not known to be non-null in it, even when every call is inside an `if (x != null)`. Test it inside the function. A call does not undo the caller's own checks, except through a `ref` parameter ([Null Safety](+/Null-Safety.md)):

```nz fragment error="possibly null"
string? s = null;
if (s != null) {
    int F() { return s.Length; }
    int n = F();
}
```

- **In a method.** The function may read fields and call methods that leave the object as it is; writing a field, or calling a method that changes the object, is the same error as for a captured variable:

```nz output="12\n"
package main;

import std.io.Console;

class Counter {
    int step = 2;
    int value = 10;

    public int Next() {
        int Plus() {
            return value + step;
        }
        return Plus();
    }
}

void Main(string[] args) {
    Counter c = new Counter();
    Console.WriteLine($"{c.Next()}");
}
```

~~~nz error="cannot assign to field `value` inside local function `Bump`"
package main;

class Counter {
    int value = 10;

    void Grow() {
        void Bump() {
            value = value + 1;
        }
        Bump();
    }
}

void Main(string[] args) { }
~~~

- **Names.** A local function is named in PascalCase, as every function is. It is visible only in its block and takes no `public` or `private`. A name that starts with a lowercase letter is refused:

```nz error="must start with an uppercase letter"
package main;

void Main(string[] args) {
    int helper(int x) {
        return x;
    }
    int r = helper(1);
}
```

  Inside its block a local function hides a top-level function, a method or a built-in of the same name. It cannot reuse the name of a visible variable or of another local function, in either order, and its parameters cannot reuse the name of a variable of the enclosing function:

```nz output="-3\n"
package main;

import std.io.Console;

int Abs(int v) { return 100; }

void Main(string[] args) {
    int Abs(int v) { return v; }
    Console.WriteLine($"{Abs(-3)}");
}
```

```nz fragment error="already declared"
int Next() { return 1; }
int Next() { return 2; }
```

- **Jumps.** `return` leaves the local function and has its own result type. `break` and `continue` cannot reach a loop of the enclosing function:

~~~nz fragment error="`break` is only valid inside a loop"
while (true) {
    int F() {
        break;
        return 1;
    }
    int r = F();
}
~~~

- **A value.** A local function can be used where a function value is expected: `Func<int> g = f;`, or `var g = f;` (the natural type of a function named alone). A local function that captures variables works on them while it is only passed to a call that does not keep it.

```nz output="1 1\n"
package main;

import std.io.Console;

void Main(string[] args) {
    int F() { return 1; }
    Func<int> g = F;
    var h = F;
    Console.WriteLine($"{g()} {h()}");
}
```

- **Not supported yet.** A generic local function (`int f<T>(T x) { ... }`) is reported as "not supported yet". A local function that captures variables and is kept as a value (stored or returned) is refused too (write a `move` lambda instead); see [Closures borrow or own what they capture](+/Ownership.md#closures-borrow-or-own-what-they-capture). The type parameters of the enclosing function or class can be used inside a local function.

Previous: [2. Programming paradigms](02-programming-paradigms.md#2-programming-paradigms) · [Contents](README.md) · Next: [4. Struct](04-struct.md#4-struct)
