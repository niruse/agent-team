"""Response headers, who a client is, the rate limit and the view-token gate. Nothing is written to disk.

Written for this service; nothing here is taken from another project."""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import threading
import time
from collections import OrderedDict
from collections.abc import Mapping

# Everything the page needs comes from this server: one stylesheet, one script, the JSON it polls.
# No inline script or style is allowed.
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
       "connect-src 'self'; manifest-src 'self'; form-action 'none'; base-uri 'none'; "
       "frame-ancestors 'none'; object-src 'none'")

HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Robots-Tag": "noindex, nofollow, noarchive",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",  # the one request that carries ?token= must not leak it onward
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

COOKIE = "__Host-board-view"       # __Host-: Secure, Path=/, no Domain, or the browser refuses it
COOKIE_MAX_AGE = 30 * 24 * 3600
TOKEN_PARAM = "token"
MAX_TOKEN = 200
MAX_QUERY = 512

STATIC_PER_MINUTE = 300
AUTH_TRIES = 10            # wrong tokens one client may send ...
AUTH_WINDOW = 900.0        # ... in a quarter of an hour; then that client waits for the window to end
STRONG_TOKEN = 32          # a token this long cannot be guessed, so the lockout is not needed for it
MAX_CLIENTS = 20_000       # how many clients one limiter remembers at a time
SHARED = "(everyone else)"  # the one counter for clients that arrive while the table is full
UNKNOWN = "(unknown)"      # the one counter for anything that is not an address
# What the operator's own proxy adds to every request (README, "Behind a proxy of your own"). The address is believed
# only beside the right secret.
PROXY_SECRET_HEADER, PROXY_CLIENT_HEADER = "x-proxy-secret", "x-proxy-client"
EXEMPT_PATHS = frozenset({"/healthz"})  # the host's health check


def visitor_address(headers: Mapping[str, str], peer: str | None, trusted_header: str) -> str:
    """Which address a request is counted under.

    Without a trusted header it is the address the connection came from. With one (set by the
    host's proxy, never by the visitor) the header wins. A forwarding chain is read from its end:
    the last entry is the one our own proxy wrote, anything before it was supplied by the caller. It may
    come in several lines, read as one. Any other header has one line with one address; with
    more, nobody can say which is the proxy's, and the address is unknown.
    """
    if trusted_header:
        lines = headers.getlist(trusted_header) if hasattr(headers, "getlist") else [headers.get(trusted_header, "")]
        chain = [entry for entry in (piece.strip() for piece in ",".join(lines).split(",")) if entry]
        if trusted_header != "x-forwarded-for" and max(len(lines), len(chain)) > 1:
            return UNKNOWN
        if chain:
            return chain[-1]
    return peer or ""


def counting_key(address: str) -> str:
    """One key per IPv4 address, one per IPv6 /64 (a single subscriber owns the whole /64),
    and a single shared key for everything that does not parse as an address."""
    try:
        parsed = ipaddress.ip_address(address.strip().removeprefix("[").removesuffix("]"))
    except ValueError:
        return UNKNOWN
    if isinstance(parsed, ipaddress.IPv6Address):
        if parsed.ipv4_mapped is not None:
            return parsed.ipv4_mapped.compressed
        return ipaddress.IPv6Network((int(parsed) >> 64 << 64, 64)).network_address.compressed + "/64"
    return parsed.compressed


