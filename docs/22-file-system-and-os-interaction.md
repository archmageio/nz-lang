# 22. File system and OS interaction

> NZ is still in development and is not stable. Anything in this documentation can change.

This chapter shows how a program works with files and folders, starts other programs, reads its environment, and measures and writes time. Every member named here is listed in [Appendix A](appendix-a-standard-library.md#appendix-a-standard-library-reference); the rules all members share are in [Standard Library](%2B/Standard-Library.md).

## 22.1 Files and folders

`File` reads and writes whole files, `Directory` makes, lists, moves and deletes folders, and `Path` joins and splits paths as strings. All three are in `std.io`.

```nz output="2 entries\n3 bytes\nmoved: True\n"
package main;

import std.io.Console;
import std.io.Directory;
import std.io.File;
import std.io.Path;

void Main() {
    string root = Path.Combine(Path.GetTempPath(), "nz-guide-22-1");
    if (Directory.Exists(root)) {
        Directory.Delete(root, true);
    }
    Directory.CreateDirectory(Path.Combine(root, "logs"));
    string data = Path.Combine(root, "data.bin");
    File.WriteAllBytes(data, new byte[] { 1, 2 });
    File.AppendAllBytes(data, new byte[] { 3 });
    Console.WriteLine(Directory.GetFileSystemEntries(root).Length + " entries");
    Console.WriteLine(File.GetLength(data) + " bytes");
    File.Move(data, Path.Combine(root, "logs", "data.bin"));
    Console.WriteLine("moved: " + File.Exists(Path.Combine(root, "logs", "data.bin")));
    Directory.Delete(root, true);
}
```

- `CreateDirectory` makes every missing folder above the one named; an existing folder is no error.
- `Directory.Delete(path)` deletes an empty folder; `Directory.Delete(path, true)` deletes what it holds too.
- `GetFiles`, `GetDirectories` and `GetFileSystemEntries` return full paths, sorted by their bytes.
- `File.Move` and `File.Copy` refuse an existing destination unless their last argument is `true`. `File.Move` across file systems copies the file and then deletes the source.
- `File.GetLastWriteTimeUtc` returns a `DateTime` (section 22.4).
- `Directory.GetCurrentDirectory` and `Directory.SetCurrentDirectory` read and change the folder that relative paths start from.

Strings that a member returns belong to the caller, as any other result.

### Failures are exceptions

A missing file, a missing folder, a file that already exists or a path the program may not open is a failure a program can expect. Each such member throws an exception that names the path, and `catch` takes it:

| Exception | When |
|---|---|
| `FileNotFoundException` | the file is not there |
| `DirectoryNotFoundException` | a folder on the way is not there |
| `UnauthorizedAccessException` | the program may not open the path, or it names a folder where a file is needed |
| `IOException` | any other failure: the destination exists, a folder is not empty, the disk is full |
| `ArgumentException` | an empty path, or a path that holds a null character |

`FileNotFoundException` and `DirectoryNotFoundException` derive from `IOException`, so `catch (IOException e)` takes them all except the last two rows.

```nz output="no file: True\n"
package main;

import std.io.Console;
import std.io.File;

void Main() {
    try {
        string text = File.ReadAllText("/nz-guide-missing-folder/settings.txt");
        Console.WriteLine(text);
    } catch (DirectoryNotFoundException e) {
        Console.WriteLine("no file: " + e.Message.Contains("settings.txt"));
    }
}
```

A failure that no `catch` takes stops the program with the exception's name and message, as before:

```
nz: FileNotFoundException: Could not find file '/home/me/settings.txt'.
```

The members that read have a form that returns `bool` and gives the value through an `out` parameter instead of throwing: `File.TryReadAllText(path, out string text)`, `File.TryReadAllLines(path, out string[] lines)` and `File.TryReadAllBytes(path, out byte[] bytes)`. When it returns `false`, the value is empty.

```nz output="defaults\n"
package main;

import std.io.Console;
import std.io.File;

void Main() {
    if (File.TryReadAllText("/nz-guide-missing-folder/settings.txt", out string text)) {
        Console.WriteLine(text);
    } else {
        Console.WriteLine("defaults");
    }
}
```

## 22.2 Starting programs

`Process` in `std.diagnostics` starts another program. The arguments are a list: each one reaches the program as it is, with no shell between, so spaces, `$` and `*` need no quoting. A name without `/` is looked up on `PATH`.

```nz output="exit 0: a b|$HOME\n"
package main;

import std.diagnostics.Process;
import std.io.Console;

void Main() {
    mut Process p = Process.Run("printf", new string[] { "%s|%s", "a b", "$HOME" });
    Console.WriteLine("exit " + p.ExitCode + ": " + p.ReadStandardOutput());
}
```

`Process.Run` starts the program with both outputs captured and waits for it. For more control, make a `Process`, set it up, then `Start` it:

```nz output="3\nHELLO\n"
package main;

import std.diagnostics.Process;
import std.io.Console;

void Main() {
    mut Process p = new Process("sh");
    p.AddArgument("-c");
    p.AddArgument("tr a-z A-Z; exit 3");
    p.SetWorkingDirectory("/");
    p.SetEnvironmentVariable("GREETING", "hello");
    p.SetStandardInput("hello\n");
    p.RedirectStandardOutput();
    p.Start();
    p.WaitForExit();
    Console.WriteLine(p.ExitCode);
    Console.Write(p.ReadStandardOutput());
}
```

- `SetEnvironmentVariable` changes the program's environment, which starts as a copy of this program's; a `null` value removes a variable.
- `SetStandardInput` gives the program a text to read, followed by the end of its input. Without it the program reads this program's standard input.
- `RedirectStandardOutput` and `RedirectStandardError` capture what the program writes. Without them it writes to this program's outputs.
- `WaitForExit` feeds the input and reads both outputs while it waits, so a program that writes a lot never blocks on a full pipe. `ReadStandardOutput` and `ReadStandardError` wait too, then return the text.
- `ExitCode` is the program's exit status. A program ended by a signal has 128 plus the signal number, as shells report it.
- `HasExited` tells without waiting, `Kill` ends the program at once, and `Id` is its process id.

A program that cannot start throws: `FileNotFoundException` when it is not found, `DirectoryNotFoundException` when the working folder is missing, `UnauthorizedAccessException` when it may not be run. `TryStart()` returns `false` instead. Reading `ExitCode` before the program has exited throws `InvalidOperationException`.

A `Process` owns its settings, the pipes and the captured output, and dropping it closes and frees them. Dropping it does not stop a program that still runs, and does not wait for it.

`Process` works on Linux and macOS. On Windows and WASI the compiler refuses a program that uses it.

## 22.3 The environment

`Environment` in `std` reads and changes this program's environment and ends it:

| Member | What it does |
|---|---|
| `Environment.GetCommandLineArgs()` | the program's path, then its arguments |
| `Environment.GetEnvironmentVariable(name)` | the value, or `null` when it is not set |
| `Environment.GetEnvironmentVariableNames()` | every variable's name, sorted |
| `Environment.SetEnvironmentVariable(name, value)` | sets the variable for this program and the programs it starts; `null` removes it |
| `Environment.Exit(code)` | ends the program at once with the status |
| `Environment.ExitCode` | the status a normal end of `void Main` gives |

## 22.4 Time and dates

`std.time` has three types, all plain data that copies:

- `TimeSpan` is a length of time, positive or negative, to the nanosecond.
- `DateTime` is a date and time in UTC from the year 1 to the year 9999, to the nanosecond.
- `Stopwatch` measures time on the monotonic clock, which never goes back when the system clock is set.

`Thread.Sleep(milliseconds)` in `std.threading` waits.

```nz output="2024-03-01T00:00:15Z\nThursday\n366.00:00:00\n2024-03-01T05:30:00+05:30\n"
package main;

import std.io.Console;
import std.time.DateTime;
import std.time.TimeSpan;

void Main() {
    DateTime leap = new DateTime(2024, 2, 29, 23, 59, 30);
    Console.WriteLine(leap + TimeSpan.FromSeconds(45));
    Console.WriteLine(leap.DayOfWeek);
    Console.WriteLine(new DateTime(2024, 3, 1) - new DateTime(2023, 3, 1));
    Console.WriteLine(new DateTime(2024, 3, 1).ToStringAtOffset(new TimeSpan(5, 30, 0)));
}
```

`ToString` writes ISO 8601 in UTC with a `Z`, and the nanoseconds after a `.` when there are any. `DateTime.Parse` reads ISO 8601 and throws `FormatException` for a text it cannot read; `DateTime.TryParse(text, out DateTime d)` returns `false` instead. It reads a date (`2024-03-01`), optionally followed by `T` or a space and a time (`09:05`, `09:05:07`, `09:05:07.25`), and optionally a `Z` or an offset (`+05:30`, `-0130`, `+02`). The offset is taken off, so the result is in UTC. A time without `Z` or an offset is read as UTC.

```nz output="2024-03-01T00:00:00Z\nnot a date\n"
package main;

import std.io.Console;
import std.time.DateTime;

void Main() {
    Console.WriteLine(DateTime.Parse("2024-03-01T05:30:00+05:30"));
    if (!DateTime.TryParse("yesterday", out DateTime d)) {
        Console.WriteLine("not a date");
    }
}
```

There is no time zone database: a `DateTime` is always UTC, and a text carries at most a fixed offset. Local time zones are a later step.

A `Stopwatch` measures how long something takes:

```nz output="True\n"
package main;

import std.io.Console;
import std.threading.Thread;
import std.time.Stopwatch;
import std.time.TimeSpan;

void Main() {
    mut Stopwatch sw = Stopwatch.StartNew();
    Thread.Sleep(20);
    sw.Stop();
    Console.WriteLine(sw.Elapsed >= TimeSpan.FromMilliseconds(20));
}
```

Static properties are not in the language yet, so the values that are fixed or read from a clock are static methods: `DateTime.UtcNow()`, `DateTime.UnixEpoch()`, `DateTime.MinValue()`, `DateTime.MaxValue()`, `TimeSpan.Zero()`, `TimeSpan.MinValue()` and `TimeSpan.MaxValue()`.

| `TimeSpan` | |
|---|---|
| `FromDays`, `FromHours`, `FromMinutes`, `FromSeconds`, `FromMilliseconds`, `FromNanoseconds` | a length from a whole number |
| `new TimeSpan(hours, minutes, seconds)`, `new TimeSpan(days, hours, minutes, seconds)` | a length from its parts |
| `Days`, `Hours`, `Minutes`, `Seconds`, `Milliseconds`, `Nanoseconds` | the parts, negative for a negative length |
| `TotalDays`, `TotalHours`, `TotalMinutes`, `TotalSeconds`, `TotalMilliseconds` | the whole length as a `double` |
| `TotalNanoseconds` | the whole length as a `long`; `OverflowException` beyond about 292 years |
| `+`, `-`, unary `-`, `==`, `!=`, `<`, `>`, `<=`, `>=`, `Add`, `Subtract`, `Negate`, `Duration`, `CompareTo` | arithmetic and order |

| `DateTime` | |
|---|---|
| `new DateTime(year, month, day)`, `(…, hour, minute, second)`, `(…, nanosecond)` | a date and time; `ArgumentOutOfRangeException` for a part out of range |
| `Year`, `Month`, `Day`, `Hour`, `Minute`, `Second`, `Millisecond`, `Nanosecond`, `DayOfWeek`, `DayOfYear`, `Date`, `TimeOfDay` | the parts |
| `Add`, `Subtract`, `AddDays`, `AddHours`, `AddMinutes`, `AddSeconds`, `AddMilliseconds`, `AddNanoseconds`, `AddMonths`, `AddYears` | a later or earlier time; `AddMonths` keeps the day or takes the last day of a shorter month |
| `a + span`, `a - b` (a `TimeSpan`), `==`, `!=`, `<`, `>`, `<=`, `>=`, `CompareTo` | arithmetic and order |
| `FromUnixTimeSeconds`, `FromUnixTimeMilliseconds`, `FromUnixTimeNanoseconds`, `ToUnixTimeSeconds`, `ToUnixTimeMilliseconds` | seconds since 1970-01-01T00:00:00Z |
| `IsLeapYear`, `DaysInMonth` | the calendar |
| `ToString()`, `ToStringAtOffset(offset)`, `Parse`, `TryParse` | ISO 8601 text |

| `Stopwatch` | |
|---|---|
| `Stopwatch.StartNew()`, `new Stopwatch()` | a running or a stopped stopwatch |
| `Start`, `Stop`, `Reset`, `Restart`, `IsRunning` | control |
| `Elapsed`, `ElapsedMilliseconds`, `ElapsedNanoseconds` | the time measured |
| `Stopwatch.GetTimestamp()`, `Stopwatch.Frequency`, `Stopwatch.GetElapsedTime(start)` | the monotonic clock in nanoseconds |

Previous: [21. Networking fundamentals](21-networking-fundamentals.md#21-networking-fundamentals) · [Contents](README.md) · Next: [23. Serialization and interoperability](23-serialization-and-interoperability.md#23-serialization-and-interoperability)
