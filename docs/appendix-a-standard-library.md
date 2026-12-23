# Appendix A. Standard library reference

> NZ is still in development and is not stable. Anything in this documentation can change.

This section is written automatically from the compiler's table of builtin types. A builtin type is only visible after it is imported. The rules every member follows (what happens on failure, who owns a result, string positions, ordering) are in [Standard Library](%2B/Standard-Library.md).

<!-- GEN:std -->
### Package `std.io`

#### `Console`

Standard input, output and error.

```nz-api
import std.io.Console;
```

| Member | Signature | Description |
|---|---|---|
| `WriteLine` (static) | `void WriteLine(string)`<br>`void WriteLine(bool)`<br>`void WriteLine(char)`<br>`void WriteLine(sbyte)`<br>`void WriteLine(byte)`<br>`void WriteLine(short)`<br>`void WriteLine(ushort)`<br>`void WriteLine(int)`<br>`void WriteLine(uint)`<br>`void WriteLine(long)`<br>`void WriteLine(ulong)`<br>`void WriteLine(nint)`<br>`void WriteLine(nuint)`<br>`void WriteLine(float)`<br>`void WriteLine(double)`<br>`void WriteLine(decimal)`<br>`void WriteLine(string?)`<br>`void WriteLine()` | Writes the value as text and a line break to standard output. |
| `Write` (static) | `void Write(string)`<br>`void Write(bool)`<br>`void Write(char)`<br>`void Write(sbyte)`<br>`void Write(byte)`<br>`void Write(short)`<br>`void Write(ushort)`<br>`void Write(int)`<br>`void Write(uint)`<br>`void Write(long)`<br>`void Write(ulong)`<br>`void Write(nint)`<br>`void Write(nuint)`<br>`void Write(float)`<br>`void Write(double)`<br>`void Write(decimal)`<br>`void Write(string?)` | Writes the value as text to standard output. |
| `ReadLine` (static) | `string? ReadLine()` | The next line of standard input without its line break, or `null` at the end of input. |
| `Error.WriteLine` (static) | `void WriteLine(string)`<br>`void WriteLine(bool)`<br>`void WriteLine(char)`<br>`void WriteLine(sbyte)`<br>`void WriteLine(byte)`<br>`void WriteLine(short)`<br>`void WriteLine(ushort)`<br>`void WriteLine(int)`<br>`void WriteLine(uint)`<br>`void WriteLine(long)`<br>`void WriteLine(ulong)`<br>`void WriteLine(nint)`<br>`void WriteLine(nuint)`<br>`void WriteLine(float)`<br>`void WriteLine(double)`<br>`void WriteLine(decimal)`<br>`void WriteLine(string?)`<br>`void WriteLine()` | Writes the value as text and a line break to standard error. |
| `Error.Write` (static) | `void Write(string)`<br>`void Write(bool)`<br>`void Write(char)`<br>`void Write(sbyte)`<br>`void Write(byte)`<br>`void Write(short)`<br>`void Write(ushort)`<br>`void Write(int)`<br>`void Write(uint)`<br>`void Write(long)`<br>`void Write(ulong)`<br>`void Write(nint)`<br>`void Write(nuint)`<br>`void Write(float)`<br>`void Write(double)`<br>`void Write(decimal)`<br>`void Write(string?)` | Writes the value as text to standard error. |

#### `File`

Whole files: read, write and append bytes, UTF-8 text or lines; test, delete, copy and move; size and write time.

```nz-api
import std.io.File;
```

| Member | Signature | Description |
|---|---|---|
| `ReadAllBytes` (static) | `byte[] ReadAllBytes(string)` | The file's bytes, as a new array. |
| `ReadAllText` (static) | `string ReadAllText(string)` | The file's text, as UTF-8 (a byte order mark is skipped; invalid sequences become U+FFFD). |
| `ReadAllLines` (static) | `string[] ReadAllLines(string)` | The file's lines without their line breaks (`\n`, `\r\n` or `\r`). |
| `WriteAllBytes` (static) | `void WriteAllBytes(string, byte[])` | Makes or replaces the file with the bytes. |
| `WriteAllText` (static) | `void WriteAllText(string, string?)` | Makes or replaces the file with the text as UTF-8, without a byte order mark. |
| `AppendAllText` (static) | `void AppendAllText(string, string?)` | Adds the text as UTF-8 to the end of the file, making it if it is missing. |
| `Exists` (static) | `bool Exists(string?)` | Whether the path names an existing file (not a folder); `false` for null or an empty path. |
| `Delete` (static) | `void Delete(string)` | Deletes the file; a missing file is no error, a missing folder is. |
| `AppendAllBytes` (static) | `void AppendAllBytes(string, byte[])` | Adds the bytes to the end of the file, making it if it is missing. |
| `Move` (static) | `void Move(string, string)`<br>`void Move(string, string, bool)` | Moves or renames the file (across file systems: copies, then deletes the source); an existing destination is an error unless `overwrite` is `true`. |
| `GetLength` (static) | `long GetLength(string)` | The size of the file in bytes. |
| `GetLastWriteTimeUtc` (static) | `DateTime GetLastWriteTimeUtc(string)` | When the file or folder was last written, in UTC. |
| `Copy` (static) | `void Copy(string, string)`<br>`void Copy(string, string, bool)` | Copies the file; an existing destination is an error unless `overwrite` is `true`. |
| `TryReadAllText` (static) | `bool TryReadAllText(string, out string)` | `File.ReadAllText` without an exception: whether it read, and the text (empty when it did not). |
| `TryReadAllLines` (static) | `bool TryReadAllLines(string, out string[])` | `File.ReadAllLines` without an exception: whether it read, and the lines (none when it did not). |
| `TryReadAllBytes` (static) | `bool TryReadAllBytes(string, out byte[])` | `File.ReadAllBytes` without an exception: whether it read, and the bytes (none when it did not). |
| `TryWriteAllText` (static) | `bool TryWriteAllText(string, string?)` | `File.WriteAllText` without an exception: whether it wrote. |
| `TryWriteAllBytes` (static) | `bool TryWriteAllBytes(string, byte[])` | `File.WriteAllBytes` without an exception: whether it wrote. |
| `TryAppendAllText` (static) | `bool TryAppendAllText(string, string?)` | `File.AppendAllText` without an exception: whether it wrote. |
| `TryDelete` (static) | `bool TryDelete(string)` | `File.Delete` without an exception: whether it returned (a missing file is no error). |

