# 7. Concurrency and parallel programming

> NZ is still in development and is not stable. Anything in this documentation can change.

## 7.1 Concurrency

A program often waits: for a timer, for a file, for an answer from the network. Concurrency means that while one piece of work waits, another runs. NZ does this with **tasks** on one thread. A task is work that can stop in the middle, wait, and go on later from where it stopped. A task gives the thread back only at the places the program marks, so two tasks never run at the same moment and need no lock between them. Other languages call this cooperative multitasking, or coroutines.

### Tasks, frames and ownership

A function marked `async` does not run when it is called. The call makes a **task**: a value that holds the function's arguments, room for its local variables, and the place where it stopped. This value is the task's **frame**. The compiler turns the function into a frame type and a poll function, a state machine: each poll runs the body from where it stopped until the next wait or the end. A task needs no second stack and no allocation: the frame is a value like a struct, and it lives where it is put.

A task is owned like any other value. It moves and is never copied. When it is dropped before it finished, it is **cancelled**: the code leaves from the place where the task waits, as a `return` there would, so the drops and the `finally` blocks of that place run.

A task borrows what its function borrows: its `in` and `ref` parameters and, for a method, the object. The borrow lasts until the task finished or was dropped, so what it borrows cannot change while it lives.

### `async` and `await`

`async` goes before the result type of a function. An `async` function returns `Task` when its body gives no value, and `Task<T>` when its body returns a `T`. `await` before a task runs it to its end and gives its result; while the task waits, the function that awaits it waits too.

`async Task Main` (or `async Task<int> Main`) is an entry point: the program runs its task until it finished. Top-level statements may use `await` too.

```nz output="3\n13\n"
package main;

import std.io.Console;
import std.async.Task;

async Task<int> Add(int a, int b) {
    await Task.Yield();
    return a + b;
}

async Task Main() {
    int n = await Add(1, 2);
    Console.WriteLine(n);
    Console.WriteLine(await Add(n, 10));
}
```

The built-in tasks are members of `Task`:

- `Task.Delay(ms)` waits at least `ms` milliseconds; a negative time waits no time.
- `Task.Yield()` lets the other waiting tasks run once.
- `Task.Join(a, b)` runs two tasks at the same time and finishes when both are done. Its result holds both results, as a tuple; a task without a result adds nothing to it. When one of the two throws, the other is cancelled and the exception goes on from the `await`.

```nz output="fast\nslow\n45\n"
package main;

import std.io.Console;
import std.async.Task;

async Task<int> After(int ms, string name) {
    await Task.Delay(ms);
    Console.WriteLine(name);
    return ms;
}

async Task Main() {
    var (a, b) = await Task.Join(After(40, "slow"), After(5, "fast"));
    Console.WriteLine(a + b);
}
```

An exception thrown in a task leaves it and is thrown again where the task is awaited, so `try` and `catch` around an `await` work as around a call.

### Generic `async` functions

An `async` function can have type parameters, as any function can. Each set of type arguments the program uses gets a frame of its own, so `Id<int>` and `Id<string>` are two frame types of different sizes, and neither needs the heap. The same holds for the `async` methods of a generic class or struct.

```nz output="3\ns\n"
package main;

import std.io.Console;
import std.async.Task;

async Task<T> Id<T>(T v) {
    await Task.Yield();
    return v;
}

async Task Main() {
    Console.WriteLine(await Id(3));
    Console.WriteLine(await Id("s"));
}
```

### Methods called through an object

A call through an interface or through a base class does not know which method runs: that depends on the object. The methods of such a group can each have a different frame, of a different size, so the caller cannot hold "the frame of the method" directly. Languages solve this in one of three ways: the frame of each call is put on the heap (a hidden allocation per call), the call is refused, or the compiler, which sees the whole program, makes one frame type for the group that has room for the frame of any method in it.

NZ takes the third way. Every `virtual`, `abstract` or `override` `async` method, and every method that implements an interface member returning a task, belongs to the group of the member that introduced it. A call through the group gives the task of the group: a value as large as the largest frame of the group, holding the frame of the method the object has. Nothing is allocated, and awaiting, cancelling and `Task.Join` work as with any task. A call through `base` names one method, so it gives that method's own frame.

