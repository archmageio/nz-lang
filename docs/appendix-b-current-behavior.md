# Appendix B. Current behavior notes

> NZ is still in development and is not stable. Anything in this documentation can change.

The C backend is young. These are facts about how the compiler behaves today, not settled design; any of them may change.

**`string.Length` counts UTF-8 bytes**, not characters:

```nz output="6\n"
package main;

import std.io.Console;

void Main(string[] args) {
    string s = "héllo";
    Console.WriteLine($"{s.Length}");
}
```

**`foreach` keeps its collection borrowed while the body runs**: the body can read the list it walks, but adding to it, assigning an element or the list, or moving it is an error. Collect the changes and apply them after the loop:

```nz error="while it is borrowed for reading"
package main;

import std.io.Console;
import std.collections.List;

void Main(string[] args) {
    mut List<int> l = new List<int>();
    l.Add(1);
    foreach (int v in l) {
        if (l.Count < 4) {
            l.Add(v + 1);
        }
        Console.Write($"{v} ");
    }
    Console.WriteLine("");
}
```

**A list element can be passed by `ref`**: the borrow holds the whole list for writing while it is used, as a borrow of an array element holds the array, so the list cannot grow under it and no other borrow can write it. The NZ code below swaps an array element with a list element:

```nz output="3 2 1\n"
package main;

import std.io.Console;
import std.collections.List;

void Swap(ref int a, ref int b) {
    int t = a;
    a = b;
    b = t;
}

void Main(string[] args) {
    mut int[] xs = new int[2];
    xs[0] = 1;
    xs[1] = 2;
    mut List<int> ys = new List<int>();
    ys.Add(3);
    Swap(ref xs[0], ref ys[0]);
    Console.WriteLine($"{xs[0]} {xs[1]} {ys[0]}");
}
```

Two elements of one list are two borrows of the list, so they cannot both be passed by `ref` to one call; copy one of them into a variable:

```nz error="for writing twice at a time"
package main;

import std.collections.List;

void Swap(ref int a, ref int b) {
    int t = a;
    a = b;
    b = t;
}

void Main(string[] args) {
    mut List<int> ys = new List<int>();
    ys.Add(3);
    ys.Add(4);
    Swap(ref ys[0], ref ys[1]);
}
```

**A struct in a `List<T>`**: assigning a field, `l[0].X = v`, writes into the list, and so does a `mut` method: `l[0].M()` changes the element where the list keeps it. The same holds for an element of an array or a `Dictionary`, for a field of an element (`l[0].Inner.M()`), for a compound assignment or `++` on a field of an element, and for `x?.M()` on an optional struct. Whether the struct holds a `string` or other owned data makes no difference:

```nz output="6\n"
package main;

import std.io.Console;
import std.collections.List;

struct P {
    public int x;
    public mut void Bump() { x = x + 1; }
}

void Main(string[] args) {
    mut List<P> ps = new List<P>();
    ps.Add(new P());
    ps[0].x = 5;
    ps[0].Bump();
    Console.WriteLine($"{ps[0].x}");
}
```

A `mut` method needs a place it can change. On a value that no variable holds (the result of a call, `new`, a cast, `?:`, the copy that a `get` accessor or an indexer returns, `x.Value` of an optional) the change would be lost, so the call is refused:

```nz error="it changes its object, which is the result of a call, not a variable"
package main;

struct P {
    int x;
    public mut void Bump() { x = x + 1; }
}

P Make() { return new P(); }

void Main(string[] args) {
    Make().Bump();
}
```

A `readonly` field outside the constructors of its type, a `foreach` variable and a pattern variable without `mut` cannot be changed either, so a `mut` method on one of them is refused too. Store the value in a `mut` variable, call the method there, and use that variable.

