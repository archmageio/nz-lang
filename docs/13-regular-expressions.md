# 13. Regular expressions

> NZ is still in development and is not stable. Anything in this documentation can change.

`Regex` in `std.text.regularexpressions` finds text that matches a pattern. A pattern is compiled once, when the `Regex` is made, and the compiled expression is used for as many searches as needed. Every member named here is listed in the tables at the end of the chapter.

## 13.1 Searching

```nz output="True\n8 8 tomorrow\nyear 2026, month 12\n"
package main;

import std.io.Console;
import std.text.regularexpressions.Regex;

void Main() {
    var word = new Regex("to\\w+");
    Console.WriteLine(word.IsMatch("see you tomorrow"));
    var m = word.Match("see you tomorrow at nine");
    Console.WriteLine(m.Index + " " + m.Length + " " + m.Value);

    var date = new Regex("(?<year>\\d{4})-(\\d\\d)");
    var d = date.Match("due 2026-12-24");
    Console.WriteLine($"year {d.GroupNamed("year").Value}, month {d.Groups[2].Value}");
}
```

- `IsMatch(input)` tells whether the pattern matches anywhere in `input`.
- `Match(input)` gives the first match, the one that starts leftmost. When there is none, its `Success` is `false`, its `Value` is empty, and its groups did not take part.
- `Groups[0]` is the whole match, `Groups[1]` the first group, and so on. Groups are numbered by their opening parenthesis from left to right, named or not. `GroupNamed(name)` finds a group by its name.
- `Index` and `Length` count bytes, as the indexes of a `string` do (section [1](01-basic.md#1-basic)), so `input.Substring(m.Index, m.Length)` is the match.

A verbatim string (`@"\d+"`) keeps every backslash as it is, so a pattern needs no doubled backslashes:

```nz output="3\n"
package main;

import std.io.Console;
import std.text.regularexpressions.Regex;

void Main() {
    Console.WriteLine(new Regex(@"\d+").Matches("1, 22 and 333").Count);
}
```

## 13.2 Every match, replacing and splitting

```nz output="one two three\n2026/12 and 2027/01\n[a][b][c]\n[1][-][2]\n"
package main;

import std.io.Console;
import std.text.regularexpressions.Match;
import std.text.regularexpressions.Regex;

void Main() {
    mut string line = "";
    foreach (Match m in new Regex("\\w+").Matches("one, two;  three")) {
        line = line.Length == 0 ? m.Value : line + " " + m.Value;
    }
    Console.WriteLine(line);

    var date = new Regex("(\\d\\d)\\.(\\d{4})");
    Console.WriteLine(date.Replace("12.2026 and 01.2027", "$2/$1"));

    mut string parts = "";
    foreach (string p in new Regex(",\\s*").Split("a, b,c")) {
        parts = parts + "[" + p + "]";
    }
    Console.WriteLine(parts);

    mut string kept = "";
    foreach (string p in new Regex("(-)").Split("1-2")) {
        kept = kept + "[" + p + "]";
    }
    Console.WriteLine(kept);
}
```

- `Matches(input)` gives every match from left to right, as a `List<Match>`. Matches do not overlap. After an empty match the next search starts one character later, so `new Regex("x*").Matches("abc")` finds four empty matches, at 0, 1, 2 and 3.
- `Replace(input, replacement)` replaces every match. In `replacement`, `$1` and `${1}` stand for group 1, `${name}` for a named group, `$0` and `$&` for the whole match, and `$$` for a `$`. A reference to a group the pattern does not have stays as it is written.
- `Split(input)` cuts `input` at every match. The text of the groups that took part in a match is put between the pieces, as the last example shows. Without a match the result is `input` alone.
- `Regex.Escape(text)` puts `\` before every character that has a meaning in a pattern, so `new Regex(Regex.Escape(text))` matches `text` itself.

## 13.3 Options

`RegexOptions` combine with `|`, or are written in the pattern:

| Option | In the pattern | Meaning |
|---|---|---|
| `IgnoreCase` | `(?i)` | a letter matches its other case (simple case mapping of each character) |
| `Multiline` | `(?m)` | `^` and `$` also match at the start and the end of every line |
| `Singleline` | `(?s)` | `.` also matches `\n` |

`(?i)` turns the option on until the end of the group it stands in, `(?-i)` turns it off, and `(?i:...)` is a group with the option on inside it only.

```nz output="True\nTrue\nFalse\n"
package main;

import std.io.Console;
import std.text.regularexpressions.Regex;
import std.text.regularexpressions.RegexOptions;

void Main() {
    Console.WriteLine(
        new Regex("^b$", RegexOptions.Multiline | RegexOptions.IgnoreCase).IsMatch("a\nB\nc")
    );
    Console.WriteLine(new Regex("a(?i:b)c").IsMatch("aBc"));
    Console.WriteLine(new Regex("a(?i:b)c").IsMatch("aBC"));
}
```

## 13.4 Pattern syntax

| Pattern | Matches |
|---|---|
| `a`, `é`, `\.` | the character itself; `\` before any character that is not a letter or a digit makes it plain |
| `.` | any character but `\n` (any character with `Singleline`) |
| `[abc]`, `[a-z]`, `[^a-z]` | one character of the set, of the ranges, or not of them; `]` first and `-` first or last are plain |
| `\d`, `\w`, `\s` | an ASCII digit `[0-9]`, word character `[A-Za-z0-9_]`, white space `[ \t\n\v\f\r]` |
| `\D`, `\W`, `\S` | any character that is not one of those |
| `\t`, `\n`, `\r`, `\f`, `\v`, `\e`, `\a`, `\0` | tab, new line, carriage return, form feed, vertical tab, escape, bell, null |
| `\xHH`, `\uHHHH`, `\u{H...}` | the character with that code |
| `^`, `$` | the start; the end, or before a `\n` that ends the text (each line with `Multiline`) |
| `\A`, `\z`, `\Z` | the start; the end; the end or before a final `\n` |
| `\b`, `\B` | a word boundary (between `\w` and not `\w`), and a place that is not one |
| `(x)`, `(?<name>x)`, `(?'name'x)`, `(?P<name>x)` | a group that captures; a group with a name |
| `(?:x)` | a group that does not capture |
| `x\|y` | `x`, or else `y` |
| `x*`, `x+`, `x?` | zero or more, one or more, zero or one |
| `x{n}`, `x{n,}`, `x{n,m}` | exactly `n`, at least `n`, from `n` to `m` (at most 100000) |
| `x*?`, `x+?`, `x??`, `x{n,m}?` | the same, as few as possible |
| `(?#text)` | a comment |

A `{` that does not start a count, as in `x{` or `a{,3}`, is a plain character.

Text is read as UTF-8 characters, not bytes: `.` and `[^a]` match `é` or `😀` whole, and a range such as `[α-ω]` holds every character from the first to the last. `\d`, `\w`, `\s` and `\b` know only ASCII, so `\w` does not match `é`.

When several matches start at the same place, the pattern picks one the way it is written: the first branch of `|` that leads to a match, and as much as possible for `*`, `+`, `?` and counts (as little as possible for their lazy forms). A repetition does not take a turn that matches empty text: `(a*)*b` on `aab` leaves group 1 as `aa`.

## 13.5 Time and refused patterns

A search runs every way the pattern can match side by side, one character at a time, so its time grows with the length of the input times the size of the pattern, never more. A pattern such as `(a*)*b` on a text of 10 000 `a` ends at once.

The constructs that cannot run that way are refused: backreferences (`\1`, `\k<name>`), lookahead and lookbehind (`(?=`, `(?!`, `(?<=`, `(?<!`), atomic groups (`(?>`), conditionals, and Unicode categories (`\p{L}`). A pattern with one of them, or a pattern that is not valid, makes the constructor throw `RegexParseException`, an `ArgumentException` whose `Offset` is the byte where the problem is:

```nz output="offset 3: Invalid pattern '(a)\\1' at offset 3: backreferences are not supported. (Parameter 'pattern')\nnot valid\n"
package main;

import std.io.Console;
import std.text.regularexpressions.Regex;
import std.text.regularexpressions.RegexOptions;
import std.text.regularexpressions.RegexParseException;

void Main() {
    try {
        var r = new Regex("(a)\\1");
        Console.WriteLine(r.IsMatch("aa"));
    } catch (RegexParseException e) {
        Console.WriteLine($"offset {e.Offset}: {e.Message}");
    }
    if (!Regex.TryCreate("(open", RegexOptions.None, out Regex? r)) {
        Console.WriteLine("not valid");
    }
}
```

`Regex.TryCreate(pattern, options, out Regex? regex)` compiles without an exception: it returns `false` and sets `regex` to `null` when the pattern is refused. The language has no overloading, so the static one-call helpers that some libraries add next to the instance members (`IsMatch(input, pattern)`) are not there: write `new Regex(pattern).IsMatch(input)`.

## 13.6 Ownership

A `Regex` owns its compiled program, and a `Match` owns its groups, and each group owns its text: they are new strings, never views into the input, so a match can outlive the input it came from. `Matches` gives a `List<Match>` that the caller owns. A search changes nothing in the `Regex`, so one `Regex` can be used for any number of searches, and each search allocates its own working memory and frees it at the end.

## 13.7 Members

| `Regex` | Meaning |
|---|---|
| `new Regex(pattern)`, `new Regex(pattern, options)` | compiles; `RegexParseException` when the pattern is refused |
| `Regex.TryCreate(pattern, options, out Regex? regex)` | compiles without an exception |
| `IsMatch(input)`, `Match(input)`, `Matches(input)` | searching |
| `Replace(input, replacement)`, `Split(input)` | replacing and cutting |
| `Regex.Escape(text)` | the pattern that matches `text` |
| `Pattern`, `Options`, `GroupCount`, `GroupNumberFromName(name)` | what the expression was made from; `GroupCount` counts group 0 |

| `Match` | Meaning |
|---|---|
| `Success`, `Index`, `Length`, `Value` | the whole match |
| `Groups` | a `List<Group>`, by number |
| `GroupNamed(name)` | a group by its name |

| `Group` | Meaning |
|---|---|
| `Success`, `Index`, `Length`, `Value`, `Name` | whether the group took part, and its text; `Name` is the number as text for a group without a name |

Previous: [12. Keywords and syntactic sugar](12-keywords-and-syntactic-sugar.md#12-keywords-and-syntactic-sugar) · [Contents](README.md) · Next: [14. Preprocessor directives](14-preprocessor-directives.md#14-preprocessor-directives)
