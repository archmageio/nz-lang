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

### Rules

- `await` is allowed only in an `async` function and in the top-level statements.
- A task runs only when it is awaited or run by a loop. A call of an `async` function whose task is dropped at once is warned.
- A task cannot wait in a `catch` block, a `finally` block, a `when` filter, a `defer` or `unsafe` code.
- A task has no `.Result` and no `.Wait()`: blocking until a task finished would stop the loop it needs. Write `await`, or `loop.Run(task)`.
- An `async` function cannot await itself, directly or through other `async` functions: its frame would hold itself.
- A task is held in a local initialized by the call that made it, and awaited or run from there. A parameter, a field or a result of type `Task<T>` is not supported yet.
- Not supported yet: generic `async` functions, `async` methods of generic types, `async` interface members and `virtual`, `abstract` or `override` `async` methods, `async` local functions and lambdas, `out` parameters of an `async` function, and an `async` function whose result holds a borrow.
- A program built with `--no-runtime` cannot have `async` functions.

```nz error="`await` can only be used in an `async` function"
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
```

## 7.2 Parallel programming

This section is not written yet.

Outline:

- Threads
- Sharing data between threads

## 7.3 Race conditions

This section is not written yet.

Outline:

- `Mutex<T>` and `lock`
- What ownership prevents

Previous: [6. Exceptions and error handling](06-exceptions-and-error-handling.md#6-exceptions-and-error-handling) · [Contents](README.md) · Next: [8. Generics](08-generics.md#8-generics)