`async` belongs to a body: an interface member or an abstract method declares only what its calls give, `Task` or `Task<T>`, and each method that implements it is `async`.

```nz output="3\n42\n"
package main;

import std.io.Console;
import std.async.Task;

public interface ISource {
    mut Task<int> Next();
}

public class Counter : ISource {
    private int n;

    public mut async Task<int> Next() {
        await Task.Yield();
        n += 1;
        return n;
    }
}

public class Fixed : ISource {
    public async Task<int> Next() {
        await Task.Delay(1);
        return 42;
    }
}

async Task<int> Sum(ref ISource s) {
    return await s.Next() + await s.Next();
}

async Task Main() {
    mut ISource c = new Counter();
    Console.WriteLine(await Sum(ref c));
    mut ISource f = new Fixed();
    Console.WriteLine(await f.Next());
}
```

A method of a group that awaits a call of its own group would hold a frame that may hold itself; it is refused, as for an `async` function that awaits itself.

### `async` lambdas and local functions

A lambda or a local function can be `async` too: its body may `await`, and a call of it gives a task, as a call of an `async` function does. An `async` lambda is a value of a function type whose result is `Task` or `Task<T>`, such as `Func<int, Task<int>>`, written as in `async x => await Next(x)` or `async () => { ... }`. Without a target type, a lambda whose parameters are all typed gets one: `async (string s) => { ... }` that returns a `string` is a `Func<string, Task<string>>`.

A function type does not say which body runs: any `async` lambda of that type may stand behind a value of it, and each has a frame of its own size. As with methods called through an object, the compiler sees the whole program and makes one task type per function type, with room for the frame of every `async` lambda of that type. Nothing is allocated.

The task of a call through a function value reads the lambda's environment while it runs, so it borrows the value and what the call lends it: neither can be changed, moved or dropped while the task lives. A lambda keeps its rules: it borrows what it captures unless it is `move`, and one that changes a capture is a `FuncMut`, of which one task at a time may run. An `async` local function reads what it captures through the call, so its task borrows those variables. The task of any `async` function that is given a lambda borrows what the lambda captures, unless the lambda is `move`: await it before those variables are changed, moved or gone.

```nz output="15\n23\nhi nz\n13\n"
package main;

import std.io.Console;
import std.async.Task;

async Task<int> Twice(int x) {
    await Task.Yield();
    return x * 2;
}

async Task<int> ApplyTwice(Func<int, Task<int>> f, int x) {
    return await f(await f(x));
}

async Task Main() {
    int bonus = 5;
    Func<int, Task<int>> add = async x => await Twice(x) + bonus;
    Console.WriteLine(await add(5));
    Console.WriteLine(await ApplyTwice(add, 2));
    var greet = async (string name) => {
        await Task.Delay(1);
        return "hi " + name;
    };
    Console.WriteLine(await greet("nz"));

    async Task<int> Step(int x) {
        await Task.Yield();
        return x + bonus;
    }
    Console.WriteLine(await Step(8));
}
```

An `async` lambda needs a function type whose result is a task: `Action` returns nothing, so the task would be dropped unrun (NZ4738). A function type that returns a task holds only `async` lambdas: a lambda without `async` that returns a task, or an `async` function named as a value, is refused (NZ4737); write `async () => await F()`. A `FuncOnce` is used up by its call while its task still runs, so it cannot return a task yet (NZ4736).

### The loop

Tasks are run by a loop, `std.async.EventLoop`, on one thread. There is no global loop: a loop is a value. `loop.Run(task)` runs a task, and the tasks it waits for, until it finished, and gives its result. Between two polls the loop sleeps until the earliest timer of the tasks it runs. `async Task Main` makes a loop for the program.

```nz output="10\n"
package main;

import std.io.Console;
import std.async.Task;
import std.async.EventLoop;

async Task<int> Count(int to) {
    mut int sum = 0;
    for (int i = 1; i <= to; i++) {
        await Task.Yield();
        sum += i;
    }
    return sum;
}

void Main() {
    var loop = new EventLoop();
    Console.WriteLine(loop.Run(Count(4)));
}
```

