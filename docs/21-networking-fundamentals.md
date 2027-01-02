# 21. Networking fundamentals

> NZ is still in development and is not stable. Anything in this documentation can change.

`std.net` has TCP connections, encrypted client connections (TLS) and name lookup; `std.net.http` has an HTTP/1.1 client for `http://` and `https://`, an HTTP/1.1 server and the parser they share. Both work on Linux and macOS. Every call blocks until it is done or its time limit runs out, and there is no `async` form, so an `HttpServer` handles one connection at a time. This library does not grow now (see the [Design Charter](+/Design-Charter.md#purpose)).

## 21.1 TCP connections

A `TcpListener` waits for connections on an address and a port; a `TcpClient` is one connection. Port 0 lets the system pick a free port, which `Port` gives after `Start`.

```nz output="hello from the client\n5 bytes back\n"
package main;

import std.io.Console;
import std.text.Encoding;
import std.net.SocketShutdown;
import std.net.TcpClient;
import std.net.TcpListener;

void Main() {
    mut TcpListener listener = new TcpListener("127.0.0.1", 0);
    listener.Start();

    mut TcpClient client = new TcpClient();
    client.Connect("127.0.0.1", listener.Port);
    mut TcpClient server = listener.AcceptTcpClient();

    client.WriteText("hello from the client");
    client.Shutdown(SocketShutdown.Send);
    byte[] got = server.ReadToEnd(1024);
    Console.WriteLine(Encoding.UTF8.GetString(in got));

    server.WriteText("hello");
    server.Shutdown(SocketShutdown.Send);
    Console.WriteLine(client.ReadToEnd(1024).Length + " bytes back");
}
```

- `Read(ref buffer, offset, count)` waits until at least one byte came and returns how many it read; 0 means the other side closed its sending side. `Write(in buffer, offset, count)` sends every byte or throws. `WriteText` sends a string as UTF-8, and `ReadToEnd(maxBytes)` reads until the other side closes.
- `Shutdown(SocketShutdown.Send)` tells the other side that nothing more comes, without closing the connection.
- The host of `Connect` is a name (`localhost`) or an address: `127.0.0.1`, `::1` or `[::1]`. A name is looked up first, and each address it gives is tried in turn. `Dns.GetHostAddresses(host)` gives the addresses as text.
- `LocalEndPoint` and `RemoteEndPoint` give the address and the port of each end (`127.0.0.1:41000`, `[::1]:41000`).

### Who owns a socket

A `TcpClient` and a `TcpListener` each own their socket. The socket is closed when the value is dropped (section [15](15-memory-management.md#15-memory-management)), or earlier by `Close()`, `Stop()` or `Dispose()`. `AcceptTcpClient` gives a new `TcpClient` that owns the accepted connection; it does not depend on the listener, which may be stopped while the connection goes on. A value that owns a socket moves like any owned value, so exactly one variable closes it.

## 21.2 Failures and time limits

A failure of the network is a `SocketException`, an `IOException`. Its `SocketErrorCode` says which: `ConnectionRefused`, `TimedOut`, `ConnectionReset`, `HostNotFound`, `AddressAlreadyInUse` and others. A range outside the buffer given to `Read` or `Write` is a fault of the program and throws `ArgumentOutOfRangeException`.

```nz output="ConnectionRefused\nFalse ConnectionRefused\nTimedOut\nFalse\n"
package main;

import std.io.Console;
import std.net.SocketError;
import std.net.SocketException;
import std.net.TcpClient;
import std.net.TcpListener;

void Main() {
    // A port where nothing listens any more.
    mut TcpListener closed = new TcpListener("127.0.0.1", 0);
    closed.Start();
    int port = closed.Port;
    closed.Stop();

    mut TcpClient client = new TcpClient();
    try {
        client.Connect("127.0.0.1", port);
    } catch (SocketException e) {
        Console.WriteLine(e.SocketErrorCode);
    }
    Console.WriteLine(client.TryConnect("127.0.0.1", port, out SocketError error) + " " + error);

    // Nobody connects within 50 ms.
    mut TcpListener listener = new TcpListener("127.0.0.1", 0);
    listener.Start();
    listener.AcceptTimeout = 50;
    try {
        TcpClient none = listener.AcceptTcpClient();
    } catch (SocketException e) {
        Console.WriteLine(e.SocketErrorCode);
    }
    Console.WriteLine(listener.TryAcceptTcpClient(out TcpClient? nobody));
}
```

Every time limit is in milliseconds, and 0 means none (the default): `ConnectTimeout` (after the name is looked up: the lookup itself cannot be cut short), `ReceiveTimeout` for each `Read`, `SendTimeout` for each `Write`, and `AcceptTimeout` of a listener. A call that runs out of time throws `SocketException` with `TimedOut`, and the connection stays open. `TryConnect` and `TryAcceptTcpClient` return `false` instead of throwing.

## 21.3 An HTTP client

`HttpClient` sends a request and reads the whole response. It keeps the connection to the last server it talked to and sends the next request on it when the server allows that. When such a kept connection turns out closed before any byte of the response came, a `GET`, `HEAD`, `PUT`, `DELETE`, `OPTIONS` or `TRACE` request is sent once more on a new connection; other requests are never sent twice.

```nz
package main;

import std.io.Console;
import std.net.http.HttpClient;
import std.net.http.HttpRequest;
import std.net.http.HttpRequestException;
import std.net.http.HttpResponse;

void Main() {
    mut HttpClient client = new HttpClient();
    client.Timeout = 5000;

    HttpResponse page = client.Get("http://127.0.0.1:8080/hello?name=nz");
    Console.WriteLine(page.StatusCode + " " + page.Headers.Get("Content-Type"));
    Console.WriteLine(page.BodyText);

    HttpResponse created = client.Post(
        "http://127.0.0.1:8080/notes",
        "{\"text\": \"hi\"}",
        "application/json"
    );
    Console.WriteLine(created.StatusCode);

    mut HttpRequest request = new HttpRequest("PATCH", "http://127.0.0.1:8080/notes/1");
    request.Headers.Add("X-Request-Id", "42");
    request.SetBodyBytes(new byte[] { 1, 2, 3 }, "application/octet-stream");
    HttpResponse patched = client.Send(in request);
    Console.WriteLine(patched.Body.Length);

    try {
        client.GetString("http://127.0.0.1:8080/missing");
    } catch (HttpRequestException e) {
        Console.WriteLine(e.StatusCode + " " + e.Error);
    }
}
```

- `Get`, `Delete`, `Post(url, body, contentType)` and `Put(url, body, contentType)` cover the usual requests. `Send(in request)` sends any `HttpRequest`: another method, more header fields, a body of bytes.
- The client writes `Host` and `Content-Length` itself. A field it writes itself cannot be set by the program (`Content-Length`, `Transfer-Encoding`, `Connection`).
- A response owns its `Headers` and its `Body`; `BodyText` reads the body as UTF-8. `Headers.Get(name)` compares names without regard to case and gives `null` for a missing field. `IsSuccessStatusCode` is true for 200 to 299, and `EnsureSuccessStatusCode()` throws otherwise.
- The client reads a body framed by `Content-Length`, a chunked body, or a body that ends when the server closes the connection. A `100 Continue` before the real response is skipped.
- Redirects are not followed unless `MaxRedirects` is set (at most 20): then 301, 302, 303, 307 and 308 are followed, and 303 (or 301 and 302 after a `POST`) continue with a `GET` without a body.

Failures:

| Case | Exception |
|---|---|
| The connection is refused, reset or cannot be made | `HttpRequestException` with `Error` `ConnectionError`, its `InnerException` the `SocketException` |
| `Timeout` (100 000 ms by default) runs out | `HttpRequestException` with `TimedOut` |
| The response does not read as HTTP/1.1 | `HttpRequestException` with `InvalidResponse` |
| The server closes the connection inside the response | `HttpRequestException` with `ResponseEnded` |
| The response head is larger than `MaxResponseHeadersBytes` (64 KiB), the body larger than `MaxResponseContentBytes` (16 MiB), too many redirects | `HttpRequestException` with `ConfigurationLimitExceeded` |
| TLS fails for an `https://` URL: a certificate that is refused, a failed handshake | `HttpRequestException` with `SecureConnectionError`, its `InnerException` the `TlsException` |
| A URL that is not `http://host[:port][/path][?query]` or `https://...` | `UriFormatException` |
| Another scheme (`ftp://`) | `NotSupportedException` |

`HttpRequestException` is an `IOException`, so one `catch (IOException e)` takes the failures of sockets, TLS and HTTP.

An `https://` URL is fetched over TLS (section [21.4](#214-encrypted-connections-tls)): port 443 unless the URL names one, and the server's certificate checked against the root certificates of the system and the host name of the URL. `RootCertificatesFile` names a file of other root certificates (below). A redirect from `https://` to `http://` is refused with `SecureConnectionError`, and a redirect to another server drops `Authorization`, `Proxy-Authorization` and `Cookie`.

## 21.4 Encrypted connections (TLS)

`TlsClient` is a TCP connection with TLS 1.2 or TLS 1.3 over it. `Connect(host, port)` makes the connection and the handshake; after that `Read`, `Write`, `WriteText` and `ReadToEnd` work as on a `TcpClient`, with the bytes encrypted on the way.

```nz
package main;

import std.io.Console;
import std.text.Encoding;
import std.net.TlsClient;
import std.net.TlsException;

void Main() {
    mut TlsClient client = new TlsClient();
    client.ConnectTimeout = 10000;
    client.ReceiveTimeout = 10000;
    try {
        client.Connect("example.org", 443);
        Console.WriteLine($"{client.Protocol} with {client.HostName}");
        client.WriteText("HEAD / HTTP/1.1\r\nHost: example.org\r\nConnection: close\r\n\r\n");
        byte[] head = client.ReadToEnd(65536);
        Console.WriteLine(Encoding.UTF8.GetString(in head));
    } catch (TlsException e) {
        Console.WriteLine($"{e.Error}: {e.Message}");
    }
}
```

The server's certificate is checked twice in the handshake: it must lead to a root certificate of the system (on Linux the file of the system's certificate authorities, on macOS its keychain) through a chain that follows the rules of RFC 5280, and it must be for the host name given to `Connect`. A certificate that fails either check ends the handshake with a `TlsException` before any data of the program is sent. There is no setting that turns the checks off. To accept the certificates of a private authority (a test server, a company network), set `RootCertificatesFile` to a PEM file of its root certificates before `Connect`; that file then replaces the system's certificates for this client.

`TlsException` is an `IOException`. Its `Error` says what failed:

| `Error` | What happened |
|---|---|
| `CertificateNotVerified` | The certificate does not lead to a known root certificate through a valid chain: a wrong signature, a certificate that signs another without being a certificate authority, a chain longer than a certificate of it allows, a leaf not meant for servers, an unknown critical extension, or a certificate authority with name constraints, which are not supported (a certificate the server signed itself is refused too) |
| `HostNameMismatch` | The certificate is for another host name |
| `CertificateExpired` | A certificate of the chain is expired or not valid yet |
| `AlertReceived` | The server ended the handshake with an alert (no common protocol version or cipher, for example) |
| `ProtocolError` | The server sent bytes that do not read as TLS |
| `Truncated` | The connection ended without the server ending TLS: the data may be cut |
| `CertificatesUnreadable` | The root certificates could not be read (a `RootCertificatesFile` that is missing) |
| `HandshakeFailed` | Another failure of the handshake |

A failure of the connection itself (refused, reset, a time limit) is a `SocketException`, as for a `TcpClient`. `ConnectTimeout` limits the connection and the handshake together. A `Read` that runs out of `ReceiveTimeout` leaves the connection usable; a `Write` that runs out of `SendTimeout` ends it, since part of a record may have been sent.

`Read` returns 0 when the server ended TLS. When the connection ends without that, `Read` throws `TlsException` with `Truncated`, so a reader never mistakes a cut stream for a whole one. `HttpClient` reads a body framed by `Content-Length` or chunked without needing it, and refuses a body that ends with the connection when TLS was not ended.

A protocol that starts in plain text and turns to TLS later (a `STARTTLS` command) uses `TlsClient.Over(socket)`, which takes a connected `TcpClient`, and then `AuthenticateAsClient(host)`:

```nz
package main;

import std.net.TcpClient;
import std.net.TlsClient;

void Main() {
    mut TcpClient socket = new TcpClient();
    socket.Connect("mail.example.org", 587);
    // ... the plain-text part of the protocol, up to its STARTTLS ...
    mut TlsClient secure = TlsClient.Over(socket);
    secure.ConnectTimeout = 10000;
    secure.AuthenticateAsClient("mail.example.org");
    secure.WriteText("EHLO client.example.org\r\n");
}
```

`Close()` and `Dispose()` end TLS (the client sends `close_notify`), free the session and close the socket. A `TlsClient` owns its `TcpClient`, so there is one value to drop.

There is no TLS server. A server written in NZ speaks plain HTTP and runs behind a proxy or a load balancer that ends TLS (nginx, Caddy, Envoy, or the load balancer of a cloud), the usual setup in production.

The TLS client is the one of the Zig standard library, built into the program by `nzc` (it needs a `zig` at build time: the one `nzc` was built with, or `NZ_ZIG`). A program built where no `zig` is found still builds, with a note, and its `TlsClient` and `https://` requests fail with `TlsError.NotAvailable`.

## 21.5 An HTTP server

`HttpServer` gives the requests one at a time. `ReceiveRequest()` waits for the next request, on the current connection while the client keeps it open, or else on the next connection; `SendResponse(in response)` answers it. `ReceiveRequest()` gives `null` when no connection came within `AcceptTimeout` (0, the default, waits without a limit).

```nz
package main;

import std.io.Console;
import std.net.http.HttpRequest;
import std.net.http.HttpResponse;
import std.net.http.HttpServer;

void Main() {
    mut HttpServer server = new HttpServer("127.0.0.1", 8080);
    server.Start();
    Console.WriteLine($"listening on port {server.Port}");
    while (true) {
        HttpRequest? next = server.ReceiveRequest();
        if (next == null) {
            break;
        }
        HttpRequest request = next!;
        if (request.Method == "GET" && request.Path == "/hello") {
            server.SendResponse(in HttpResponse.Text(200, $"Hello, {request.Query}!"));
        } else if (request.Method == "POST" && request.Path == "/echo") {
            mut HttpResponse echo = new HttpResponse(200);
            echo.SetBodyBytes(request.Body, request.Headers.Get("Content-Type") ?? "");
            server.SendResponse(in echo);
        } else {
            server.SendResponse(in HttpResponse.Text(404, "not found"));
        }
    }
}
```

- A request has `Method`, `Url` (the target as received, `/hello?name=nz`), `Path` (`/hello`), `Query` (`name=nz`), `Version`, `Headers` and `Body`. The server gives each request to the program, which owns it; `SetBodyBytes(request.Body, ...)` moves the body into the response without a copy.
- The server writes `Content-Length` and `Date` itself, and `Connection: close` when it closes the connection after the response. A response to `HEAD` has no body, and 1xx, 204 and 304 responses have none either.
- A connection stays open for more requests unless the client asks to close it (`Connection: close`, or HTTP/1.0 without `keep-alive`), or `MaxRequestsPerConnection` (100) is reached, or the client waits longer than `KeepAliveTimeout` (5 000 ms) for its next request. Requests sent one after another without waiting for the responses are answered in order.
- `ReadTimeout` (30 000 ms) limits the time to receive one request once its first byte came, and to write one response. A client that is too slow gets `408 Request Timeout`.
- `Expect: 100-continue` is answered with `100 Continue` before the body is read.

Each answer is sent before the next request is read: the server serves one connection at a time.

## 21.6 What the server refuses

A request that does not read is answered by the server itself, with a short text body, and its connection is closed; `ReceiveRequest` never gives it to the program. The parser follows the strict reading of HTTP/1.1, so that a request is never read two ways, by this server and by another program on the path:

| Request | Answer |
|---|---|
| `Content-Length` and `Transfer-Encoding` both present, two `Content-Length` fields, a `Content-Length` that is not only digits (`+5`, `5, 5`) | 400 |
| Two `Transfer-Encoding` fields, `Transfer-Encoding` in an HTTP/1.0 request | 400 |
| A transfer coding other than `chunked` alone (`gzip`, `gzip, chunked`) | 501 |
| A line that ends with LF alone, a CR not followed by LF, a NUL or another control character | 400 |
| Whitespace between a field name and its colon, a folded field line (a line that starts with a space) | 400 |
| No `Host` field in HTTP/1.1, two `Host` fields | 400 |
| A request line that is not `METHOD target HTTP/1.x` with single spaces; a target that is not `/path`, `*` (for `OPTIONS`) or `http://...` | 400 |
| An HTTP version other than 1.0 and 1.1 | 505 |
| A chunk size that is not hexadecimal, has more than 16 digits or is followed by a space; chunk data not followed by CRLF | 400 |
| `Expect` with a value other than `100-continue` | 417 |
| A request line longer than `Limits.MaxStartLineBytes` (8 KiB) | 414 |
| A header section larger than `Limits.MaxHeaderBytes` (64 KiB), more than `Limits.MaxHeaderCount` (100) fields | 431 |
| A body larger than `Limits.MaxBodyBytes` (1 MiB) | 413 |

The limits are properties of `server.Limits` and may be changed before `Start`.

## 21.7 Reading messages without a connection

`HttpParser` is the parser both sides use. It reads bytes that are already in memory, so a program can check a message without a network:

```nz output="done POST /a [x=1] chunked True\nrefused 400: both Content-Length and Transfer-Encoding\nmore bytes needed\n"
package main;

import std.io.Console;
import std.text.Encoding;
import std.net.http.HttpHeadResult;
import std.net.http.HttpLimits;
import std.net.http.HttpParser;
import std.net.http.HttpRequest;

void Read(string text) {
    byte[] bytes = Encoding.UTF8.GetBytes(text);
    HttpLimits limits = new HttpLimits();
    HttpHeadResult result = HttpParser.ParseRequestHead(
        in bytes,
        0,
        bytes.Length,
        in limits,
        out HttpRequest? request
    );
    if (result.Done) {
        HttpRequest r = request!;
        Console.WriteLine($"done {r.Method} {r.Path} [{r.Query}] {result.Framing.ToString().ToLower()} {result.KeepAlive}");
    } else if (result.Refused) {
        Console.WriteLine($"refused {result.Status}: {result.Reason}");
    } else {
        Console.WriteLine("more bytes needed");
    }
}

void Main() {
    Read("POST /a?x=1 HTTP/1.1\r\nHost: h\r\nTransfer-Encoding: chunked\r\n\r\n");
    Read("POST / HTTP/1.1\r\nHost: h\r\nContent-Length: 3\r\nTransfer-Encoding: chunked\r\n\r\n");
    Read("GET / HTTP/1.1\r\nHost: h\r\n");
}
```

`ParseRequestHead` and `ParseResponseHead` read a head and say how its body is framed (`Framing`, `ContentLength`); `ChunkedDecoder` decodes a chunked body as its bytes arrive. A head that is not complete yet asks for more bytes; a refusal is final, whatever bytes come after it.

## 21.8 Where it runs

`std.net` and `std.net.http` use the POSIX sockets of Linux and macOS, and TLS works on both. A program that uses them is refused when it is built for Windows, WASI or the browser, and without the runtime (`--no-runtime`, NZ Bare). Every socket is closed when a program starts another one with `Process`, so a child never holds a connection of its parent.

Previous: [20. Module system and visibility rules](20-module-system-and-visibility.md#20-module-system-and-visibility-rules) · [Contents](README.md) · Next: [22. File system and OS interaction](22-file-system-and-os-interaction.md#22-file-system-and-os-interaction)