#### `Path`

Paths as strings: join, split into folder, name and extension, make absolute.

```nz-api
import std.io.Path;
```

| Member | Signature | Description |
|---|---|---|
| `Combine` (static) | `string Combine(string, string)`<br>`string Combine(string, string, string)`<br>`string Combine(string, string, string, string)` | The parts joined with the separator; a rooted part replaces what comes before it, an empty one is left out. |
| `GetFileName` (static) | `string? GetFileName(string?)` | The part after the last separator. |
| `GetFileNameWithoutExtension` (static) | `string? GetFileNameWithoutExtension(string?)` | The file name without its last `.` and what follows. |
| `GetExtension` (static) | `string? GetExtension(string?)` | The last `.` of the file name and what follows (empty when there is none or nothing follows). |
| `GetDirectoryName` (static) | `string? GetDirectoryName(string?)` | The part before the last separator; null for null, an empty path or a root. |
| `ChangeExtension` (static) | `string? ChangeExtension(string?, string?)` | The path with its extension replaced (removed for a null `extension`). |
| `IsPathRooted` (static) | `bool IsPathRooted(string?)` | Whether the path starts at a root (a separator). |
| `GetFullPath` (static) | `string GetFullPath(string)` | The path made absolute against the current directory, `.` and `..` removed. |
| `GetTempPath` (static) | `string GetTempPath()` | The folder for temporary files, ending with a separator: `TMPDIR`, else `/tmp/`. |
| `DirectorySeparatorChar` (static) | `char DirectorySeparatorChar { get; }` | `/`. |
| `AltDirectorySeparatorChar` (static) | `char AltDirectorySeparatorChar { get; }` | `/` on every OS. |
| `PathSeparator` (static) | `char PathSeparator { get; }` | The separator in path lists such as `PATH`: `:`. |
| `VolumeSeparatorChar` (static) | `char VolumeSeparatorChar { get; }` | `/`. |

#### `Directory`

Folders: make, test, list (sorted), move and delete; the current directory.

```nz-api
import std.io.Directory;
```

| Member | Signature | Description |
|---|---|---|
| `CreateDirectory` (static) | `void CreateDirectory(string)` | Makes the folder and every missing folder above it; an existing folder is no error. |
| `Exists` (static) | `bool Exists(string?)` | Whether the path names an existing folder; `false` for null or an empty path. |
| `GetFiles` (static) | `string[] GetFiles(string)`<br>`string[] GetFiles(string, string)` | The files in the folder matching `searchPattern` (`*`, `?`, `*.*` for all; it may start with a sub folder), sorted ordinally. |
| `GetDirectories` (static) | `string[] GetDirectories(string)`<br>`string[] GetDirectories(string, string)` | The folders in the folder (matching `searchPattern`), sorted ordinally. |
| `Delete` (static) | `void Delete(string)`<br>`void Delete(string, bool)` | Deletes the folder: it must be empty unless `recursive` is `true`. |
| `GetFileSystemEntries` (static) | `string[] GetFileSystemEntries(string)`<br>`string[] GetFileSystemEntries(string, string)` | The files and folders in the folder (matching `searchPattern`), sorted ordinally. |
| `Move` (static) | `void Move(string, string)` | Moves or renames the folder on one file system; the destination must not exist. |
| `SetCurrentDirectory` (static) | `void SetCurrentDirectory(string)` | Makes the folder the current directory of the process. |
| `GetCurrentDirectory` (static) | `string GetCurrentDirectory()` | The current directory, as a full path. |
| `TryGetFiles` (static) | `bool TryGetFiles(string, out string[])`<br>`bool TryGetFiles(string, string, out string[])` | `Directory.GetFiles` without an exception: whether it listed the folder, and the files (none when it did not). |
| `TryCreateDirectory` (static) | `bool TryCreateDirectory(string)` | `Directory.CreateDirectory` without an exception: whether the folder exists afterwards. |
| `TryDelete` (static) | `bool TryDelete(string)`<br>`bool TryDelete(string, bool)` | `Directory.Delete` without an exception: whether it deleted the folder. |

### Package `std.collections`

#### `List<T>`

A growable list that owns its elements.

```nz-api
import std.collections.List;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new List<T>()`<br>`new List<T>(int capacity)` | An empty list, or an empty one with room for `capacity` elements (a negative capacity throws `ArgumentOutOfRangeException`). |
| `Add` | `void Add(T)` | Adds the element at the end; the list owns it from then on. |
| `Count` | `int Count { get; }` | The number of elements. |
| `Clear` | `void Clear()` | Removes and drops every element. |
| `RemoveAt` | `void RemoveAt(int)` | Removes and drops the element at `index`; the ones after it move down. |
| `TakeAt` | `T TakeAt(int)` | Removes the element at `index` and gives it to the caller; the ones after it move down. An index out of range throws `ArgumentOutOfRangeException`. |
| `Insert` | `void Insert(int, T)` | Inserts the element at `index` (`0` to `Count`); the list owns it from then on. |
| `Contains` | `bool Contains(T)` | Whether an element equals `item` (elements of a hash key type only). |
| `Remove` | `bool Remove(T)` | Removes and drops the first element equal to `item`; `false` when there is none (elements of a hash key type only). |
| `Sort` | `void Sort()`<br>`void Sort(Comparison<T>)` | Orders the elements ascending (an integer type, `char`, `float`, `double` or `string`; strings ordinal, `NaN` first), or by `comparison`, which is lent two elements and gives a negative number, zero or a positive one. The order of elements that compare equal is not specified. |
| `Find` | `T Find(Predicate<T>)` | A copy of the first element `match` accepts, or the zero value when none is (elements that are copied and have a zero value); for a `string` element the result is `string?`, null when none is. |
| `FindLast` | `T FindLast(Predicate<T>)` | A copy of the last element `match` accepts, or the zero value when none is (elements that are copied and have a zero value); for a `string` element the result is `string?`, null when none is. |
| `FindIndex` | `int FindIndex(Predicate<T>)` | The index of the first element `match` accepts, or -1. |
| `FindLastIndex` | `int FindLastIndex(Predicate<T>)` | The index of the last element `match` accepts, or -1. |
| `FindAll` | `List<T> FindAll(Predicate<T>)` | A new list of copies of the elements `match` accepts, in order (elements that are copied only). |
| `Exists` | `bool Exists(Predicate<T>)` | Whether `match` accepts an element. |
| `TrueForAll` | `bool TrueForAll(Predicate<T>)` | Whether `match` accepts every element (`true` for an empty list). |
| `ForEach` | `void ForEach(Action<T>)` | Calls `action` with each element in order; the action is lent the element and cannot change the list. |
| `RemoveAll` | `int RemoveAll(Predicate<T>)` | Removes and drops the elements `match` accepts, and gives how many there were. |
| `ConvertAll` | `List<TOutput> ConvertAll(Converter<T, TOutput>)` | A new list of what `converter` gives for each element, in order. |
| `IndexOf` | `int IndexOf(T)` | The index of the first element equal to `item`, or -1 (elements of a hash key type only). |
| `ToArray` | `T[] ToArray()` | A new array with copies of the elements (elements that are copied only). |
| indexer | `this[int] -> T` | Reads or writes the element (of a dictionary: the value of the key). |