### Spawned tasks

Awaiting a task runs it inside the task that awaits it: the two wait together. Sometimes work should go on beside the code that started it, for example a server that answers one client while it waits for the next. **Spawning** a task hands it to the loop, which runs it alongside the others, while the code that spawned it goes on at once.

A spawned task leaves the frame of the code that made it, so it needs a place of its own: `Task.Spawn(task)` moves the task into one block on the heap. This is the one allocation, and it is written at the call. The block has two owners. The loop owns the right to run the task. The **handle** that the spawn gives, a `TaskHandle<T>` (`TaskHandle` for a task without a result), owns the right to its result. The block is freed when both have let go of it.

- `await h` waits until the task finished and gives its result, or throws the exception that ended it.
- `h.Cancel()` cancels the task: it leaves from where it waits, and its drops and `finally` blocks run.
- Dropping the handle without either leaves the task running on its own: it is **detached**, and its result is dropped when it finishes. An exception that ends a detached task has nobody to catch it, so it stops the program, as an uncaught exception does.

A handle moves like a task and is never copied; `await h` and `h.Cancel()` end it. A handle has one type for every `async` function with the same result, so unlike a task it can be kept in a field, a list or a parameter.

The loop keeps a spawned task after the code that spawned it has gone on, so the task may not borrow: the arguments of its call are owned values, a lambda among them is `move` or captures nothing, and a method of an object cannot be spawned. `Task.Spawn` works in an `async` function, which runs on a loop; code that holds a loop spawns on it with `loop.Spawn(task)` and runs it with `loop.Run`. When a loop is dropped, at the end of `async Task Main` too, the spawned tasks it still runs are cancelled, newest first.

```nz output="b 2\na 1\n12\n"
package main;

import std.io.Console;
import std.async.Task;
import std.async.TaskHandle;

async Task<int> Work(string name, int ms, int value) {
    await Task.Delay(ms);
    Console.WriteLine($"{name} {value}");
    return value;
}

async Task Main() {
    TaskHandle<int> a = Task.Spawn(Work("a", 30, 1));
    TaskHandle<int> b = Task.Spawn(Work("b", 5, 2));
    int first = await a;
    int second = await b;
    Console.WriteLine(first * 10 + second);
}
```

### Waiting for several tasks

Three members of `Task` wait for several tasks at once:

- `Task.Join(a, b)` (above) holds two tasks inside the frame that awaits it. It needs no heap, and suits a number of tasks known in the code.
- `Task.WhenAll(handles)` takes a `List<TaskHandle<T>>`, for a number of tasks known only when the program runs, and gives the `List<T>` of their results in the order of the list (nothing for handles without a result). When a task ends with an exception, the others are cancelled and the exception goes on from the `await`; the first in the order of the list wins.
- `Task.WhenAny(handles)` gives the index and the result of the first task to finish, as a tuple `(int, T)` (the index alone for handles without a result). The other tasks are detached: they go on running, and their results are dropped. A list without handles throws `ArgumentException`.

The list moves into the combinator, which owns the handles from then on. Each is written right after `await`, or as the task of `loop.Run`.

```nz output="0\n10\n20\n1 fast\n"
package main;

import std.io.Console;
import std.async.Task;
import std.async.TaskHandle;
import std.collections.List;

async Task<int> Tenfold(int n) {
    await Task.Delay(10 - n * 3);
    return n * 10;
}

async Task<string> Named(string name, int ms) {
    await Task.Delay(ms);
    return name;
}

async Task Main() {
    mut var handles = new List<TaskHandle<int>>();
    for (int i = 0; i < 3; i++) {
        handles.Add(Task.Spawn(Tenfold(i)));
    }
    foreach (int n in await Task.WhenAll(handles)) {
        Console.WriteLine(n);
    }
    mut var racers = new List<TaskHandle<string>>();
    racers.Add(Task.Spawn(Named("slow", 30)));
    racers.Add(Task.Spawn(Named("fast", 1)));
    var (index, name) = await Task.WhenAny(racers);
    Console.WriteLine($"{index} {name}");
}
```

### Time limits

