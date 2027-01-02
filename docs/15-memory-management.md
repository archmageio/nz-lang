# 15. Memory management

> NZ is still in development and is not stable. Anything in this documentation can change.

The guides [Ownership](+/Ownership.md) and [Memory Model](+/Memory-Model.md) are the full reference for this chapter.

## 15.1 Memory by ownership

NZ uses two memory tiers layered on top of one shared core, not global modes:

| Tier | Form | Used for |
|---|---|---|
| 1. Ownership | ownership and borrowing | most values |
| 2. ARC | `Arc<T>`, `Shared<T>`, `WeakReference<T>`, `Cell<T>`, `RefCell<T>` | shared structures, graphs |

The explanation and the design reasons are in [Memory Model](+/Memory-Model.md).

## 15.2 How memory is managed: stack, heap, deterministic drop, drop order

The rules are in [Ownership: Freed at scope exit](+/Ownership.md#freed-at-scope-exit) and [The order inside one drop](+/Ownership.md#the-order-inside-one-drop).

- **Freed at scope exit.** Owned objects are freed when the owner leaves scope, is replaced or is moved into a consuming call; `defer`s and drops of a scope run in one reverse registration order. Inside one drop the object is freed first, then its fields in declaration order, each completely before the next (see [Ownership: The order inside one drop](+/Ownership.md#the-order-inside-one-drop)). Strings are reference-counted: every holder keeps a count and the last one frees the bytes (see [Ownership: Strings](+/Ownership.md#strings)).

Outline:

- The stack and the heap
- Deterministic drop
- Drop order

## 15.3 Ownership and moves

The core tier of the memory model is checked by the compiler. The full description, with every rule and error, is in [Ownership](+/Ownership.md). In short:

- **One owner.** A class object, list or array has one owner. Assigning it or passing it without a modifier **moves** it, and using the old variable is an error:

```nz error="moved"
package main;

class Box {
    int n;
}

void Take(Box b) { }

void Main(string[] args) {
    var b = new Box();
    Take(b);
    Take(b);
}
```

- **A field can be moved out of a variable the function owns**; the rest of the variable stays usable (see [Ownership: Moving out of a field](+/Ownership.md#moving-out-of-a-field)). It cannot be moved out of an `in` parameter or of an object with a `Dispose`. **Moving out of a list element is an error**: the list keeps owning it. `var t = l[i];` of a class element is a read-only alias of the element that ends when the collection may change (see Ownership, "Reading an element through an alias").

- **A union moves as a whole.** A union written `[#Copy]`, whose cases must all copy as plain data, is copied; any other moves. Dropping it drops the case it holds. A `switch` or `is` borrows the union it tests, and a binding (`Cat c`) borrows the case for reading (`ref Cat c` for writing). A plain `is` over a local that is not used again gives the case away, so it can be moved (`if (p is Cat c) { cats.Add(c); }`); a `switch` only lends it.
- **Generics are checked once**, with `T` as an owned type. A generic function that takes an element out of `List<T>` is refused even if only `int` uses it.
- Forms the checker cannot prove safe are refused with `not supported yet:` and a way to rewrite them. The words are a marker: they mean a gap in the compiler, not a rule of the language, and `nzc check --format json` reports such a diagnostic with `"kind": "not_supported_yet"` (see [Compiler](+/Compiler.md#diagnostics-for-tools)).

## 15.4 Borrowing (`in`, `ref`, loans, aliases)

The rules are in [Ownership: Borrowing](+/Ownership.md#borrowing-in-and-ref) and [One writer or many readers](+/Ownership.md#one-writer-or-many-readers).

- **A borrow lasts until its last use.** `in` lends for reading, `ref` lends for writing. The compiler checks each function on its own, along every path through it: while a borrow is in use, what it borrows cannot be changed, moved or dropped (and, for a borrow for writing, not used in any other way). The borrow of an argument ends when the call returns; a pattern variable, an alias of an element and the loop of a `foreach` borrow until their last use. An `in` parameter is a read-only reference, also for value types: a change to the caller's storage during the call (by an `unsafe` callee writing a static, or through another handle to a shared object) is seen through it, except through an `in string`, which keeps the value the call started with (see [Ownership: Strings](+/Ownership.md#strings)). One `ref` (or moved) argument cannot share storage with another argument of the same call, and a `foreach` borrows the collection it walks.
- **Writing takes a word.** A plain `foreach` variable only reads its element, and `foreach (ref var x in xs)` lends it for writing ([Ownership](+/Ownership.md#foreach-borrows-its-collection)). A `var` that keeps a borrow a function returns only reads through it, and `ref var x = ref F(ref a);` writes ([Ownership](+/Ownership.md#borrows-where-values-go)). A pattern variable only reads what it matched, and `p is ref Cat c` lends it for writing ([Ownership](+/Ownership.md#what-a-pattern-variable-may-do)).
- **Local functions borrow what they read.** A local function reads the variables around it as a read-only borrow that lasts for each call; it cannot move, assign or lend them by `ref`, and each call counts as a read of every variable it reads ([Ownership](+/Ownership.md)).

Outline:

- `in` and `ref`
- Loans
- Aliases

## 15.5 Reference counting (`Shared<T>`, `Arc<T>`, `WeakReference<T>`)

The full rules are in [Ownership: Shared objects](+/Ownership.md#shared-objects).

Tier 2 lives in `std.memory`:
- `Shared<T>` shares an object on one thread;
- `Arc<T>` shares a read-only object, with atomic counts;
- `Mutex<T>` and `RwLock<T>` (in `std.threading`) own a value that threads change one at a time, reached through a guard that unlocks when it is dropped; an `Arc<Mutex<T>>` shares one between threads (see [7.3](07-concurrency-and-parallel-programming.md#73-race-conditions));
- `WeakReference<T>` reaches a `Shared<T>` object without keeping it alive;
- `Cell<T>` and `RefCell<T>` let a value change through a read-only path (an `in` parameter, a getter, the object of a handle): `Cell<T>` copies plain data in and out, `RefCell<T>` lends its value with `Borrow()` and `BorrowMut()` and checks those borrows when the program runs.

`new Shared<T>(v)` moves `v` in, and copying a handle shares the object and counts it. A handle's members, indexer and `foreach` reach the payload for reading only: nothing of the object changes through a handle (error NZ2872). A part that changes sits in a `Cell<T>` or a `RefCell<T>`, or the whole object sits in one (`Shared<RefCell<T>>`, changed through `BorrowMut()`), and a conflict between borrows of a `RefCell<T>` stops the program when it runs. `w.TryGetTarget(out Shared<T>? s)` says whether the object is alive and puts a handle to it in `s`, and `Shared.StrongCount(s)` reads the count. A `mut` method or a setter called through `BorrowMut()` needs no `mut` on the variable that holds the handle. Cycles of strong handles leak visibly (live count, `nzc test`); a `WeakReference<T>` back edge breaks them. See [Ownership: Changing a value through a read-only path](+/Ownership.md#changing-a-value-through-a-read-only-path-cellt-and-refcellt). The rules, with examples, are in [Ownership: Shared objects](+/Ownership.md#shared-objects), and `examples/graph.nz` is a whole program.

## 15.6 Unsafe memory

Pointer types are in [1.1.4 Pointer](01-basic.md#114-pointer), mutable statics in [5.16 Static](05-object-oriented-programming.md#516-static), and calling C in [23.1 C interop](23-serialization-and-interoperability.md#231-c-interop).

Inside `unsafe`, NZ has systems features: pointers, `&`, `fixed`, `stackalloc`, manual memory, C layouts, calls into C and functions C can call. Everything else stays checked inside `unsafe`: types, definite assignment, null safety, integer overflow, array and list indexes, and the ownership of managed values (classes, strings, arrays, lists, owned structs). What `unsafe` turns on is listed in [Ownership](+/Ownership.md#pointers-and-fixed), with why managed values stay sound.

### Taking an address

`&` takes the address of a local, a value parameter, a field of a struct local, or a mutable static. A field of a class object, an array element and a `ref` or `in` parameter live in storage an owner can free, so their address is taken with `fixed`:

```nz output="6 9\n"
package main;

import std.io.Console;

struct Point {
    public int x;
    public int y;
}

void Main(string[] args) {
    int[] values = new int[3];
    int sum = 0;
    unsafe {
        fixed (int* p = values) {
            for (int i = 0; i < 3; i++) {
                p[i] = i + 1;
            }
        }
        Point pt = new Point();
        Point* q = &pt;
        q->y = 9;
        int* s = &sum;
        *s = values[0] + values[1] + values[2];
        Console.WriteLine($"{sum} {pt.y}");
    }
}
```

`fixed (int* p = arr)` points at the first element, `fixed (int* p = &obj.X)` at a field, and `fixed (byte* p = "abc"u8)` at a UTF-8 literal. The variable is a pointer, and an expression that is already a pointer is not fixed again. For the block, the root object is **frozen**: moving it, assigning it, dropping it, passing it by `ref`, or calling a method that may replace what is fixed are errors, while reading and writing its fields stays allowed. The `fixed` pointer itself cannot be changed. Two limits: a second `Shared<T>` or `Arc<T>` handle to the same object is not frozen, and `fixed` on a `string` is not supported yet (NZ strings are UTF-8).

`&` of a captured local is refused only inside the local function that captures it; the enclosing function may take it, which is sound because captures are addresses of stack storage that never moves. And `&` takes a mutable static directly.

### `stackalloc`

`byte* buf = stackalloc byte[64];` and `byte* s = stackalloc byte[] { 104, 105, 0 };` allocate on the stack. The buffer lives until the function returns, also when it is allocated in an inner block, and it is zeroed. The length must be a constant, and a `stackalloc` stands only as the initializer of a pointer local. Inside a loop each pass takes new stack, so the compiler warns:

~~~nz warning="`stackalloc` in a loop"
package main;

void Main(string[] args) {
    unsafe {
        for (int i = 0; i < 3; i++) {
            byte* p = stackalloc byte[16];
            p[0] = 1;
        }
    }
}
~~~

A buffer too large for the stack ends the program with a crash, with no `nz:` message.

### Manual memory: `NativeMemory`

`import std.interop.NativeMemory;` gives six functions, inside `unsafe`: `Alloc(nuint size)`, `AllocZeroed(nuint count, nuint size)`, `Realloc(void* p, nuint size)`, `Free(void* p)`, `Copy(void* source, void* destination, nuint size)` and `Clear(void* p, nuint size)`. Out of memory stops the program with `nz: out of memory`. The runtime counts the blocks: `NZ_ALLOC_REPORT=1` prints `nz: live native blocks = N` before the owned-objects line, and `nzc test` fails a test that leaves a block, with both counts when it leaks both.

```nz output="104 105 30\n"
package main;

import std.io.Console;
import std.interop.NativeMemory;

void Main(string[] args) {
    unsafe {
        byte* text = stackalloc byte[] { 104, 105, 0 };
        long* numbers = (long*)NativeMemory.Alloc((nuint)(sizeof(long) * 3));
        for (int i = 0; i < 3; i++) {
            numbers[i] = (i + 1) * 5;
        }
        long total = numbers[0] + numbers[1] + numbers[2];
        NativeMemory.Free(numbers);
        Console.WriteLine($"{text[0]} {text[1]} {total}");
    }
}
```

### Volatile access: `Volatile`

Memory that something outside the program's code reads or changes (a device register mapped into memory, a page shared with another process) is read with `Volatile.Read(p)` and written with `Volatile.Write(p, value)`, from `std.interop`, inside `unsafe`. Each call is one load or one store, made where it is written: the compiler neither merges it with another nor leaves it out. The type pointed at stays an ordinary type, so the accesses that must happen are the ones written as calls ([Syntax Declarations 16.9](%2B/Syntax-Declarations.md#169-volatile)).

### The `unsafe` keyword

- **`unsafe`** is valid on functions, methods, classes and structs. It allows the use of mutable statics and the systems features of [15.6](#156-unsafe-memory) (pointers, `stackalloc`, `NativeMemory`, calls into C): the ownership and borrowing rules are not suspended inside it.
- **Calling an `unsafe` function needs `unsafe`.** A call of an `unsafe` function or method, or of any method of an `unsafe` class or struct, is written inside an `unsafe` block or inside a function, method or type marked `unsafe`: ``calling unsafe function `Bump` needs an unsafe context; wrap the call in `unsafe { }` ``. So is `new T()` when a field initializer of an `unsafe` type `T` is not a constant expression (it calls something, creates an object with `new`, or writes or reads a static). The rule is lexical: a function that is not `unsafe` stays safe, whoever calls it, and the need does not spread to its callers.
- **The `unsafe` block is the vouch point.** The programmer who writes `unsafe { }` vouches for what is inside it, wherever the block appears. The checker sees one function at a time, so a safe function that contains an `unsafe` block which assigns a static is as dangerous to a caller lending it that static (by `in`, `ref` or as a receiver) as an `unsafe` function is: the lent value is freed under the caller. Writing the block is taking on that responsibility.

## 15.7 Memory problems and how NZ prevents them

This section is not written yet.

Outline:

- Leaks
- Double free
- Use after free
- Cycles

## 15.8 Detecting leaks: sanitizer and trace modes

This section is not written yet.

Outline:

- The leak rule of `nzc test`
- `Diag.LiveObjects()`
- Sanitizers

## 15.9 Memory layout and limits

This section is not written yet.

Outline:

- Layout of classes, structs and unions
- Stack size
- Limits

## 15.10 How NZ frees memory

This section is not written yet.

Outline:

- When an owned value is freed
- What runs when a value is dropped

## 15.11 Tables and ids (`Table<T>`, `Id<T>`)

Objects that point at each other (the nodes of a graph, the entities of a game, rows that refer to other rows) cannot own each other, since each object has one owner. Put them all in one `Table<T>`, which owns every value, and let them refer to each other by `Id<T>`. This is the pattern of an entity component system. Both types are in `std.collections`.

- **The table owns its values.** `Id<T> Add(T value)` moves the value in and gives its id. The table drops every value it still holds when it is dropped, each exactly once.
- **An id is plain data.** `Id<T>` is a slot number and a generation. It copies like an `int`, compares with `==` and `!=` (an `Id<T>?` too), prints as `Id(slot, generation)`, and can be stored in fields, lists and other objects. It owns nothing, so a cycle of ids is no leak. `default(Id<T>)` is `Id(0, 0)`, which never refers to an element.
- **`table[id]` is the element in place**: it is read, written (`table[id] = v` drops the old value) and lent as a list element is. `T Remove(Id<T> id)` moves the value out to the caller. `bool Contains(Id<T> id)` and `int Count` look without changing anything.
- **A stale id throws.** After `Remove`, the slot is used again by a later `Add` with the next generation, so the old id no longer matches it. `table[id]`, an assignment through it and `Remove` with an id that refers to no live element throw `InvalidOperationException`; `Contains` gives `false`.
- **`foreach`** over a table visits the values in slot order. As for every collection, the loop variable only reads and the table cannot change during the loop. `table.Ids` is a new list of the ids of the values, so a loop over it may change `table[id]`, and add and remove elements.
- An `Id<A>` is not an `Id<B>`: using an id on a table of another element type is a type error. An id of one table used on another table of the same element type is not detected; it may name an element there.

A graph whose nodes point at each other, a cycle included:

```nz output="a: b c\nb: c\nc: a\nafter removing b\na: (removed) c\nc: a\n"
package main;
import std.io.Console;
import std.collections.List;
import std.collections.Table;
import std.collections.Id;

public class Node {
    public string Name { get; set; }
    public List<Id<Node>> Edges { get; set; } = new List<Id<Node>>();
    public Node(string name) { this.Name = name; }
}

void Print(in Table<Node> graph) {
    foreach (Id<Node> id in graph.Ids) {
        mut string line = graph[id].Name + ":";
        foreach (Id<Node> to in graph[id].Edges) {
            line += graph.Contains(to) ? " " + graph[to].Name : " (removed)";
        }
        Console.WriteLine(line);
    }
}

void Main(string[] args) {
    mut var graph = new Table<Node>();
    Id<Node> a = graph.Add(new Node("a"));
    Id<Node> b = graph.Add(new Node("b"));
    Id<Node> c = graph.Add(new Node("c"));
    graph[a].Edges.Add(b);
    graph[a].Edges.Add(c);
    graph[b].Edges.Add(c);
    graph[c].Edges.Add(a);
    Print(in graph);
    graph.Remove(b);
    Console.WriteLine("after removing b");
    Print(in graph);
}
```

A removed slot is used again, and the old id is stale:

```nz output="Id(0, 1) Id(0, 2) False\nId(0, 1) does not refer to a live element of the table.\n"
package main;
import std.io.Console;
import std.collections.Table;
import std.collections.Id;

void Main(string[] args) {
    mut var names = new Table<string>();
    Id<string> first = names.Add("first");
    names.Remove(first);
    Id<string> second = names.Add("second");
    Console.WriteLine($"{first} {second} {names.Contains(first)}");
    try {
        Console.WriteLine(names[first]);
    } catch (InvalidOperationException e) {
        Console.WriteLine(e.Message);
    }
}
```

Without a `catch`, the program stops with `nz: InvalidOperationException: Id(0, 1) does not refer to a live element of the table.`

`Add` moves its value, as every call that keeps a value does:

~~~nz error="use of moved value `n`"
package main;
import std.io.Console;
import std.collections.Table;

public class Node {
    public string Name { get; set; } = "n";
}

void Main(string[] args) {
    mut var nodes = new Table<Node>();
    var n = new Node();
    nodes.Add(n);
    Console.WriteLine(n.Name);
}
~~~

An element read into a variable is an alias of the element, as for a list: a borrow of the element for reading, so the table cannot change while the alias is still used:

```nz error="while it is borrowed for reading"
package main;
import std.io.Console;
import std.collections.Table;

public class Node {
    public string Name { get; set; } = "n";
}

void Main(string[] args) {
    mut var nodes = new Table<Node>();
    var id = nodes.Add(new Node());
    var node = nodes[id];
    nodes.Remove(id);
    Console.WriteLine(node.Name);
}
```

An id of one element type does not fit a table of another:

~~~nz error="index must be `Id<B>`, found `Id<A>`"
package main;
import std.collections.Table;
import std.collections.Id;

public class A { }
public class B { }

void Main(string[] args) {
    var tableA = new Table<A>();
    var tableB = new Table<B>();
    Id<A> a = tableA.Add(new A());
    B b = tableB[a];
}
~~~

**Names.** `Table` and `Id` are imported like the other collections (`import std.collections.Table;`). A program may declare its own `Id` (a class, a struct or a generic function): without an import of `std.collections.Id`, the name is the program's, and the ids that `Add` gives keep the library type. Imported with `std.collections.*`, the library names rank below the program's own, so the program's `Id` still wins. Importing `std.collections.Id` by name beside a declaration of `Id` in the same package is an error at the import.

Not supported yet: `?[` on a table (check it for `null` and index it), an `Id<T>` as a `Dictionary` key or a `HashSet` element, and a `Table<T>` of strings inside an `Arc<T>`.

## 15.12 Boxes (`Box<T>`)

A `Box<T>` is one value on the heap with one owner. Use it for a struct that holds itself (a tree, a chain of nodes, an expression) and for a large struct that should move as one pointer instead of being copied. `Box` is in `std.core`, so it needs no import; a program that declares its own `Box` uses its own.

- **Made with `new`.** `new Box<T>(value)` moves the value into the box. `new Box<T>(new T(...))` and `new Box<T>(new T { ... })` of a struct build the struct in the box's memory, as `new` builds a class object in its own: the struct never passes through the stack.
- **`.value` is the value in place.** It is a public field of the box, the one public class field besides the `value` of a lock guard. It is read (a value that copies is copied out), written (`b.value = v` drops the old value first), lent with `in` or `ref`, and its members are reached through it: `b.value.x = 5`. A value that moves (a class, a collection, a struct without `[#Copy]`) does not move out of its box: lend it, or move the whole box.
- **One owner.** A box moves as one pointer when it is assigned, passed or returned. It is dropped with its owner: its value is dropped (the value's `Dispose` runs, then its fields drop), then the box's memory is freed. `Box<T>?` holds a box or `null`.
- **Copies.** A type that uses `[#Clone]` and holds a box clones the box with its value, and `b.Clone()` copies a box whose value can be cloned.
- `T` can be a struct, a class, a union or any plain type, and boxes go into lists, tables and other collections like any owned value.

A tree whose nodes hold their children in boxes:

```nz output="15 3\n33 3\n"
package main;
import std.io.Console;

struct Tree {
    public int v;
    public Box<Tree>? left;
    public Box<Tree>? right;
}

Box<Tree> Leaf(int v) {
    return new Box<Tree>(new Tree { v = v });
}

Box<Tree> Node(int v, Box<Tree> left, Box<Tree> right) {
    return new Box<Tree>(new Tree { v = v, left = left, right = right });
}

int Sum(in Tree t) {
    mut int s = t.v;
    if (t.left is Box<Tree> l) { s += Sum(in l.value); }
    if (t.right is Box<Tree> r) { s += Sum(in r.value); }
    return s;
}

int Depth(in Tree t) {
    int l = t.left is Box<Tree> a ? Depth(in a.value) : 0;
    int r = t.right is Box<Tree> b ? Depth(in b.value) : 0;
    return 1 + (l > r ? l : r);
}

void Main(string[] args) {
    mut var t = Node(1, Node(2, Leaf(4), Leaf(5)), Leaf(3));
    Console.WriteLine($"{Sum(in t.value)} {Depth(in t.value)}");
    t.value.right = Node(6, Leaf(7), Leaf(8));
    Console.WriteLine($"{Sum(in t.value)} {Depth(in t.value)}");
}
```

Replacing the right subtree drops the old one, and the end of `Main` drops the whole tree. A long chain drops without deep recursion, as every owned value does.

A union that holds itself through a box, an expression evaluated by a `switch`:

```nz output="6\n"
package main;
import std.io.Console;

[#Record]
struct Num(int V);
[#Record]
struct Add(Box<Expr> L, Box<Expr> R);
union Expr(Num, Add);

int Eval(in Expr e) {
    return e switch {
        Num n => n.V,
        Add a => Eval(in a.L.value) + Eval(in a.R.value),
    };
}

void Main(string[] args) {
    Expr e = new Add(
        new Box<Expr>(new Num(1)),
        new Box<Expr>(new Add(new Box<Expr>(new Num(2)), new Box<Expr>(new Num(3))))
    );
    Console.WriteLine($"{Eval(in e)}");
}
```

`.value` is a place, and the box drops what it holds:

```nz output="1 13 15\ndispose old\nend\ndispose new\n"
package main;
import std.io.Console;

class Noisy : IDisposable {
    string name;
    public Noisy(string n) { name = n; }
    public void Dispose() { Console.WriteLine("dispose " + name); }
}

[#Copy]
struct Pt {
    public int x;
    public int y;
}

void Bump(ref Pt p) { p.x += 10; }
int Len(in Pt p) { return p.x + p.y; }

void Main(string[] args) {
    mut var p = new Box<Pt>(new Pt { x = 1, y = 2 });
    Pt copy = p.value;
    p.value.x = 3;
    Bump(ref p.value);
    Console.WriteLine($"{copy.x} {p.value.x} {Len(in p.value)}");
    mut var n = new Box<Noisy>(new Noisy("old"));
    n.value = new Noisy("new");
    Console.WriteLine("end");
}
```

A value that moves stays in its box; lend it with `in` instead:

~~~nz error="cannot move the value out of a `Box<List<int>>`"
package main;
import std.collections.List;

void Keep(List<int> l) { }

void Main(string[] args) {
    var b = new Box<List<int>>(new List<int>());
    Keep(b.value);
}
~~~

A box moves as a whole, so the old variable is empty after the move:

~~~nz error="use of moved value `a`"
package main;
import std.io.Console;

struct Pt { public int x; }

void Main(string[] args) {
    var a = new Box<Pt>(new Pt { x = 1 });
    var b = a;
    Console.WriteLine($"{a.value.x}");
}
~~~

**A value that holds itself.** A struct or union that holds itself by value, directly or through an optional, a tuple or another struct, would have no end; a box breaks the cycle with a pointer. Such a struct or union is refused when the program is checked:

~~~nz error="`Expr` contains itself by value through `Add`"
package main;

[#Record]
struct Num(int V);
[#Record]
struct Add(Expr L, Expr R);
union Expr(Num, Add);

void Main(string[] args) { }
~~~

~~~nz error="`Tree` contains itself by value through `Tree?`"
package main;

struct Tree {
    int v;
    Tree? left;
}

void Main(string[] args) { }
~~~

**Large structs.** A struct or union is copied whole each time it moves. When one of 1024 bytes or more is held by value in a local, a parameter taken by value or a return value, the compiler warns and suggests a `class` or a `Box<T>`; an `in` parameter lends it without a copy and draws no warning. A value of more than 1 MiB held by value is refused.

## 15.13 Arenas (`Arena`)

An **arena** owns many values and drops them all together when it ends, instead of one at a time. It suits work whose values all live for the same stretch: the data of one request, one frame, one file being read. `Arena` is in `std.memory`.

- **Made empty.** `new Arena()` makes an arena that holds nothing and has taken no memory yet. `using (var arena = new Arena()) { ... }` drops it at the end of the block, by any way out of it.
- **`Alloc` moves a value in.** `arena.Alloc(value)` moves the value into the arena and gives a borrow of it for writing, `ref T`: `ref Request r = ref arena.Alloc(new Request());`. The arena owns the value; the code that called `Alloc` only borrows it.
- **A value lives as long as its arena.** Using the value is using a borrow of the arena, so the borrow checker refuses every use after the arena is dropped, a value returned past its arena, and moving, replacing or dropping the arena while one of its values is still used. A function that takes the arena as `in Arena` may return a value of it (`ref Request Parse(in Arena arena, string text)`); the caller's arena stays borrowed while that value is used.
- **Dropped together.** When the arena is dropped it drops its values, the last one placed first, each completely: its `Dispose` runs when its type implements `IDisposable`, then what it owns is dropped. A string, a list or an object a value owns is dropped with it.
- **Moving a value out.** A value that moves does not leave its arena by assignment, because the code only borrows it: `Mem.Replace(ref r, other)` takes it and leaves `other` in its place, for the arena to drop. A value that copies (a number, a `[#Copy]` struct) copies out.
- **Memory.** The arena takes memory from the system in blocks when a value does not fit: 4 KiB first, each next block twice the one before, at most 1 MiB. `new Arena(limit)` bounds the bytes of all its blocks; `Alloc` of a value that does not fit raises `OutOfMemoryException`, and the value is dropped. `arena.Used` is the bytes the values take and `arena.Reserved` the bytes of the blocks.
- **Where an arena may be.** An arena is an owned value: a local, a parameter, a field, an element. A `Shared<T>`, `Arc<T>` or `WeakReference<T>` cannot hold one, at any depth, and `Alloc` on an arena in a static is refused: another handle or another function could replace such an arena while a value of it is still used, where the compiler cannot see it.

One arena per request: every value made for the request is dropped when its block ends, also when the handler throws.

~~~nz output="GET /a\nHost=x\nPOST /b\nfailed: no path in `POST`\n"
package main;

import std.collections.List;
import std.io.Console;
import std.memory.Arena;

struct Header {
    public string name;
    public string value;
}

class Request {
    public string Method { get; set; } = "";
    public string Path { get; set; } = "";
    public List<Header> Headers { get; set; } = new List<Header>();
}

ref Request Parse(in Arena arena, string text) {
    ref Request r = ref arena.Alloc(new Request());
    string[] lines = text.Split('\n');
    string[] first = lines[0].Split(' ');
    r.Method = first[0];
    if (first.Length < 2) {
        throw new FormatException($"no path in `{r.Method}`");
    }
    r.Path = first[1];
    for (int i = 1; i < lines.Length; i++) {
        int colon = lines[i].IndexOf(':');
        r.Headers.Add(
            new Header {
                name = lines[i].Substring(0, colon),
                value = lines[i].Substring(colon + 1).Trim()
            }
        );
    }
    return ref r;
}

void Handle(string text) {
    using (var arena = new Arena()) {
        ref Request r = ref Parse(in arena, text);
        ref List<string> log = ref arena.Alloc(new List<string>());
        log.Add($"{r.Method} {r.Path}");
        foreach (Header h in r.Headers) {
            log.Add($"{h.name}={h.value}");
        }
        foreach (string line in log) {
            Console.WriteLine(line);
        }
    }
}

void Main(string[] args) {
    string[] requests = ["GET /a HTTP/1.1\nHost: x", "POST /b", "POST"];
    foreach (string text in requests) {
        try {
            Handle(text);
        } catch (FormatException e) {
            Console.WriteLine("failed: " + e.Message);
        }
    }
}
~~~

A value of an arena cannot be kept after the arena ends:

```nz error="does not live long enough"
package main;

import std.io.Console;
import std.memory.Arena;

ref struct Holder {
    public ref int n;
}

void Main(string[] args) {
    mut int start = 0;
    mut Holder h = new Holder { n = ref start };
    using (var arena = new Arena()) {
        h = new Holder { n = ref arena.Alloc(7) };
    }
    Console.WriteLine(h.n);
}
```

The values are dropped last first, `Mem.Replace` takes one out, and a limit bounds the memory:

```nz output="full: the arena has reached its limit of 200 bytes\nkeep 2\ndrop 2\ndrop 1\ndrop 0\ndrop x\n"
package main;

import std.io.Console;
import std.memory.Arena;
import std.memory.Mem;

class Noisy : IDisposable {
    public string Name { get; set; }
    public Noisy(string n) { Name = n; }
    public void Dispose() { Console.WriteLine("drop " + Name); }
}

void Main(string[] args) {
    mut Noisy? kept = null;
    using (var arena = new Arena(200)) {
        ref Noisy a = ref arena.Alloc(new Noisy("0"));
        ref Noisy b = ref arena.Alloc(new Noisy("1"));
        ref Noisy c = ref arena.Alloc(new Noisy("x"));
        kept = Mem.Replace(ref c, new Noisy("2"));
        try {
            for (int i = 0; i < 100; i++) {
                arena.Alloc(i);
            }
        } catch (OutOfMemoryException e) {
            Console.WriteLine("full: " + e.Message);
        }
        Console.WriteLine("keep " + c.Name);
    }
}
```

Not supported yet: placing the object of a class, the bytes of a string or the storage of a list in the arena's own memory (the arena holds the value, and what the value owns is allocated as anywhere else), reusing an arena's memory for the next request, an arena shared between threads, and values of one arena that hold borrows of each other.

Previous: [14. Preprocessor directives](14-preprocessor-directives.md#14-preprocessor-directives) · [Contents](README.md) · Next: [16. Performance engineering](16-performance-engineering.md#16-performance-engineering)