#### `Dictionary<TKey, TValue>`

A hash table that owns its keys and values; `foreach` visits them in insertion order.

```nz-api
import std.collections.Dictionary;
```

| Member | Signature | Description |
|---|---|---|
| `Add` | `void Add(TKey, TValue)` | Adds the pair; a present key throws `ArgumentException`. The dictionary owns both from then on. |
| `Remove` | `bool Remove(TKey)` | Removes the key and drops its value; `false` when the key is not present. |
| `Clear` | `void Clear()` | Removes and drops every pair. |
| `ContainsKey` | `bool ContainsKey(TKey)` | Whether the key is present. |
| `TryGetValue` | `bool TryGetValue(TKey, out TValue)` | Whether the key is present, and a copy of its value in `value` (the zero value when it is missing); only for values that are copied and have a zero value. |
| `GetValueOrDefault` | `TValue GetValueOrDefault(TKey)`<br>`TValue GetValueOrDefault(TKey, TValue)` | A copy of the key's value, or `defaultValue`, or the zero value (`0`, `false`, null); only for values that are copied, and the one-argument form not for `string` values. |
| `Keys` | `List<TKey> Keys { get; }` | The keys in insertion order, as a new list of copies (a snapshot: later changes of the dictionary do not reach it). |
| `Values` | `List<TValue> Values { get; }` | The values in insertion order, as a new list of copies (a snapshot); only for values that are copied. |
| `GetOrAdd` | `ref TValue GetOrAdd(TKey, TValue)` | The key's value, after adding the pair when the key is missing (the dictionary keeps a copy of `key` and of `value`; when the key is present nothing is added). The caller keeps its arguments. The result is always read as a value, a copy, so `GetOrAdd` is only for values that are copied: an owned value (a list, a class object) is refused with NZ1229, and `ref d.GetOrAdd(k, v)` or `d.GetOrAdd(k, v) += 1` is refused as for any call. For an owned value use `ContainsKey`, `Add` and the indexer. |
| `Count` | `int Count { get; }` | The number of pairs. |
| indexer | `this[TKey] -> TValue` | Reads or writes the element (of a dictionary: the value of the key). |

#### `KeyValuePair<TKey, TValue>`

A key and its value, borrowed from a `Dictionary` by a `foreach` variable.

```nz-api
import std.collections.KeyValuePair;
```

| Member | Signature | Description |
|---|---|---|
| `Key` | `TKey Key { get; }` | The key. |
| `Value` | `TValue Value { get; }` | The value, borrowed: it stays the dictionary's. |

#### `HashSet<T>`

A set of distinct elements; `foreach` visits them in insertion order.

```nz-api
import std.collections.HashSet;
```

| Member | Signature | Description |
|---|---|---|
| `Add` | `bool Add(T)` | Adds the element; `false` when it is already present. |
| `Remove` | `bool Remove(T)` | Removes the element; `false` when it is not present. |
| `Contains` | `bool Contains(T)` | Whether the element is present. |
| `RemoveWhere` | `int RemoveWhere(Predicate<T>)` | Removes and drops the elements `match` accepts, and gives how many there were. |
| `Clear` | `void Clear()` | Removes every element. |
| `Count` | `int Count { get; }` | The number of elements. |

#### `Stack<T>`

A last-in, first-out collection that owns its elements.

```nz-api
import std.collections.Stack;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new Stack<T>()`<br>`new Stack<T>(int capacity)` | An empty stack, or an empty one with room for `capacity` elements (a negative capacity throws `ArgumentOutOfRangeException`). |
| `Push` | `void Push(T)` | Puts the element on top; the stack owns it from then on. |
| `Pop` | `T Pop()` | Removes the top element and gives it to the caller; an empty stack throws `InvalidOperationException` (Stack empty.). |
| `Peek` | `T Peek()` | A copy of the top element (elements that are copied only); an empty stack throws `InvalidOperationException`. |
| `TryPop` | `bool TryPop(out T)` | Whether the stack had an element: removes the top element and gives it to the caller in `result` (the zero value when the stack is empty; only for elements that have one). |
| `TryPeek` | `bool TryPeek(out T)` | Whether the stack has an element, and a copy of the top one in `result` (the zero value when the stack is empty; elements that are copied and have a zero value only). |
| `Clear` | `void Clear()` | Removes and drops every element. |
| `Count` | `int Count { get; }` | The number of elements. |

#### `Queue<T>`

A first-in, first-out collection that owns its elements.

```nz-api
import std.collections.Queue;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new Queue<T>()`<br>`new Queue<T>(int capacity)` | An empty queue, or an empty one with room for `capacity` elements (a negative capacity throws `ArgumentOutOfRangeException`). |
| `Enqueue` | `void Enqueue(T)` | Adds the element at the end; the queue owns it from then on. |
| `Dequeue` | `T Dequeue()` | Removes the first element and gives it to the caller; an empty queue throws `InvalidOperationException` (Queue empty.). |
| `Peek` | `T Peek()` | A copy of the first element (elements that are copied only); an empty queue throws `InvalidOperationException`. |
| `TryDequeue` | `bool TryDequeue(out T)` | Whether the queue had an element: removes the first element and gives it to the caller in `result` (the zero value when the queue is empty; only for elements that have one). |
| `TryPeek` | `bool TryPeek(out T)` | Whether the queue has an element, and a copy of the first one in `result` (the zero value when the queue is empty; elements that are copied and have a zero value only). |
| `Clear` | `void Clear()` | Removes and drops every element. |
| `Count` | `int Count { get; }` | The number of elements. |