`Task.Timeout(task, ms)` waits for a task, or for a spawned task's handle, for at most `ms` milliseconds, counted from when it is awaited, and gives its result. The clock starts before the task first runs, and the time is looked at before each step of the task: a task whose next step comes after the time ran out is not resumed. A task cannot be stopped in the middle of a step, so one that finishes in a step that began in time gives its result. When the time runs out first, the task is cancelled (its drops and `finally` blocks run, a spawned task's too) and a `TimeoutException` is thrown at the `await`, as a failure is reported everywhere else in the library.

```nz output="left\ntimed out\n7\n"
package main;

import std.io.Console;
import std.async.Task;

async Task<int> Answer(int ms) {
    try {
        await Task.Delay(ms);
        return 7;
    } finally {
        if (ms > 100) {
            Console.WriteLine("left");
        }
    }
}

async Task Main() {
    try {
        int late = await Task.Timeout(Answer(10000), 5);
        Console.WriteLine(late);
    } catch (TimeoutException e) {
        Console.WriteLine("timed out");
    }
    Console.WriteLine(await Task.Timeout(Answer(1), 1000));
}
```

### Rules

- `await` is allowed only in an `async` function and in the top-level statements.
- A task runs only when it is awaited or run by a loop. A call of an `async` function whose task is dropped at once is warned, and so is a task kept in a variable that nothing uses (NZ4703).
- A task cannot wait in a `catch` block, a `finally` block, a `when` filter, a `defer` or `unsafe` code.
- A task has no `.Result` and no `.Wait()`: blocking until a task finished would stop the loop it needs. Write `await`, or `loop.Run(task)`.
- An `async` function cannot await itself, directly or through other `async` functions: its frame would hold itself.
- A task of a call through a function value borrows the value: the value cannot be changed, moved or dropped while the task lives.
- A task is held in a local initialized by the call that made it, and awaited, spawned or run from there. A parameter, a field or a result of type `Task<T>` is not supported yet; spawn the task and keep its `TaskHandle<T>` there.
- A spawned task may not borrow, also not through a lambda it is given (write `move`), and `Task.Spawn` works only in an `async` function (elsewhere, `loop.Spawn`).
- `Task.WhenAll`, `Task.WhenAny` and `Task.Timeout` are written right after `await` or as the task of `loop.Run`.
- A guard of a lock (section 7.3) cannot be held across an `await`: while the task waits, the lock stays taken, and another task of the same loop that takes it would stop the program. Take the guard in a block that ends before the `await`.
- Not supported yet: `out` parameters of an `async` function, an `async` function whose result holds a borrow, and a method called through an object (below) when the method or a type of its group is generic.
- A program built with `--no-runtime` cannot have `async` functions.

~~~nz error="`await` can only be used in an `async` function"
package main;

import std.async.Task;

async Task<int> One() {
    await Task.Yield();
    return 1;
}

int Sync() {
    return await One();
}

void Main() {
}
~~~

## 7.2 Parallel programming

Parallel programming means that several pieces of work run at the same moment, each on its own **thread** of the operating system, so a program can use more than one processor core. Threads share the memory of the program, so two threads could reach one value at the same time. NZ decides at compile time what may go to another thread and what may be shared, from what each value holds. The goal is that a program that compiles has no data race outside `unsafe` code; holes in these checks have been found and fixed before, and there may be more.

### Starting a thread

`Thread.Spawn` (in `std.threading`) starts a thread that runs a lambda and gives a handle, a `ThreadHandle<T>`. `Join()` on the handle waits for the thread to end and gives what the lambda returned. `Thread.Start` starts a lambda that returns nothing and gives a `RunningThread`, whose `Join()` only waits.

The lambda is a `move` lambda written at the call: it owns what it captures, so each captured value moves into the thread when it starts, and the code that started the thread can no longer use it. The result moves back to the thread that calls `Join()`.

