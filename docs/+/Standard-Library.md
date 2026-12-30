# Standard Library

This page explains the rules that hold for every member of NZ's standard library. The full member list is generated from the compiler's table in [Appendix A of the guide](../appendix-a-standard-library.md#appendix-a-standard-library-reference).

## Packages

The library is split into packages: `std`, `std.io`, `std.collections`, `std.text`, `std.text.regularexpressions`, `std.buffers.binary`, `std.diagnostics`, `std.time`, `std.threading`, `std.commandline`, `std.net` and `std.net.http`. `Console` is in `std.io` (`import std.io.Console;`).

| Package | Types |
|---|---|
| `std` | `Environment`, `Math`, `Random`, `BitConverter`, `StringComparison`, `StringSplitOptions` |
| `std.io` | `Console`, `File`, `Path`, `Directory` |
| `std.collections` | `List<T>`, `Dictionary<TKey,TValue>`, `KeyValuePair<TKey,TValue>`, `HashSet<T>`, `Stack<T>`, `Queue<T>` |
| `std.text` | `StringBuilder`, `Encoding` |
| `std.buffers.binary` | `BinaryPrimitives` |
| `std.diag`, `std.memory` | `Diag`; `Shared<T>`, `Arc<T>`, `WeakReference<T>`, `Cell<T>`, `RefCell<T>`, `Mem` |
| `std.diagnostics` | `Process` |
| `std.time`, `std.threading` | `TimeSpan`, `DateTime`, `DayOfWeek`, `Stopwatch`; `Thread` (`Sleep`, `Spawn`, `Start`), `ThreadHandle<T>`, `RunningThread`, `Mutex<T>`, `RwLock<T>` and their guards |
| `std.text.regularexpressions` | `Regex`, `RegexOptions`, `Match`, `Group`, `RegexParseException` |
| `std.commandline` | `ArgumentParser`, `ParsedArguments`, `CommandLineException` |
| `std.net` | `TcpClient`, `TcpListener`, `TlsClient`, `Dns`, `IPEndPoint`, `SocketException`, `SocketError`, `TlsException`, `TlsError`, `TlsProtocol`, `AddressFamily`, `SocketShutdown` |
| `std.net.http` | `HttpClient`, `HttpServer`, `HttpRequest`, `HttpResponse`, `HttpHeaders`, `HttpRequestException`, `HttpRequestError`, `UriFormatException`, `HttpParser`, `HttpLimits`, `HttpHeadResult`, `HttpFraming`, `ChunkedDecoder` |

`Random` and the types of `std.time`, `std.threading`, `std.text.regularexpressions`, `std.commandline`, `std.net` and `std.net.http` are written in NZ. [Chapter 22](../22-file-system-and-os-interaction.md#22-file-system-and-os-interaction) describes the time types, the command-line parser, `Process` and the file and folder members; [chapter 13](../13-regular-expressions.md#13-regular-expressions) describes the regular expressions; [chapter 21](../21-networking-fundamentals.md#21-networking-fundamentals) describes the sockets, TLS and HTTP.

A type is visible after it is imported (`import std.io.File;`, or a whole package with `import std.collections.*;`). The keyword types (`string`, `char`, `int`, `double`, ...) need no import; their members (`s.Substring(1)`, `int.Parse(s)`, `char.IsDigit(c)`) work.

## When something fails

A failure that a program can expect is an exception that `catch` takes. Every member of the standard library that can fail throws one:

| Members | Exceptions |
|---|---|
| `File`, `Directory`, `Path.GetFullPath` | `FileNotFoundException`, `DirectoryNotFoundException`, `UnauthorizedAccessException`, `PathTooLongException`, `IOException`, `ArgumentException`, `NotSupportedException` |
| `Process` | the same, and `InvalidOperationException` |
| `int.Parse` and the other `Parse` members | `FormatException`, `OverflowException` |
| `Substring`, `IndexOf`, `PadLeft`, `PadRight`, `s[a..b]`, `^n`, `CharAt` | `ArgumentOutOfRangeException`; `s[i]` and `CharAt` outside the text: `IndexOutOfRangeException` |
| `Contains`, `StartsWith`, `EndsWith`, `Equals`, `string.Compare` with a `StringComparison`, `Replace`, `Split` | `ArgumentException`, `NotSupportedException` |
| `List<T>.RemoveAt`, `TakeAt` and `Insert`; a negative capacity given to `new List<T>`, `new Stack<T>`, `new Queue<T>` or `new StringBuilder` | `ArgumentOutOfRangeException` |
| `Stack<T>.Pop` and `Peek`, `Queue<T>.Dequeue` and `Peek` of an empty one | `InvalidOperationException` |
| `d[key]` of a key a `Dictionary` does not hold; `d.Add(key, value)` of a key it holds | `KeyNotFoundException`; `ArgumentException` |
| `await Task.Timeout(task, ms)` when the time runs out; `await Task.WhenAny` of an empty list | `TimeoutException`; `ArgumentException` |
| `Math.Abs`, `Math.Clamp`, `Math.Sign`, `Math.Round` | `OverflowException`, `ArgumentException`, `ArithmeticException`, `ArgumentOutOfRangeException` |
| `Random.Next`, `NextInt64` when the upper bound is less than the lower one | `ArgumentOutOfRangeException` |
| `Encoding.UTF8.GetString`, `BitConverter` | `ArgumentOutOfRangeException`, `ArgumentException` |
| `new T[n]` with a negative `n` | `OverflowException` |
| `DateTime` | `ArgumentOutOfRangeException`, `FormatException` |
| `new Regex` | `RegexParseException` |
| `ArgumentParser.Parse` and the typed reads of its values | `CommandLineException` (both are an `ArgumentException`) |
| `TcpClient`, `TcpListener`, `Dns` | `SocketException` (an `IOException`) |
| `TlsClient` | `TlsException` and `SocketException` (both an `IOException`) |
| `HttpClient` | `HttpRequestException` (an `IOException`), `UriFormatException`, `NotSupportedException` for a scheme other than `http://` and `https://` |

[Chapter 22](../22-file-system-and-os-interaction.md#failures-are-exceptions) shows the file members. When nothing catches it, a failure stops the program: it writes `nz: <ExceptionType>: <the exception's standard message>` to standard error and exits with status 1, as `Abort` does (no drops, no `defer`). For example:

```
nz: FileNotFoundException: Could not find file '/home/me/data.txt'.
nz: KeyNotFoundException: The given key 'x' was not present in the dictionary.
nz: ArgumentOutOfRangeException: Index was out of range. Must be non-negative and less than the size of the collection. (Parameter 'index')
```

(the last from `list.RemoveAt(9)`). A `catch` takes the same exception with the same message:

```nz output="Index was out of range. Must be non-negative and less than the size of the collection. (Parameter 'index')\nThe given key 'x' was not present in the dictionary.\nStack empty.\n"
package main;

import std.io.Console;
import std.collections.List;
import std.collections.Dictionary;
import std.collections.Stack;

void Main(string[] args) {
    mut var list = new List<int>();
    try {
        list.RemoveAt(9);
    } catch (ArgumentOutOfRangeException e) {
        Console.WriteLine(e.Message);
    }
    var d = new Dictionary<string, int>();
    try {
        Console.WriteLine(d["x"]);
    } catch (KeyNotFoundException e) {
        Console.WriteLine(e.Message);
    }
    mut var stack = new Stack<string>();
    try {
        Console.WriteLine(stack.Pop());
    } catch (InvalidOperationException e) {
        Console.WriteLine(e.Message);
    }
}
```

Some failures have NZ's own text:

- the indexer of an array or a list (`xs[9]`, `list[9]`): `nz: index out of range`;
- a string position inside a multi-byte character: `nz: ArgumentOutOfRangeException: Index is inside a UTF-8 sequence. (Parameter 'startIndex')` (or the member's own parameter);
- the indexer of a string (`s[9]`) throws `IndexOutOfRangeException` with its standard text: `nz: IndexOutOfRangeException: Index was outside the bounds of the array.`;
- a culture `StringComparison` value (`CurrentCulture`, `InvariantCulture`, ...), which NZ does not support;
- `File.ReadAllText`/`ReadAllLines` of a file with a UTF-16 or UTF-32 byte order mark: `nz: NotSupportedException: The file '...' starts with a UTF-16 or UTF-32 byte order mark; File.ReadAllText reads UTF-8 only.`

Messages name full paths: a relative path in the program shows as the full path from the working directory, so a documented example that prints such a message uses an absolute path. A program avoids the stop by catching the exception, or by checking first: `File.Exists(path)`, `d.ContainsKey(k)`, `int.TryParse(s, out int n)`. The members that read a value also have a form with an `out` parameter that returns `false` instead of throwing: `int.TryParse(s, out int n)` and the same for every number type, `File.TryReadAllText(path, out string text)`, and the same for `TryReadAllLines`, `TryReadAllBytes` and `Directory.TryGetFiles`; `DateTime.TryParse(s, out DateTime d)`, `Regex.TryCreate(pattern, options, out Regex? regex)`, `ArgumentParser.TryParse(in args, out ParsedArguments? parsed, out string error)`, `d.TryGetValue(k, out V value)`, `stack.TryPop(out T item)`, `stack.TryPeek(out T item)`, `queue.TryDequeue(out T item)`, `queue.TryPeek(out T item)`, `T.TryFromJson(json, out T? value)`, `Process.TryStart()`, `TcpClient.TryConnect(host, port, out SocketError error)`, `TcpListener.TryAcceptTcpClient(out TcpClient? client)` and `Dns.TryGetHostAddresses(host, out string[] addresses)` work the same way. No member of the standard library returns a `Result`: `Result`, `Ok` and `Err` are a library type for a program's own functions (section [6.2](../06-exceptions-and-error-handling.md#62-handling-errors) of the guide).

`d.TryGetValue(k, out int v)` returns whether the key is present and writes a copy of its value to `v`; for a missing key `v` gets the zero value of the type (`0`, `false`, `""`, null). The `Try` members of `Stack<T>` and `Queue<T>` work the same way. Because a failed call writes the zero value, a type without one (a class, an interface, a collection, or a struct that holds one) is refused: make the element or value type optional (`Queue<Job?>`, then `out Job? job`), or test `Count` or `ContainsKey` first.

```nz output="42\n0\n7\nFalse 0\n"
package main;

import std.io.Console;
import std.collections.Dictionary;

void Main(string[] args) {
    if (int.TryParse("42", out int n)) {
        Console.WriteLine(n);
    }
    if (!int.TryParse("forty-two", out int m)) {
        Console.WriteLine(m);
    }
    mut var ages = new Dictionary<string, int>();
    ages["ann"] = 7;
    if (ages.TryGetValue("ann", out int age)) {
        Console.WriteLine(age);
    }
    bool found = ages.TryGetValue("bob", out int other);
    Console.WriteLine($"{found} {other}");
}
```

## Who owns a result

- A string, array, list or other object a member returns is new: the caller owns it, and changing it never changes the argument (`Substring`, `Split`, `ToArray`, `File.ReadAllBytes`).
- `StringBuilder.Append` returns the builder itself, so `sb.Append("a").Append(1);` works; the result may be called on again or ignored, not stored (it would be a second owner).
- A collection owns what it holds. `list.Add(x)` and `d[k] = v` move the value in; `RemoveAt`, `Remove`, `Clear` and replacing a value drop what they take out; `TakeAt(index)` removes an element and gives it to the caller.
- The value of a store may not remove from the collection it stores into: `a[2] = a.TakeAt(0);` is an error (NZ2800), as the element could be gone. Take the value first: `int first = a.TakeAt(0);`, then `a[1] = first;`.
- Two collections are not compared with `==` or `!=` (NZ1990): compare `Count`, then the elements. `== null` works on an optional collection, and a type with `[#Equals]` compares a list field by its elements.
- `foreach` borrows: the loop variable cannot be moved out, and the collection cannot change while the loop runs (`collection is borrowed by the loop`). Over a `Dictionary` the variable is a `KeyValuePair` that lends the entry where it is stored, for reading; read `kv.Key` and `kv.Value` inside the loop. The variable of a plain loop only reads its element (NZ4913); over an array, a list or a span, `foreach (ref var x in c)` lends each element for writing. A dictionary has no `ref` loop: write `foreach (var k in d.Keys)` and change `d[k]` (see [Changing the values of a dictionary](Ownership.md#changing-the-values-of-a-dictionary)).
- `TryGetValue` and `GetValueOrDefault` copy a value out, so they need values that are copied (numbers, `bool`, `char`, enums, strings, `[#Copy]` types, and optionals of those). For values that move use `ContainsKey` and the indexer. `GetValueOrDefault(key)` also needs a type whose zero is a value (numbers, `bool`, `char`, `string`, optionals, enums, and `[#Copy]` structs of those): for a `string` value a missing key gives `""`, because an NZ `string` is never null; a `string?` value gives null. Use `TryGetValue`, which returns whether the key is present, when you need to tell a missing key from an empty string.
- `GetOrAdd(key, value)` gives the key's value and adds the pair first when the key is missing, in one lookup. When it adds the pair, the dictionary keeps a copy of the key and of the value; the caller keeps its own. Read as a value, its result is a copy, so it needs values that are copied, as `TryGetValue` does (see [Get or insert](Ownership.md#get-or-insert-getoradd)).
- `KeyValuePair` needs no import for `foreach (var kv in d)`; to write the type out (`foreach (KeyValuePair<string, int> kv in d)`) import it.

## Strings: positions are bytes

A UTF-8 text has two units. A byte is one element of the stored text; a character (a Unicode scalar value, an NZ `char`) is one to four bytes: `a` is one byte, `é` two, `€` three. The two count the same text differently (`"aé€"` is 6 bytes and 3 characters), so a language is easiest to use when each member speaks one unit and says which.

In NZ the unit of a string is the byte. `Length` and every position count bytes: `IndexOf`, `Substring`, `PadLeft`, `PadRight`, ranges `s[a..b]`, and `s[i]`. For ASCII text a byte is a character; for other text a character takes several bytes (`"été".PadRight(8)` adds 3 spaces, because the string is 5 bytes long), as `examples/pe_info` shows for a non-ASCII section name.

- `s[i]` is the `byte` at offset `i`. It throws `IndexOutOfRangeException` only for an index outside the text, never for one inside a character.
- Characters are read where the code asks for them. `foreach (char c in s.Chars())` walks the characters. `s.CharAt(i)` is the character that starts at byte `i`, and `s.CharAt(i, out int next)` also gives the offset just past it, so `char c = s.CharAt(i, out i);` steps from one character to the next. An offset inside a character names no character: `CharAt` throws `ArgumentOutOfRangeException` there.
- `foreach (byte b in s.Bytes())` walks the bytes.
- `foreach` does not walk a string itself (`foreach (char c in s)` is NZ4740): the loop names its unit. `Chars()` and `Bytes()` read the text where it is and make no array, so they are written only as the collection of a `foreach` (NZ4741 elsewhere); `s.ToCharArray()` makes a new array of the characters.
- `c.Utf8SequenceLength` is the number of bytes a `char` takes (1 to 4, as .NET's `Rune.Utf8SequenceLength`).

```nz fragment output="0 a 1\n1 é 3\n3 € 6\n3 chars, 6 bytes, first byte 97\n"
string s = "aé€";
mut int i = 0;
while (i < s.Length) {
    int at = i;
    char c = s.CharAt(i, out i);
    Console.WriteLine($"{at} {c} {i}");
}
mut int chars = 0;
foreach (char c in s.Chars()) {
    chars++;
}
Console.WriteLine($"{chars} chars, {s.Length} bytes, first byte {s[0]}");
```

A byte prints as a number, as any `byte` does: `Console.WriteLine(s[0])` prints `97` here; write `s.CharAt(0)` for the character. A byte compared with an ASCII character, as in `s[i] == ','`, is the byte test it reads as. A character past U+007F, such as `'é'`, takes two to four bytes, so no byte equals it: comparing a byte with such a character literal is an error (NZ4742), and the fix is `s.CharAt(i) == 'é'`.

`Trim`, `TrimStart` and `TrimEnd` take white space, one `char`, or a `char[]` whose chars are all trimmed (with `char[] signs = ['+', '-'];`, `"+-5".TrimStart(signs)` is `"5"`; an empty array trims white space, as in .NET). Invalid UTF-8 from outside (files, arguments, standard input) becomes U+FFFD.

## Culture: always ordinal

Comparisons, searches and case changes never depend on the machine's culture: `StartsWith`, `IndexOf`, `CompareTo`, `ToUpper` behave as their `Ordinal`/`Invariant` forms. The overloads that take a `StringComparison` accept `Ordinal` and `OrdinalIgnoreCase` and stop for the culture values. `char.IsLetter` and the other classifications use the Unicode tables.

## `ToString()` of values

A number, `bool`, `char` or enum has `ToString()` with no arguments: the text an interpolation `{x}` gives. An enum value gives its member's name, or its number when no member has that value (`(K)7`). The result is a new `string` that the caller owns, like any other string a member returns. `Console.Write(k)` and `Console.WriteLine(k)` (and the `Console.Error` writers) accept an enum value too and print the same text; NZ has no `object`, so this is a narrow rule for these members (an optional enum is not accepted).

```nz output="a 5 B 1 7\n"
package main;
import std.io.Console;

enum K { A, B = 5 }

void Main(string[] args) {
    char c = 'a';
    int n = 5;
    K k = K.B;
    Console.WriteLine($"{c.ToString()} {n.ToString()} {k.ToString()} {K.A.ToString().Length} {((K)7).ToString()}");
}
```

## Order you can rely on

- `Dictionary` and `HashSet` visit their entries in insertion order, also after removals. The order is the same on every run and machine.
- `Directory.GetFiles`, `GetDirectories` and `GetFileSystemEntries` return their entries sorted ordinally (by UTF-8 bytes), not in file-system order; so does `Environment.GetEnvironmentVariableNames`.

Hashing never affects the order. Hashes are keyed with a random seed chosen once per process (from the OS: `getrandom`, `arc4random_buf`, `BCryptGenRandom`), so crafted keys cannot make a table slow. If the OS gives no randomness, a weaker seed made from the time, the process id and addresses is used.

`NZ_HASH_SEED=<decimal number>` fixes the seed, to reproduce a run exactly. It turns the protection off: whoever knows the seed can choose keys that all collide (40,000 such keys take seconds instead of milliseconds), so never set it for a program that reads keys from others. A value that is not a decimal number below 2^64 stops the program.

## Sorting and removing

`List<T>.Sort()` orders ascending; the elements are moved, never copied, so each element keeps its one owner. A `double` or `float` list puts `NaN` first. `List<T>.Remove(item)` removes and drops the first element equal to `item` and returns whether it found one; equality is the one `Contains` and `IndexOf` use. `string.ToCharArray()` is a new `char[]` with one `char` (Unicode scalar value) per character. `double.IsNaN`, `IsInfinity`, `IsFinite`, `IsPositiveInfinity` and `IsNegativeInfinity` (and the same on `float`) test a number.

```nz output="c a b|2|3|True\n"
package main;
import std.io.Console;
import std.collections.List;

void Main(string[] args) {
    mut var names = new List<string>();
    names.Add("b");
    names.Add("c");
    names.Add("a");
    names.Sort();
    bool removed = names.Remove("c");
    char[] letters = "abc".ToCharArray();
    Console.WriteLine($"{letters[2]} {names[0]} {names[1]}|{names.Count}|{letters.Length}|{removed}");
}
```

## Keys and elements

`Dictionary` keys and `HashSet` elements must be an integer type, `char`, `bool`, an enum, `string`, `decimal` or a type written `[#Copy]`, `[#Equals]` and `[#Hash]`; the elements `List.Contains`, `IndexOf` and `Remove` compare need only `[#Equals]` for such a type ([Ownership](Ownership.md#equality-hashes-and-text-equals-hash-format)). The table keeps a copy of each key, so a key type without `[#Copy]` is refused (NZ4494). A type parameter is not available as a key or an element yet: the compiler refuses it with `not supported yet`.

## Text encoding and files

`Encoding.UTF8` is the only encoding. `File.ReadAllText` and `ReadAllLines` skip a UTF-8 byte order mark and stop for a UTF-16 or UTF-32 one; `WriteAllText` writes UTF-8 without a byte order mark. `BitConverter` reads and writes little-endian, which every NZ target is (`BitConverter.IsLittleEndian` is `true`); use `BinaryPrimitives.ReverseEndianness` for big-endian fields.

Deleting never follows links: `Directory.Delete(path, true)` removes a link it meets, inside the tree or as `path` itself, and never what the link points to. This holds even when another program swaps folders and links while the delete runs: the tree is removed through open folder handles.

A recursive delete keeps one open folder handle per level of the tree, so a tree deeper than the process's open-file limit (often 1024) stops with `IOException: Too many open files`.

## Notes

| Topic | NZ | Why |
|---|---|---|
| `Console.Error` | only the receiver of `Write`/`WriteLine` | NZ has no `TextWriter` yet |
| `Encoding.UTF8` | only the receiver of its members | UTF-8 is the only encoding |
| `Directory.CreateDirectory` | returns nothing | no `DirectoryInfo` yet |
| `File.ReadAllText` and the other I/O members | they throw exceptions that `catch` takes; the reading members also have an `out` form | see "When something fails" |
| `DateTime.UtcNow()`, `TimeSpan.Zero()` and the other fixed values | static methods | static properties are not in the language yet |
| `DateTime` | always UTC, to the nanosecond; a text may carry a fixed offset | there is no time zone database yet |
| `BitConverter.ToChar`, `GetBytes(char)` | not offered: `GetBytes('a')` is an error (write `GetBytes((ushort)c)` for two bytes) | an NZ `char` is a Unicode scalar value, not a 16-bit unit |
| `File.ReadAllText`/`ReadAllLines` of a UTF-16 or UTF-32 file | stop with `NotSupportedException` | UTF-8 is the only encoding |
| string positions, `s[i]` | UTF-8 bytes; `s[i]` is a `byte`, characters come from `s.Chars()` and `s.CharAt(i)` | see "Strings: positions are bytes" |
| culture | comparisons are ordinal and invariant | the same output on every machine |
| `Dictionary`/`HashSet` order | insertion order | see above |
| changing a dictionary inside its `foreach` (`d[k] = v` on an existing key, `Remove`), or `Remove` on a `HashSet` inside its `foreach` | refused when compiling | the loop reads the table in place |
| `List<string>.Sort()` | orders ordinally (UTF-16 code unit order, as `string.CompareOrdinal`) | see "Culture: always ordinal" |
| `List<T>.Sort()`, `Remove`, `Contains`, `IndexOf` | `Sort` for an integer type, `char`, `float`, `double` and `string`; `Remove`, `Contains` and `IndexOf` for a hash key type or a type written `[#Equals]`; others are refused when compiling | `Sort` has no comparison for other types yet |
| `GetValueOrDefault(key)` on `string` values | gives `""` for a missing key | an NZ `string` is never null; its default is the empty string (use `TryGetValue`, which says whether the key is present) |
| `var r = q;` inside `if (q.HasValue)` | `r` is an `int`, the type `q` is narrowed to, so `r.HasValue` is an error | NZ narrows the variable itself |
| `ToCharArray()` | one `char` per Unicode scalar value (`"é😀a"` has 3) | an NZ `char` is a Unicode scalar value |
| `ToString()` of a `[Flags]` enum value | the number (`3`), and `[Flags]` gets the warning ``unknown attribute `Flags` `` | `[Flags]` has no effect yet |
| `nzc run f.nz -- <args>` | refuses an argument that is not valid UTF-8 (exit code 2; the program does not start) | an NZ `string` is UTF-8 |

## Random numbers

`Random` (`import std.Random;`) gives pseudo-random numbers, as in C#. The variable is `mut`, because each number changes the generator.

```nz output="3 True\n5\nTrue\n"
package main;

import std.io.Console;
import std.collections.List;
import std.Random;

void Main() {
    mut var random = new Random(7);
    int die = random.Next(1, 7);
    double chance = random.NextDouble();
    Console.WriteLine($"{die} {chance >= 0.0 && chance < 1.0}");

    mut List<string> names = ["Ani", "Budi", "Citra", "Dewi", "Eko"];
    random.Shuffle(ref names);
    Console.WriteLine(names.Count);
    Console.WriteLine(names.Contains(names[random.Next(names.Count)]));
}
```

| Member | Gives |
|---|---|
| `new Random()` | a generator whose numbers differ in each run |
| `new Random(seed)` | the same numbers in each run and on every system, but not those of C# |
| `Next()`, `Next(max)`, `Next(min, max)` | an `int`, never the upper bound; from 0 when no lower bound is given |
| `NextInt64()`, `NextInt64(max)`, `NextInt64(min, max)` | the same for `long` |
| `NextDouble()` | a `double` from 0.0 up to, but never, 1.0 |
| `Shuffle(ref list)` | puts the elements of a `List<T>` in a random order |

The numbers can be guessed. Do not use them for passwords, tokens or keys.

## Split, Format, Keys and Values, Stack and Queue

- **`Split`** takes a separator `char`, a `string`, a `char[]` or a `string[]` (with an optional `StringSplitOptions`), or nothing. A `char[]` or `string[]` splits at any of its elements (the first element of a `string[]` that matches at a position wins; empty strings never match), and no separator or an empty array splits at white space. `Split(params char[])` has no `params` here: pass an array (`s.Split(new char[] { ',', ';' })`).
- **`string.Format(format, args...)`** works for a constant format string (a literal or a `const`): `{index}`, `{index,alignment}`, `{index:format}`, `{{` and `}}`. A format is `F`, `D`, `X` or `x` with an optional precision, the formats an interpolation takes (`N`, `C`, `P`, `E`, `G` and custom formats are not supported yet); an alignment pads with spaces to a width in bytes, right-aligned when positive (`{0,3}` of `"é"` pads with one space, because `é` is two bytes). Every argument is evaluated once, in order. An index or a width of 1,000,000 or more is refused. A malformed format string is a compile-time error carrying the `FormatException` message (`Input string was not in a correct format.`, or `Index (zero based) must be greater than or equal to zero and less than the size of the argument list.`); a format string that is not a constant is refused, since NZ has no `object[]` to carry the arguments: use an interpolation `$"..."`.
- **`Dictionary.Keys` and `Dictionary.Values`** give a new `List` with a copy of each key or value, in insertion order: enumerate it with `foreach`, ask its `Count`, index it. It is a snapshot, so changing the dictionary afterwards does not change it, and the dictionary can change while a `foreach` walks the snapshot. All this works without `import std.collections.List`; only writing the name `List` needs it. `Values` needs values that are copied (as `TryGetValue` does); for owned values walk the pairs, `foreach (var kv in d)`, and read `kv.Value`.
- **`Stack<T>`** (`Push`, `Pop`, `Peek`, `TryPop`, `TryPeek`, `Count`, `Clear`) and **`Queue<T>`** (`Enqueue`, `Dequeue`, `Peek`, `TryDequeue`, `TryPeek`, `Count`, `Clear`) own their elements as a list does: `Push` and `Enqueue` move the element in, `Pop` and `Dequeue` hand it to the caller, and dropping the collection drops the rest. `Pop`, `Peek`, `Dequeue` on an empty collection throw `InvalidOperationException` (`Stack empty.` or `Queue empty.`); the `Try` members return whether there was an element and write it to their `out` parameter (`stack.TryPop(out int top)`), the zero value when there was none, so they need an element type that has a zero value (for a class, use `Stack<Job?>`). `Peek` and `TryPeek` copy, so they need elements that are copied (use `Pop`/`Dequeue` for owned ones). `Dequeue` is O(1). They have no indexer and cannot be walked with `foreach` yet.