#### `Array`

Static members for arrays: ordering, searching and converting with function values.

```nz-api
import std.collections.Array;
```

| Member | Signature | Description |
|---|---|---|
| `Sort` (static) | `void Sort(Span<T>)`<br>`void Sort(Span<T>, Comparison<T>)` | Orders the elements ascending (an integer type, `char`, `float`, `double` or `string`), or by `comparison`, which is lent two elements and gives a negative number, zero or a positive one. The order of elements that compare equal is not specified. |
| `Find` (static) | `T Find(T[], Predicate<T>)` | A copy of the first element `match` accepts, or the zero value when none is (elements that are copied and have a zero value); for a `string` element the result is `string?`, null when none is. |
| `FindLast` (static) | `T FindLast(T[], Predicate<T>)` | A copy of the last element `match` accepts, or the zero value when none is (elements that are copied and have a zero value); for a `string` element the result is `string?`, null when none is. |
| `FindIndex` (static) | `int FindIndex(T[], Predicate<T>)` | The index of the first element `match` accepts, or -1. |
| `FindLastIndex` (static) | `int FindLastIndex(T[], Predicate<T>)` | The index of the last element `match` accepts, or -1. |
| `FindAll` (static) | `T[] FindAll(T[], Predicate<T>)` | A new array of copies of the elements `match` accepts, in order (elements that are copied only). |
| `Exists` (static) | `bool Exists(T[], Predicate<T>)` | Whether `match` accepts an element. |
| `TrueForAll` (static) | `bool TrueForAll(T[], Predicate<T>)` | Whether `match` accepts every element (`true` for an empty array). |
| `ForEach` (static) | `void ForEach(T[], Action<T>)` | Calls `action` with each element in order; the action is lent the element and cannot change the array. |
| `ConvertAll` (static) | `TOutput[] ConvertAll(T[], Converter<T, TOutput>)` | A new array of what `converter` gives for each element, in order. |

#### `Table<T>`

A table that owns its values and gives an `Id<T>` for each; `table[id]` is the element. An id whose element was removed throws `InvalidOperationException`.

```nz-api
import std.collections.Table;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new Table<T>()` | An empty table. |
| `Add` | `Id<T> Add(T)` | Adds the value and gives its id; the table owns the value from then on. A slot freed by `Remove` is used again with a new generation. |
| `Remove` | `T Remove(Id<T>)` | Removes the element and gives it to the caller; its id and every copy of it become stale. A stale id throws `InvalidOperationException`. |
| `Contains` | `bool Contains(Id<T>)` | Whether the id refers to a live element of this table. |
| `Count` | `int Count { get; }` | The number of elements. |
| `Ids` | `List<Id<T>> Ids { get; }` | The ids of the elements in slot order, as a new list (a snapshot: a loop over it may add and remove elements). |
| indexer | `this[Id<T>] -> T` | Reads or writes the element of the id; an id whose element was removed throws `InvalidOperationException`. |

#### `Id<T>`

The id of a value of a `Table<T>`: a slot and a generation. Plain data: it copies, compares with `==` and prints as `Id(slot, generation)`.

```nz-api
import std.collections.Id;
```

| Member | Signature | Description |
|---|---|---|
| `ToString` | `string ToString()` | The id as `Id(slot, generation)`. |

### Package `std.diag`

#### `Diag`

Allocation diagnostics.

```nz-api
import std.diag.Diag;
```

| Member | Signature | Description |
|---|---|---|
| `LiveObjects` (static) | `long LiveObjects()` | The number of owned objects allocated and not yet dropped. |
| `LiveStrings` (static) | `long LiveStrings()` | The number of computed strings alive (string literals never count). |

### Package `std.memory`

#### `Shared<T>`

A shared object on one thread, reference counted.

```nz-api
import std.memory.Shared;
```

| Member | Signature | Description |
|---|---|---|
| `StrongCount` (static) | `long StrongCount(Shared<T>)` | The number of strong handles to the object. |
| `WeakCount` (static) | `long WeakCount(Shared<T>)` | The number of weak handles to the object. |

#### `Arc<T>`

A shared read-only object, atomically counted.

```nz-api
import std.memory.Arc;
```

| Member | Signature | Description |
|---|---|---|
| `StrongCount` (static) | `long StrongCount(Arc<T>)` | The number of handles to the object. |

#### `WeakReference<T>`

A handle that does not keep the object alive.

```nz-api
import std.memory.WeakReference;
```

| Member | Signature | Description |
|---|---|---|
| `TryGetTarget` | `bool TryGetTarget(out Shared<T>?)` | Whether the object is alive, with a strong handle to it in `target` while it is, otherwise `null`. |

#### `Arena`

Owns the values moved into it and drops them all together when it is dropped.

```nz-api
import std.memory.Arena;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new Arena()`<br>`new Arena(long limit)` | An empty arena, which takes no memory until a value is moved in; with a limit, the most bytes it may take from the system (`ArgumentOutOfRangeException` when negative). |
| `Alloc` | `ref T Alloc(T)` | Moves the value into the arena and gives a borrow of it for writing, usable while the arena is; the arena drops it when it is dropped. `OutOfMemoryException` when the limit leaves no room. |
| `Used` | `long Used { get; }` | The bytes the values in the arena take, with their alignment and the records of their drops. |
| `Reserved` | `long Reserved { get; }` | The bytes the arena has taken from the system. |

### Package `std.threading`

