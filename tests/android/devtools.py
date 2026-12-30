"""Looks into the page of a Chrome that is already running, by the Chrome DevTools protocol. The standard library only:
no package for WebSocket enters for this, and this is not a general one. It speaks to 127.0.0.1 and nothing else."""
from __future__ import annotations

import base64
import json
import os
import re
import socket
import struct
import time
import urllib.request
from urllib.parse import urlsplit

# Chrome asks every site for its icon by itself, and this one has none yet. Exactly that one answer is no error; when the site has an icon this goes.
NO_ICON = ("network", "Failed to load resource: the server responded with a status of 404 (Not Found)")
ICON = re.compile(r"http://127\.0\.0\.1:\d+/favicon\.ico")

TEXT, CONTINUED, CLOSE, PING, PONG = 1, 0, 8, 9, 10


class WebSocket:
    def __init__(self, port: int, path: str, timeout: float = 60) -> None:
        self.socket = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        self.rest = b""
        self.socket.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                             f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        while b"\r\n\r\n" not in self.rest:
            self._more()
        answer, self.rest = self.rest.split(b"\r\n\r\n", 1)
        if b" 101 " not in answer.split(b"\r\n")[0] + b" ":
            raise ConnectionError(f"DevTools refused: {answer.splitlines()[0].decode(errors='replace')}")

    def _more(self) -> None:
        data = self.socket.recv(1 << 16)
        if not data:
            raise ConnectionError("the browser closed the connection")
        self.rest += data

    def _take(self, count: int) -> bytes:
        while len(self.rest) < count:
            self._more()
        data, self.rest = self.rest[:count], self.rest[count:]
        return data

    def _frame(self, kind: int, data: bytes) -> None:
        size = len(data)
        head = bytes([0x80 | kind]) + (bytes([0x80 | size]) if size < 126 else bytes([0x80 | 126]) + struct.pack(">H", size) if size < 1 << 16 else bytes([0x80 | 127]) + struct.pack(">Q", size))
        mask = os.urandom(4)
        self.socket.sendall(head + mask + bytes(byte ^ mask[place % 4] for place, byte in enumerate(data)))

    def send(self, text: str) -> None:
        self._frame(TEXT, text.encode())

    def receive(self) -> str:
        message = b""
        while True:
            first, second = self._take(2)
            size = second & 0x7F
            if size > 125:
                size = struct.unpack(">H", self._take(2))[0] if size == 126 else struct.unpack(">Q", self._take(8))[0]
            data, kind = self._take(size), first & 0x0F
            if kind == PING:
                self._frame(PONG, data)
            elif kind == CLOSE:
                raise ConnectionError("the browser closed the connection")
            elif kind in (TEXT, CONTINUED):
                message += data
                if first & 0x80:
                    return message.decode()

    def close(self) -> None:
        self.socket.close()


class Page:
    """The one open page. `errors` holds what its console and its scripts complained about."""

    def __init__(self, port: int, wait: float = 60) -> None:
        self.errors: list[str] = []
        self.number = 0
        until = time.monotonic() + wait
        while True:                                  # the browser answers some moments after it was started
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10) as answer:
                    pages = [one for one in json.load(answer) if one.get("type") == "page" and one.get("webSocketDebuggerUrl")]
                if pages:
                    break
                problem = "it has no page open"
            except (OSError, ValueError) as error:
                problem = str(error)
            if time.monotonic() > until:
                raise ConnectionError(f"no page to look into on port {port}: {problem}")
            time.sleep(1)
        self.socket = WebSocket(port, urlsplit(pages[0]["webSocketDebuggerUrl"]).path)          # of what the browser names only the path counts
        for domain in ("Page", "Runtime", "Log"):
            self.send(f"{domain}.enable")

    def send(self, method: str, **params) -> dict:
        self.number += 1
        self.socket.send(json.dumps({"id": self.number, "method": method, "params": params}))
        while True:
            said = json.loads(self.socket.receive())
            if said.get("id") == self.number:
                if "error" in said:
                    raise RuntimeError(f"{method}: {said['error'].get('message')}")
                return said.get("result", {})
            self._heard(said.get("method"), said.get("params", {}))

    def _heard(self, method: str | None, params: dict) -> None:
        if method == "Runtime.exceptionThrown":
            details = params["exceptionDetails"]
            self.errors.append("exception: " + (details.get("exception", {}).get("description") or details.get("text", "")))
        elif method == "Log.entryAdded" and params["entry"].get("level") == "error":
            entry = params["entry"]
            address = entry.get("url", "")
            if not ((entry.get("source"), entry.get("text")) == NO_ICON and ICON.fullmatch(address)):
                self.errors.append(f"log: {entry.get('text', '')} ({address or 'no address'})")
        elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
            self.errors.append("console: " + " ".join(str(one.get("value", one.get("description", ""))) for one in params.get("args", [])))

    def js(self, expression: str):
        result = self.send("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in result:
            details = result["exceptionDetails"]
            raise RuntimeError(f"in the page: {details.get('exception', {}).get('description') or details.get('text')}: {expression[:200]}")
        return result["result"].get("value")

    def wait(self, expression: str, seconds: float = 30):
        """Until the expression is true in the page. The page may be changing meanwhile, so an error is only "not yet"."""
        until, last = time.monotonic() + seconds, None
        while time.monotonic() < until:
            try:
                last = self.js(expression)
                if last:
                    return last
            except RuntimeError as error:
                last = error
            time.sleep(0.2)
        raise AssertionError(f"not within {seconds} seconds: {expression[:300]} (last: {last})")

    def close(self) -> None:
        self.socket.close()