**Deep recursion stops the program with `nz: stack overflow`** and status 1 on Linux and macOS: the program runs on a thread whose stack has a guard below it, and running into the guard is that stop, after what the program printed is written out. No `catch` takes it. The stack is the stack limit of the process (`ulimit -s`, else 8M) unless the program asks for another size: `StackSize` in `Package.nz` (see [20.3](20-module-system-and-visibility.md)) or `--stack-size` (`nzc build`, `run` and `test`), as bytes or with `K`, `M` or `G`, 64K to 1T. The size is a least size: a system that takes no stack that small gives the program its own least one (128K on arm64 Linux with glibc). A recursion a million calls deep, such as `int Depth(int n) => n == 0 ? 0 : 1 + Depth(n - 1);` called with 1000000, overflows the default 8M in a debug build and runs with `nzc run --stack-size 256M app.nz`.

On Windows the size is the stack size of the executable (16M by default), and an overflow ends the program without the NZ message.

**Nesting limits.** Input nested very deeply is refused with a message, never a crash. The parser stops at 1000 levels of parentheses, of prefix operators and casts, or of types (`expression nested too deeply`); the checker stops at 1200 levels of expression (`code is nested too deeply to check`). The C that the compiler writes has limits too, because clang itself crashes on very deep C, and `nzc check` refuses what would pass them, so a program that checks also builds:

- A number, `bool` or `char` expression that nests deep, such as a chain of a few hundred nested casts, is computed in parts into temporaries; nothing to do.
- Conditional expressions (`c ? a : b`) may be nested at most 500 deep (NZ4907). Compute the inner ones into local variables, or use `if` statements.
- A class may have at most 2000 base classes above it (NZ4900).
- The type arguments of a generic type or function may be at most 16 levels deep and 512 parts in all. A generic type whose fields hold itself with larger type arguments (`class Deep<T> { Deep<List<T>>? Next; }`, NZ4903) and a generic function that calls itself with larger type arguments (`Grow(new List<T>())` inside `Grow<T>`, NZ4904) are refused, as their instances never end; a type written past the limits is refused too (NZ4905).
- A `defer` statement is written again at every exit of its scope (the end, each `return`, `break` and `continue`). A `defer` whose statement holds another `defer` is written once, and every exit jumps to it. A function whose C still passes 4 MiB once a deferred statement is about to be written again is refused by `nzc build` and `nzc run` with a message that says so; move the cleanup into a function or reduce the exits.

**An exception inside `defer` stops the program.** A `throw`, or a call that throws, inside a `defer` statement stops the program with the message of the exception (`nz: MyError: message`, exit code 1), as every other failure inside a `defer` does. A `try` with a `catch` written inside the `defer` statement takes it as usual.

**Arrays that may be absent.** An array has no optional form yet: `x?.Items` of an array member (NZ4906) and an instance such as `Box<int[]>` of a generic type with a field `T? V` (NZ4908) are refused. Test the value for null first, or hold the array in a class or a list.

**A temporary handle lives until the end of its statement.** A `Shared<T>` made inside a statement and not kept is released when the statement ends, not earlier, so a `WeakReference<T>` made from it can still reach the object within the same statement. Keep the handle `TryGetTarget` writes to keep the object alive; after the statement, a weak handle to an object nobody holds gives `null`:

```nz output="True\nTrue\n"
package main;

import std.io.Console;
import std.memory.Shared;
import std.memory.WeakReference;

class Node { int n = 7; }

Shared<Node> Make() { return new Shared<Node>(new Node()); }

void Main(string[] args) {
    new WeakReference<Node>(Make()).TryGetTarget(out Shared<Node>? t);
    Console.WriteLine($"{t != null}");
    var w = new WeakReference<Node>(Make());
    Console.WriteLine($"{!w.TryGetTarget(out Shared<Node>? gone)}");
}
```