Threads of the system and the locks they share data through. See [7.2](07-concurrency-and-parallel-programming.md#72-parallel-programming) and [7.3](07-concurrency-and-parallel-programming.md#73-race-conditions). WASI, the browser and NZ Bare have no threads.

#### `Thread`

The running thread, and the start of new ones.

```nz-api
import std.threading.Thread;
```

| Member | Signature | Description |
|---|---|---|
| `Sleep` (static) | `void Sleep(int)` | Waits at least the given number of milliseconds on the running thread; zero or a negative value returns at once. |
| `Spawn` (static) | `ThreadHandle<T> Spawn<T>(FuncOnce<T>)` | Starts a thread that runs a `move` lambda written at the call; what the lambda captures and returns must be movable to another thread. |
| `Start` (static) | `RunningThread Start(ActionOnce)` | The same for a lambda that returns nothing. |

#### `ThreadHandle<T>`

A thread that gives a result. `Thread.Spawn` makes one.

```nz-api
import std.threading.ThreadHandle;
```

| Member | Signature | Description |
|---|---|---|
| `Join` | `T Join()` | Waits for the thread and gives its result. It ends the handle: only a variable the code owns can be joined, and only once. A handle dropped without `Join()` waits for its thread at the drop. |
| `Dispose` | `void Dispose()` | Waits for the thread, as dropping the handle does. |

#### `RunningThread`

A thread that gives no result. `Thread.Start` makes one.

```nz-api
import std.threading.RunningThread;
```

| Member | Signature | Description |
|---|---|---|
| `Join` | `void Join()` | Waits for the thread. It ends the handle, as `ThreadHandle<T>.Join()` does; a handle dropped without `Join()` waits for its thread at the drop. |
| `Dispose` | `void Dispose()` | Waits for the thread, as dropping the handle does. |

#### `Mutex<T>`

Owns a value that one thread at a time reaches. Share it between threads with `Arc<Mutex<T>>`.

```nz-api
import std.threading.Mutex;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new Mutex<T>(T value)` | Moves the value in. |
| `Lock` | `MutexGuard<T> Lock()` | Waits until no other thread holds the mutex. The guard's `value` (`ref T`) reaches the value, and dropping the guard unlocks. Locking again on the thread that holds it stops the program. |
| `Dispose` | `void Dispose()` | Frees the lock; the value is dropped with the mutex. |

#### `MutexGuard<T>`

The value of a locked `Mutex<T>`. It stays on the thread that locked.

```nz-api
import std.threading.MutexGuard;
```

| Member | Signature | Description |
|---|---|---|
| `value` | `ref T value` | The value: read through any guard, written through a `mut` one. |
| `Dispose` | `void Dispose()` | Unlocks the mutex, as dropping the guard does. |

#### `RwLock<T>`

Owns a value that many threads read at once, or one thread changes. Share it between threads with `Arc<RwLock<T>>`.

```nz-api
import std.threading.RwLock;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new RwLock<T>(T value)` | Moves the value in. |
| `Read` | `RwLockReadGuard<T> Read()` | Waits until no thread writes; the guard's `value` (`in T`) reads the value. |
| `Write` | `RwLockWriteGuard<T> Write()` | Waits until no thread reads or writes; the guard's `value` (`ref T`) changes the value. Writing on a thread that reads or writes the lock already stops the program. |
| `Dispose` | `void Dispose()` | Frees the lock; the value is dropped with the lock. |

#### `RwLockReadGuard<T>`

The value of an `RwLock<T>` locked for reading. Other threads may read it at the same time.

```nz-api
import std.threading.RwLockReadGuard;
```

| Member | Signature | Description |
|---|---|---|
| `value` | `in T value` | The value, for reading. |
| `Dispose` | `void Dispose()` | Ends this read, as dropping the guard does. |

#### `RwLockWriteGuard<T>`

The value of an `RwLock<T>` locked for writing.

```nz-api
import std.threading.RwLockWriteGuard;
```

| Member | Signature | Description |
|---|---|---|
| `value` | `ref T value` | The value: read through any guard, written through a `mut` one. |
| `Dispose` | `void Dispose()` | Unlocks the `RwLock<T>`, as dropping the guard does. |

### Package `std.async`

Tasks of `async` functions and the loop that runs them, on one thread. See [7.1](07-concurrency-and-parallel-programming.md#71-concurrency). A task has no `.Result` and no `.Wait()`: write `await`, or `loop.Run(task)`.

#### `Task<T>`

The task of an `async` function: `Task` for one that gives no result, `Task<T>` for one that gives a `T`. A task runs when it is awaited or run by a loop, moves and is never copied, and dropping it before it finished cancels it.

```nz-api
import std.async.Task;
```

| Member | Signature | Description |
|---|---|---|
| `Delay` (static) | `Task Delay(int)` | Waits at least the given number of milliseconds; a negative time waits no time. |
| `Yield` (static) | `Task Yield()` | Lets the other waiting tasks run once. |
| `Join` (static) | `Task<(A, B)> Join(Task<A>, Task<B>)` | Runs two tasks at the same time and finishes when both are done, with both results as a tuple (a task without a result adds nothing to it). When one throws, the other is cancelled. Written right after `await` or as the task of `loop.Run`. |
| `Spawn` (static) | `TaskHandle<T> Spawn(Task<T>)` | Moves the task into one heap block that the loop of this `async` function runs beside it, and gives its handle. The task may not borrow. |
| `WhenAll` (static) | `Task<List<T>> WhenAll(List<TaskHandle<T>>)` | Waits for every handle of the list and gives their results in its order. The first exception in the order of the list cancels the other tasks. Written right after `await` or as the task of `loop.Run`. |
| `WhenAny` (static) | `Task<(int, T)> WhenAny(List<TaskHandle<T>>)` | Waits for the first task of the list to finish and gives its index and its result; the other tasks go on, detached. An empty list throws `ArgumentException`. Written right after `await` or as the task of `loop.Run`. |
| `Timeout` (static) | `Task<T> Timeout(Task<T>, int)` | Waits for the task (or a handle) at most the given number of milliseconds and gives its result; when the time runs out first, the task is cancelled and `TimeoutException` is thrown. Written right after `await` or as the task of `loop.Run`. |

#### `TaskHandle<T>`

The handle of a spawned task: `TaskHandle` for one that gives no result, `TaskHandle<T>` for one that gives a `T`. `await h` gives the result; dropping the handle leaves the task running (detached). It moves and is never copied.

```nz-api
import std.async.TaskHandle;
```

| Member | Signature | Description |
|---|---|---|
| `Cancel` | `void Cancel()` | Cancels the task: it leaves from where it waits, running its drops and `finally` blocks. It ends the handle. |

#### `EventLoop`

Runs tasks on one thread, in order. There is no global loop: a loop is a value, which moves and is never copied.

```nz-api
import std.async.EventLoop;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new EventLoop()` | A loop with no task. |
| `Run` | `T Run(Task<T>)` | Runs the task, and the tasks it waits for and the tasks spawned on the loop, until it finished, and gives its result. Between two polls the loop sleeps until the earliest timer of its tasks. |
| `Spawn` | `TaskHandle<T> Spawn(Task<T>)` | Moves the task into one heap block that the loop runs during each `Run`, and gives its handle. Dropping the loop cancels the spawned tasks still running, newest first. |

### Package `std.interop`

#### `NativeMemory`

```nz-api
import std.interop.NativeMemory;
```

| Member | Signature | Description |
|---|---|---|
| `Alloc` (static) | `void* Alloc(nuint)` |  |
| `AllocZeroed` (static) | `void* AllocZeroed(nuint, nuint)` |  |
| `Realloc` (static) | `void* Realloc(void*, nuint)` |  |
| `Free` (static) | `void Free(void*)` |  |
| `Copy` (static) | `void Copy(void*, void*, nuint)` |  |
| `Clear` (static) | `void Clear(void*, nuint)` |  |

#### `Volatile`

```nz-api
import std.interop.Volatile;
```

| Member | Signature | Description |
|---|---|---|
| `Read` (static) | `T Read(T*)` |  |
| `Write` (static) | `void Write(T*, T)` |  |

#### `StructLayout`

```nz-api
import std.interop.StructLayout;
```

| Member | Signature | Description |
|---|---|---|

#### `LayoutKind`

```nz-api
import std.interop.LayoutKind;
```

| Member | Signature | Description |
|---|---|---|

#### `FieldOffset`

```nz-api
import std.interop.FieldOffset;
```

| Member | Signature | Description |
|---|---|---|

#### `Link`

```nz-api
import std.interop.Link;
```

| Member | Signature | Description |
|---|---|---|

#### `Export`

```nz-api
import std.interop.Export;
```

| Member | Signature | Description |
|---|---|---|

#### `Import`

```nz-api
import std.interop.Import;
```

| Member | Signature | Description |
|---|---|---|

### Package `std.text`

#### `StringBuilder`

A string built piece by piece.

```nz-api
import std.text.StringBuilder;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new StringBuilder()`<br>`new StringBuilder(string value)`<br>`new StringBuilder(int capacity)` | An empty builder, one holding the string, or an empty one with room for `capacity` bytes. |
| `Append` | `StringBuilder Append(string)`<br>`StringBuilder Append(bool)`<br>`StringBuilder Append(char)`<br>`StringBuilder Append(sbyte)`<br>`StringBuilder Append(byte)`<br>`StringBuilder Append(short)`<br>`StringBuilder Append(ushort)`<br>`StringBuilder Append(int)`<br>`StringBuilder Append(uint)`<br>`StringBuilder Append(long)`<br>`StringBuilder Append(ulong)`<br>`StringBuilder Append(nint)`<br>`StringBuilder Append(nuint)`<br>`StringBuilder Append(float)`<br>`StringBuilder Append(double)`<br>`StringBuilder Append(string?)` | Appends the value as an interpolation hole prints it; null appends nothing. |
| `AppendLine` | `StringBuilder AppendLine()`<br>`StringBuilder AppendLine(string)`<br>`StringBuilder AppendLine(string?)` | Appends the string (if any) and `Environment.NewLine`. |
| `Clear` | `StringBuilder Clear()` | Removes everything; the room is kept. |
| `Length` | `int Length { get; }` | The length in UTF-8 bytes. |
| `ToString` | `string ToString()` | The text, as a new string. |

#### `Encoding`

Text encodings: `Encoding.UTF8`.

```nz-api
import std.text.Encoding;
```

| Member | Signature | Description |
|---|---|---|
| `UTF8.GetBytes` (static) | `byte[] GetBytes(string)` | The string's UTF-8 bytes, as a new array. |
| `UTF8.GetString` (static) | `string GetString(byte[])`<br>`string GetString(byte[], int, int)` | The bytes decoded as UTF-8 (invalid sequences become U+FFFD), as a new string. |
| `UTF8.GetByteCount` (static) | `int GetByteCount(string)` | The number of UTF-8 bytes of the string. |

### Package `std.diagnostics`

#### `Process`

A program this program starts: its arguments, environment, working folder, input, output and exit status.

```nz-api
import std.diagnostics.Process;
```

| Member | Signature | Description |
|---|---|---|
| constructor | `new Process(string fileName)`<br>`new Process(string fileName, string[] arguments)` | A program to start: a path, or a name looked up on `PATH`, and its arguments, each passed as it is (no shell). |
| `AddArgument` | `void AddArgument(string)` | Adds an argument after the others. |
| `SetWorkingDirectory` | `void SetWorkingDirectory(string?)` | The folder the program starts in; null (the default) is this program's current folder. |
| `SetEnvironmentVariable` | `void SetEnvironmentVariable(string, string?)` | Sets a variable of the program's environment, which is otherwise this program's; null removes it. |
| `SetStandardInput` | `void SetStandardInput(string?)` | The program reads this text and then the end of its input; null (the default) gives it this program's standard input. |
| `RedirectStandardOutput` | `void RedirectStandardOutput()` | Captures the program's standard output for `ReadStandardOutput` instead of sharing this program's. |
| `RedirectStandardError` | `void RedirectStandardError()` | Captures the program's standard error for `ReadStandardError` instead of sharing this program's. |
| `Start` | `void Start()` | Starts the program; `FileNotFoundException` when it is not found, `DirectoryNotFoundException` for a missing working folder. |
| `TryStart` | `bool TryStart()` | `Start` without an exception: whether the program started. |
| `WaitForExit` | `void WaitForExit()` | Feeds the input, captures the outputs and waits until the program has exited. |
| `Kill` | `void Kill()` | Ends the program at once; nothing when it has exited. |
| `HasExited` | `bool HasExited { get; }` | Whether the program has exited, without waiting. |
| `ExitCode` | `int ExitCode { get; }` | The status the program exited with (128 and the signal number when a signal ended it); `InvalidOperationException` before it has exited. |
| `Id` | `int Id { get; }` | The program's process id. |
| `ReadStandardOutput` | `string ReadStandardOutput()` | Waits for the program to exit, then its captured standard output as a new string. |
| `ReadStandardError` | `string ReadStandardError()` | Waits for the program to exit, then its captured standard error as a new string. |
| `Run` (static) | `Process Run(string, string[])` | Starts the program with both outputs captured and waits for it to exit. |

### Package `std.buffers.binary`

#### `BinaryPrimitives`

Byte order: `ReverseEndianness`.

```nz-api
import std.buffers.binary.BinaryPrimitives;
```

| Member | Signature | Description |
|---|---|---|
| `ReverseEndianness` (static) | `int ReverseEndianness(int)`<br>`sbyte ReverseEndianness(sbyte)`<br>`byte ReverseEndianness(byte)`<br>`short ReverseEndianness(short)`<br>`ushort ReverseEndianness(ushort)`<br>`uint ReverseEndianness(uint)`<br>`long ReverseEndianness(long)`<br>`ulong ReverseEndianness(ulong)` | The value with its bytes in the other order. |

### Package `std`

#### `Environment`

The process: arguments, exit status, environment variables.

```nz-api
import std.Environment;
```

| Member | Signature | Description |
|---|---|---|
| `GetCommandLineArgs` (static) | `string[] GetCommandLineArgs()` | The program's path, then its arguments, as a new array. |
| `Exit` (static) | `void Exit(int)` | Ends the process with the status at once, as `Abort` does: no drops, no `defer`. |
| `ExitCode` (static) | `int ExitCode { get; set; }` | The status a normal return from `void Main` exits with; `int Main`'s result wins. |
| `NewLine` (static) | `string NewLine { get; }` | `\n`. |
| `GetEnvironmentVariable` (static) | `string? GetEnvironmentVariable(string)` | The variable's value, or `null` when it is not set. |
| `GetEnvironmentVariableNames` (static) | `string[] GetEnvironmentVariableNames()` | The names of the process's environment variables, sorted ordinally. |
| `SetEnvironmentVariable` (static) | `void SetEnvironmentVariable(string, string?)` | Sets the variable for this process and the programs it starts from now on; a null or empty `value` removes it. |

#### `Math`

Numeric functions and constants.

```nz-api
import std.Math;
```

| Member | Signature | Description |
|---|---|---|
| `Abs` (static) | `int Abs(int)`<br>`sbyte Abs(sbyte)`<br>`short Abs(short)`<br>`long Abs(long)`<br>`nint Abs(nint)`<br>`float Abs(float)`<br>`double Abs(double)`<br>`decimal Abs(decimal)` | The absolute value; the minimum value of a signed integer type throws `OverflowException`. |
| `Max` (static) | `int Max(int, int)`<br>`sbyte Max(sbyte, sbyte)`<br>`byte Max(byte, byte)`<br>`short Max(short, short)`<br>`ushort Max(ushort, ushort)`<br>`uint Max(uint, uint)`<br>`long Max(long, long)`<br>`ulong Max(ulong, ulong)`<br>`nint Max(nint, nint)`<br>`nuint Max(nuint, nuint)`<br>`float Max(float, float)`<br>`double Max(double, double)`<br>`decimal Max(decimal, decimal)` | The larger of two numbers; NaN if either is NaN. |
| `Min` (static) | `int Min(int, int)`<br>`sbyte Min(sbyte, sbyte)`<br>`byte Min(byte, byte)`<br>`short Min(short, short)`<br>`ushort Min(ushort, ushort)`<br>`uint Min(uint, uint)`<br>`long Min(long, long)`<br>`ulong Min(ulong, ulong)`<br>`nint Min(nint, nint)`<br>`nuint Min(nuint, nuint)`<br>`float Min(float, float)`<br>`double Min(double, double)`<br>`decimal Min(decimal, decimal)` | The smaller of two numbers; NaN if either is NaN. |
| `Clamp` (static) | `int Clamp(int, int, int)`<br>`sbyte Clamp(sbyte, sbyte, sbyte)`<br>`byte Clamp(byte, byte, byte)`<br>`short Clamp(short, short, short)`<br>`ushort Clamp(ushort, ushort, ushort)`<br>`uint Clamp(uint, uint, uint)`<br>`long Clamp(long, long, long)`<br>`ulong Clamp(ulong, ulong, ulong)`<br>`nint Clamp(nint, nint, nint)`<br>`nuint Clamp(nuint, nuint, nuint)`<br>`float Clamp(float, float, float)`<br>`double Clamp(double, double, double)` | The value limited to `min`..`max`; `min > max` throws `ArgumentException`. |
| `Sign` (static) | `int Sign(int)`<br>`int Sign(sbyte)`<br>`int Sign(short)`<br>`int Sign(long)`<br>`int Sign(nint)`<br>`int Sign(float)`<br>`int Sign(double)` | -1, 0 or 1; NaN throws `ArithmeticException`. |
| `Sqrt` (static) | `double Sqrt(double)` | The square root. |
| `Pow` (static) | `double Pow(double, double)` | `x` raised to the power `y`. |
| `Floor` (static) | `double Floor(double)`<br>`decimal Floor(decimal)` | The largest integral value not above. |
| `Ceiling` (static) | `double Ceiling(double)`<br>`decimal Ceiling(decimal)` | The smallest integral value not below. |
| `Truncate` (static) | `double Truncate(double)`<br>`decimal Truncate(decimal)` | The integral part. |
| `Round` (static) | `double Round(double)`<br>`double Round(double, int)`<br>`decimal Round(decimal)`<br>`decimal Round(decimal, int)` | Rounded to the nearest (with `digits` decimals, 0 to 15 for `double` and 0 to 28 for `decimal`); a half rounds to even. |
| `Log` (static) | `double Log(double)` | The natural logarithm. |
| `Log2` (static) | `double Log2(double)` | The base 2 logarithm. |
| `Log10` (static) | `double Log10(double)` | The base 10 logarithm. |
| `Exp` (static) | `double Exp(double)` | `e` raised to the power. |
| `Sin` (static) | `double Sin(double)` | The sine of an angle in radians. |
| `Cos` (static) | `double Cos(double)` | The cosine of an angle in radians. |
| `Tan` (static) | `double Tan(double)` | The tangent of an angle in radians. |
| `Atan2` (static) | `double Atan2(double, double)` | The angle whose tangent is `y / x`. |
| `PI` (static) | `double PI { get; }` | π (a read-only value). |
| `E` (static) | `double E { get; }` | e (a read-only value). |
| `Tau` (static) | `double Tau { get; }` | 2π (a read-only value). |

#### `StringComparison`

```nz-api
import std.StringComparison;
```

| Member | Signature | Description |
|---|---|---|
| `CurrentCulture` | `= 0` | |
| `CurrentCultureIgnoreCase` | `= 1` | |
| `InvariantCulture` | `= 2` | |
| `InvariantCultureIgnoreCase` | `= 3` | |
| `Ordinal` | `= 4` | |
| `OrdinalIgnoreCase` | `= 5` | |

#### `StringSplitOptions`

```nz-api
import std.StringSplitOptions;
```

| Member | Signature | Description |
|---|---|---|
| `None` | `= 0` | |
| `RemoveEmptyEntries` | `= 1` | |
| `TrimEntries` | `= 2` | |

#### `BitConverter`

Values to and from bytes, in the host byte order.

```nz-api
import std.BitConverter;
```

| Member | Signature | Description |
|---|---|---|
| `ToBoolean` (static) | `bool ToBoolean(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToInt16` (static) | `short ToInt16(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToUInt16` (static) | `ushort ToUInt16(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToInt32` (static) | `int ToInt32(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToUInt32` (static) | `uint ToUInt32(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToInt64` (static) | `long ToInt64(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToUInt64` (static) | `ulong ToUInt64(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToSingle` (static) | `float ToSingle(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `ToDouble` (static) | `double ToDouble(byte[], int)` | The value stored at `startIndex`, in the host byte order (little-endian). |
| `GetBytes` (static) | `byte[] GetBytes(int)`<br>`byte[] GetBytes(bool)`<br>`byte[] GetBytes(short)`<br>`byte[] GetBytes(ushort)`<br>`byte[] GetBytes(uint)`<br>`byte[] GetBytes(long)`<br>`byte[] GetBytes(ulong)`<br>`byte[] GetBytes(float)`<br>`byte[] GetBytes(double)` | The value's bytes in the host byte order, as a new array; a `char` is refused (an NZ `char` is no UTF-16 unit: write `(ushort)c`). |
| `IsLittleEndian` (static) | `bool IsLittleEndian { get; }` | `true` on every NZ target (a big-endian build stops at compile time). |

### Package `std.core`

The interfaces the language uses and the types every program has. They are visible in every program without an `import`; a program's own type of the same name hides one. The core library of a program built with `--no-runtime` is described in [23.1](23-serialization-and-interoperability.md#programs-without-the-runtime-nz-bare).

#### `IDisposable`

A value with a cleanup of its own.

| Member | Signature | Description |
|---|---|---|
| `Dispose` | `void Dispose()` | Runs once when the value is dropped (at the end of its scope or `using`, when it is replaced, or when what holds it is dropped), before its fields are dropped. |

#### `IComparable<T>`

A type whose values have an order. The integer types, `char` and `string` implement it.

| Member | Signature | Description |
|---|---|---|
| `CompareTo` | `int CompareTo(in T)` | Negative, zero or positive as this value comes before, with or after the other one. |

#### `ICloneable<T>`

A type with an explicit copy. `[#Clone]` writes `Clone()`; a type that writes its own implements this interface.

| Member | Signature | Description |
|---|---|---|
| `Clone` | `T Clone()` | A new value that owns copies of everything this one owns. |

#### `IEquatable<T>`

A type with a value equality of its own. `[#Equals]` writes `Equals` with `==` and `!=`; a type that writes its own `Equals` implements this interface.

| Member | Signature | Description |
|---|---|---|
| `Equals` | `bool Equals(in T)` | Whether the two values are equal. |

#### `IFormattable`

A type with a text of its own. `[#Format]` writes `ToString`; a type that writes its own implements this interface.

| Member | Signature | Description |
|---|---|---|
| `ToString` | `string ToString()` | The text of the value, which an interpolation, a `+` with a string and `Console.WriteLine` use. |

#### `Box<T>`

A value on the heap with one owner. It moves as a pointer; a struct that holds itself goes through a box. See [15.12](15-memory-management.md#1512-boxes-boxt).

| Member | Signature | Description |
|---|---|---|
| constructor | `new Box<T>(T value)` | Moves the value in. A struct written `new T(...)` or `new T { ... }` as the argument is built in the box, never on the stack. |
| `value` | `T value` | The value as a place: read, written, lent with `in` or `ref`. The box drops it when its owner drops the box. |

#### `Type`

A type named at run time: `typeof(T)` gives one. It is plain data that copies, and `==` compares the types named. There is no reflection beyond the names.

| Member | Signature | Description |
|---|---|---|
| `Name` | `string Name { get; }` | The type as written without its package: `List<string>`. |
| `FullName` | `string FullName { get; }` | The type with the package of each declared type: `std.collections.List<string>`. |
| `ToString` | `string ToString()` | `FullName`. |
<!-- /GEN -->

### Package `std.result`

`Result<T, E>`, `Ok<T>` and `Err<E>` are written in NZ code. A file that uses them imports them (`import std.result.{Result, Ok, Err};` or `import std.result.*;`); without the import their names are unknown, and the message names the import. The standard library itself does not use them: its members throw, or have a `Try` form. They are described with the errors chapter, section [6.2](06-exceptions-and-error-handling.md#62-handling-errors).

### `Mem` of package `std.memory`

`Mem` is written in NZ code, like `Result`. It moves a value out of a `ref` place and puts another in at the same moment, so the place never lacks a value; see [Ownership: Moving out of a field](+/Ownership.md#moving-out-of-a-field).

```nz-api
import std.memory.Mem;
```

| Member | Signature | Description |
|---|---|---|
| `Swap` (static) | `void Swap<T>(ref T a, ref T b)` | Swaps the values of `a` and `b`. |
| `Replace` (static) | `T Replace<T>(ref T place, T value)` | Puts `value` in `place` and gives back the value it held. |
| `Take` (static) | `T? Take<T>(ref T? place)` | Leaves `place` null and gives back the value it held. |

Previous: [25. Ecosystem and frameworks](25-ecosystem-and-frameworks.md#25-ecosystem-and-frameworks) · [Contents](README.md) · Next: [Appendix B. Current behavior notes](appendix-b-current-behavior.md#appendix-b-current-behavior-notes)