class WindowLimiter:
    """At most `limit` hits per client in any window of `seconds`, counted in memory.

    A client's window opens with its first hit and closes `seconds` later; the next hit after that
    opens a new one. Windows all have the same length, so the table (kept in opening order) always
    has its expired windows at the front. Every call drops all of them from there. An OrderedDict does
    that in the same time for each; in a dict the search for the first one passes everything that was
    dropped before it, and a full table held the server for 0.1 to 0.2 s.

    The table never holds more than `max_clients` windows. When it is full, a client that is not
    in it is counted under one shared key instead of pushing somebody out, so a client that is
    being held back is never forgiven just because many other addresses showed up.
    """

    def __init__(self, limit: int, seconds: float, max_clients: int = MAX_CLIENTS) -> None:
        self.limit, self.seconds, self.max_clients = limit, float(seconds), max(2, max_clients)
        self._open: OrderedDict[str, _Window] = OrderedDict()
        self._lock = threading.Lock()

    def _drop_expired(self, now: float) -> None:
        while self._open:
            client = next(iter(self._open))
            if now - self._open[client].opened < self.seconds:
                return
            del self._open[client]

    def _window(self, client: str, now: float) -> "_Window":
        self._drop_expired(now)
        window = self._open.get(client)
        if window is None:
            if len(self._open) >= self.max_clients - 1 and client != SHARED:
                return self._window(SHARED, now)
            window = self._open[client] = _Window(now)
        return window

    def hit(self, client: str, now: float | None = None) -> "Verdict":
        """Count one request. `wait` is 0 when it may go ahead, otherwise the seconds until it may."""
        now = time.monotonic() if now is None else now
        with self._lock:
            window = self._window(client, now)
            if window.hits < self.limit:
                window.hits += 1
                return Verdict(0.0, False)
            first = not window.reported
            window.reported = True
            return Verdict(max(0.001, window.opened + self.seconds - now), first)

    def wait(self, client: str, now: float | None = None) -> float:
        """Without counting anything: the seconds this client still has to wait, 0 if none."""
        now = time.monotonic() if now is None else now
        with self._lock:
            self._drop_expired(now)
            window = self._open.get(client) or self._open.get(SHARED if len(self._open) >= self.max_clients - 1 else "")
            if window is None or window.hits < self.limit:
                return 0.0
            return max(0.001, window.opened + self.seconds - now)

    def __len__(self) -> int:
        return len(self._open)


class _Window:
    __slots__ = ("opened", "hits", "reported")

    def __init__(self, opened: float) -> None:
        self.opened, self.hits, self.reported = opened, 0, False


class Verdict(tuple):
    """(wait, first_refusal): `first_refusal` is true once per window, for one log line per client."""

    def __new__(cls, wait: float, first_refusal: bool):
        return super().__new__(cls, (wait, first_refusal))

    wait = property(lambda self: self[0])
    first_refusal = property(lambda self: self[1])


def host_allowed(host_header: str, allowed: tuple[str, ...]) -> bool:
    """True when no hosts are configured, or the request's Host (without its port) is one of them."""
    if not allowed:
        return True
    host = host_header.strip().lower()
    if host.startswith("["):  # an IPv6 address: only this computer's own can be on the list (config.LOCAL_HOSTS)
        end = host.find("]") + 1
        address, port = host[:end], host[end:]
        return address in allowed and (not port or port.startswith(":") and port[1:].isdecimal())
    return host.split(":", 1)[0] in allowed


def cookie_value(token: str) -> str:
    """What the cookie holds: a keyed hash of the token, so the token itself is never stored in a browser."""
    return hmac.new(token.encode(), b"agent-team board view cookie v1", hashlib.sha256).hexdigest()


def same(a: str, b: str) -> bool:
    """Constant-time comparison of two strings."""
    return hmac.compare_digest(a.encode(), b.encode())


def token_ok(token: str, offered: object) -> bool:
    return isinstance(offered, str) and 0 < len(offered) <= MAX_TOKEN and same(token, offered)


def through_proxy(secret: str, headers) -> bool:
    """The request carries the operator's own proxy's secret, exactly once. `headers`: a mapping with getlist()."""
    offered = headers.getlist(PROXY_SECRET_HEADER)
    return len(offered) == 1 and token_ok(secret, offered[0])


def cookie_ok(token: str, offered: object) -> bool:
    return isinstance(offered, str) and len(offered) == 64 and same(cookie_value(token), offered)