**Dropping a deep structure needs only a bounded stack.** Owned and shared structures of any shape (a chain, a list of children, a field of a struct, objects of alternating types, a tree deep on either side) are dropped through a worklist in the runtime, not by recursion, so their depth is limited by memory. Fields drop in declaration order, so the owning fields declared after a chain's link (a field of the object's own type, the next handle of a `Shared<T>` or `Arc<T>` chain, or any other field that leads on) wait until the rest of the chain has dropped. A chain whose link is the last field that owns something leaves nothing waiting. Otherwise, while the worklist is short (a tree, a short chain), each waiting field (an object, collection, handle, string with heap text, or owning part of a struct, tuple or union) takes one worklist entry of 32 bytes. Once the worklist holds 1024 entries, an object's waiting fields are copied instead into one record, and the records of a chain of one type are linked together under a single entry. For a class object the record is a block as large as the object, allocated right after the object is freed, so the allocator can give back that same block and a long chain takes about the memory it held while it drops. For the struct payload of a `Shared<T>` or `Arc<T>` chain the record holds only the waiting fields, since the handle's block stays while a `WeakReference<T>` to it lives. A chain through objects of alternating types keeps one entry and one record per object instead of one entry per field. Records cost one allocation per object: in our measurements dropping such a chain was 13 to 17% slower than pushing entries, and a tree dropped while the worklist was already that long about 20% slower (each node of its left spines makes a record). This holds with `IDisposable` too: what a `Dispose` releases (a class object or a struct with a `Dispose` of its own, also inside what it releases) waits until that `Dispose` returns, so no `Dispose` runs inside another and a chain released link by link from `Dispose` needs a bounded stack whatever its shape (see [1.9](01-basic-null-safety-io.md#19-the-using-keyword)). Deep recursion in your own code still can overflow the stack (see above).

**Not yet** (each of these is refused or missing today, and none is a crash):

- `[Flags]`: an enum value that combines members prints as its number (`Read | Write` is `3`), not as `Read, Write`, and there is no `HasFlag`.
- The constant graph does not read enum members: `const int K = (int)E.A;` is refused with ``E.A is not a constant``. Enum values themselves may use constants.
- `sizeof(nint)` and `sizeof(nuint)`: the size depends on the target, so a constant cannot hold it. `sizeof` of the other eight integer types and of an enum works.
- An existing value lent as an optional or a union, when it holds a `Cell<T>` or a `RefCell<T>` in a field: `F(in a)` with a `Q a` and a parameter `in Q? q` is refused (NZ4631). Declare the variable, field or element with the parameter's type, `Q? a = new Q();`, or let the parameter be `in Q`. A value made in the argument, `F(in new Q())`, is accepted.
- The value of a `?.` chain that is a copy and holds a `Cell<T>`: `k?.M()?.Set(4)`, where `M` returns a borrow of a plain struct with a cell, or the same with a field or property, is refused (NZ4632), since a change through the cell would be lost. Test `k` for null first and use `.`: `if (k != null) k.M().Set(4);`.
- A change to a copy that the library gives: `d.GetOrAdd(1, new S()).Set(3)`, where `Set` changes a `Cell<T>` of the struct `S`, is refused (NZ4633), since the change would be lost. The same holds for `GetValueOrDefault`, `Peek`, `Find`, `FindLast`, `Cell.Get`, and an element of `Values`, `ToArray()` or `FindAll()`. Reading the copy is accepted; since methods are looked up by name here, a method that only reads is refused too when another method of its name changes a cell. Change the stored value in place, `d[1].Set(3);`, or take it out, change it and put it back. The variable of a `foreach` over `Values`, `ToArray()` or `FindAll()` is a copy too, and a change through it is lost without a message.
- Unions as text and with `==`: `$"{p}"` on a union is refused (`not supported yet: a union as text`), and so is `p == q`; format or compare the case it holds after `is` or `switch`. Properties and constants in a union body, and arrays and interfaces as cases, are not supported yet. Patterns: list patterns (`[a, .., z]`), extended property patterns (`{ A.X: 0 }`), property patterns on built-in types and handles, and a user `Deconstruct` are not supported yet. A union is not the payload of a handle: `Shared<Pet>` and `Arc<Pet>` are refused (`` `Shared<Pet>` is not supported; wrap the value in a class ``); put the union in a field of a class and share that class.
- `switch` patterns above the `long` range: on a `ulong` value, a literal pattern above `long.MaxValue` (`9223372036854775808`) is refused, and so is a suffixed literal pattern (`18446744073709551615UL`). A named constant works: `const ulong Big = 18446744073709551615UL;` and then `u switch { Big => ..., _ => ... }`.

Previous: [Appendix A. Standard library reference](appendix-a-standard-library.md#appendix-a-standard-library-reference) · [Contents](README.md)