```nz output="from a thread\n3 two 42\n"
package main;

import std.io.Console;
import std.threading.Thread;
import std.collections.List;

void Main() {
    mut var words = new List<string>();
    words.Add("one");
    var worker = Thread.Spawn(move () => {
        words.Add("two");
        words.Add("three");
        return words;
    });
    var answer = Thread.Spawn(move () => 6 * 7);
    var quiet = Thread.Start(move () => { Console.WriteLine("from a thread"); });
    quiet.Join();
    List<string> back = worker.Join();
    Console.WriteLine(back.Count + " " + back[1] + " " + answer.Join());
}
```

`Join()` ends the handle, as a move does: a handle cannot be joined twice, and only a variable the code owns can be joined. A handle that is dropped without `Join()` waits for its thread at the drop, so no thread runs longer than its handle. An exception that a thread does not catch stops the program, as on the program's own thread. A thread's stack has the size of the program's stack. One call of `Console.WriteLine` writes its whole line at once, so the lines of several threads are never mixed; their order is the order in which the calls run.

### What may cross threads

Two properties of a type decide what a thread may use. NZ infers them from what a value of the type holds; nothing is written for them:

- A type can be **moved to another thread** when nothing in it is tied to the thread it was made on. Numbers, strings, lists, dictionaries, `Arc<T>` and classes and structs made of such fields can. A `Shared<T>` or `WeakReference<T>` handle cannot: it counts its holders without atomic operations, and a copy left on the first thread would change the same count. A function value cannot, for the same reason. Neither can a borrow, a pointer, an `Arena`, or a task of `std.async` ([7.1](#71-concurrency)), which runs on the loop of the thread that made it.
- A type can be **shared between threads**, reached by several threads at once for reading, when it can be moved and nothing in it changes through a shared borrow. A `Cell<T>` or a `RefCell<T>` can be moved to another thread, but not shared.

A class value may hold an object of any class derived from it, so the fields of the derived classes count too. A `move` lambda passed to `Thread.Spawn` checks each captured value and the result:

```nz error="cannot be moved to another thread"
package main;

import std.threading.Thread;
import std.memory.Shared;

class Counter {
    public int N { get; set; }
}

void Main() {
    var c = new Shared<Counter>(new Counter());
    var worker = Thread.Spawn(move () => c.N);
    int n = worker.Join();
}
```

The object of an `Arc<T>` is read-only and its counts are atomic, so copies of one `Arc<T>` can go to several threads, which then read the same object. Writing `Arc<Counter>` in the example above compiles.

Every thread can read a static. In a program that starts a thread, a static that is not `static mut` must therefore be shareable; a `static mut` is read and written only inside `unsafe`, where the code vouches for it.

A library type that holds a pointer may still be safe to send or share when its own code takes care of it. `[Send]` and `[Sync]` before an `unsafe class` or `unsafe struct` say so; the compiler cannot check that claim, so it is allowed only on an `unsafe` type.

On WASI, in the browser and on NZ Bare there are no threads: `Thread.Spawn` is an error there.

## 7.3 Race conditions

A race condition happens when two threads use one value at the same time and at least one of them changes it. The rules above already prevent it for values that are moved or read only. A value that several threads change lives in a lock that owns it.

### `Mutex<T>`

A `Mutex<T>` owns a value and gives it to one thread at a time. `Lock()` waits until no other thread holds the mutex and gives a **guard**, a `MutexGuard<T>`. The guard borrows the mutex, and its `value` reaches the value inside; through a `mut` guard it can be changed. When the guard is dropped, at the end of its block or by `Dispose()`, the mutex is free again. A borrow taken from `value` cannot outlive the guard, so no code can reach the value without holding the lock. The guard is the one way to lock: there is no `lock (m) { }` statement, since it would give no name to the value inside, and `lock` is a reserved word. `using var g = m.Lock();` ends the lock at the end of the enclosing block, as any `using` declaration does.

To share a mutex between threads, put it in an `Arc<T>`: the `Arc<T>` is read-only, and the mutex inside it is the one place where the value changes.

```nz output="8000\n"
package main;

import std.io.Console;
import std.threading.Thread;
import std.threading.Mutex;
import std.memory.Arc;

int Count(Arc<Mutex<int>> total) {
    for (int i = 0; i < 2000; i++) {
        mut var g = total.Lock();
        g.value = g.value + 1;
    }
    return 0;
}

void Main() {
    var total = new Arc<Mutex<int>>(new Mutex<int>(0));
    var a = total;
    var b = total;
    var c = total;
    var d = total;
    var t1 = Thread.Spawn(move () => Count(a));
    var t2 = Thread.Spawn(move () => Count(b));
    var t3 = Thread.Spawn(move () => Count(c));
    var t4 = Thread.Spawn(move () => Count(d));
    int done = t1.Join() + t2.Join() + t3.Join() + t4.Join();
    var g = total.Lock();
    Console.WriteLine(g.value);
}
```

A `Mutex<T>` can be moved and shared when its value can be moved: it may hold a `Cell<T>` or a list, since only one thread reaches them at a time. A guard can be neither, since only the thread that locked may unlock.

A thread that locks a mutex it already holds would wait for itself forever; the program stops instead, with `nz: Mutex locked again by the thread that holds it`.

Tasks (section 7.1) run on one thread, so a guard must not stay alive while a task waits. If a task held a guard at an `await`, another task of the same loop could run on the same thread and lock the same mutex: the thread would wait for itself. The lock would also stay taken for every other thread for the whole wait. So a guard, or a value that holds one, that is still alive at an `await` is a compile error. Take the guard in a block that ends before the `await`, and lock again after it if needed. The same holds for the guards of an `RwLock<T>`.

~~~nz error="`g` holds a lock across this `await`"
package main;

import std.async.Task;
import std.threading.Mutex;

async Task<int> Add(Mutex<int> m) {
    mut var g = m.Lock();
    g.value = g.value + 1;
    await Task.Yield();
    return g.value;
}

void Main() {
}
~~~

```nz output="2\n"
package main;

import std.io.Console;
import std.async.Task;
import std.threading.Mutex;

async Task<int> Add(Mutex<int> m) {
    {
        mut var g = m.Lock();
        g.value = g.value + 1;
    }
    await Task.Yield();
    var after = m.Lock();
    return after.value;
}

async Task Main() {
    var m = new Mutex<int>(1);
    Console.WriteLine(await Add(m));
}
```

### `RwLock<T>`

An `RwLock<T>` lets many threads read its value at once, or one thread change it. `Read()` gives an `RwLockReadGuard<T>`, whose `value` is read-only; `Write()` gives an `RwLockWriteGuard<T>`, which changes the value through a `mut` guard. Readers share the value, so an `RwLock<T>` can be shared between threads only when its value can be shared too: a `Cell<T>` belongs in a `Mutex<T>`.

```nz output="2000 name0\n"
package main;

import std.io.Console;
import std.threading.Thread;
import std.threading.RwLock;
import std.memory.Arc;

class Table {
    public long Total { get; set; }
    public string Name { get; set; } = "t";
}

void Main() {
    var shared = new Arc<RwLock<Table>>(new RwLock<Table>(new Table()));
    var w = shared;
    var writer = Thread.Start(move () => {
        for (int i = 0; i < 1000; i++) {
            mut var g = w.Write();
            g.value.Total = g.value.Total + 2;
            g.value.Name = "name" + i % 3;
        }
    });
    writer.Join();
    var r = shared.Read();
    Console.WriteLine(r.value.Total + " " + r.value.Name);
}
```

### What ownership prevents

- Two threads cannot change one value at the same time: a value is moved to one thread, read through an `Arc<T>`, or changed through a lock.
- A thread cannot outlive what it uses: its lambda owns what it captures, and a handle waits for its thread when it is dropped.
- A lock cannot be left locked: the guard unlocks when it is dropped, on every way out of its block, an exception included.

Ownership does not prevent a deadlock, where two threads each wait for a lock the other holds. Take several locks in the same order on every thread. A thread that locks again a `Mutex<T>` it holds, or locks an `RwLock<T>` it writes, or writes one it reads, stops the program instead of waiting for itself. Reading an `RwLock<T>` again while the thread already reads it is fine: the lock is given back with the last of its guards.

Previous: [6. Exceptions and error handling](06-exceptions-and-error-handling.md#6-exceptions-and-error-handling) · [Contents](README.md) · Next: [8. Generics](08-generics.md#8-generics)
