"""Whether the phone is without a network, proved without its browser: the emulated Android reaches a small listener of ours on
this machine at 10.0.2.2, and nothing of that leaves the machine.

    python -m tests.android.alone       # at the end of emulator.sh: once while the network is on, then the network goes off

A connection that fails is a proof only when the same one succeeded before (the control)."""
from __future__ import annotations

import os
import re
import secrets
import socket
import subprocess
import threading
import time

from tests.android.adb import Adb

HERE = "10.0.2.2"                 # this machine's 127.0.0.1, as the emulator's own network calls it
PORT = 18765
OUTSIDE = {"ip": "203.0.113.1", "ip -6": "2001:db8::1"}       # kept for examples, nobody's; asking for the way to them sends nothing
NO_WAY = r"Network is unreachable|No route to host"
SUCCEEDED = "succeeded"
BROKEN = (OSError, RuntimeError, subprocess.SubprocessError)


class NotAlone(Exception):
    """The phone still reaches the network, or may, or was somewhere else than on our own pages. The run stops."""


class Listener:
    """It says a word that nobody can guess to whoever connects, and counts them. Only this machine reaches it."""

    def __init__(self) -> None:
        self.word, self.came = secrets.token_hex(8), 0

    def __enter__(self) -> Listener:
        self.server = socket.create_server(("127.0.0.1", PORT))
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_) -> None:
        self.server.shutdown(socket.SHUT_RDWR)          # closing alone does not wake the one who waits there, and he would hold the port
        self.thread.join(5)
        self.server.close()

    def _serve(self) -> None:
        while True:
            try:
                connection, _ = self.server.accept()
                self.came += 1
                with connection:
                    connection.sendall(self.word.encode() + b"\n")
            except ConnectionError:
                continue
            except OSError:
                return

    def answers(self) -> bool:
        with socket.create_connection(("127.0.0.1", PORT), timeout=5) as connection:
            return connection.makefile().readline().strip() == self.word


def connect(adb: Adb) -> str:
    """What the phone's own `nc` says of a connection to the listener. (Android has it in its toybox; the end of the line is its exit code.)"""
    return " ".join(adb.shell(f"nc -n -w 5 -W 5 {HERE} {PORT} < /dev/null 2>&1; echo \"ended $?\"").split())


def control(adb: Adb, seconds: float = 20) -> str:
    """While the network is on: "succeeded", or why not. A phone without `nc` is one of the reasons. It is asked again for
    a while, because the network may come up a moment after Android."""
    until = time.monotonic() + seconds
    while True:
        try:
            with Listener() as listener:
                said = connect(adb)
                if listener.word in said:
                    return SUCCEEDED
        except BROKEN as error:
            said = f"{type(error).__name__}: {error}"
        if time.monotonic() > until:
            return f"did not succeed: {said[:200]}"
        time.sleep(1)


def prove(adb: Adb) -> None:
    """After the network went off, and only after a control that succeeded. Everything but the one expected answer to each question stops the run."""
    try:
        word = adb.network()
        with Listener() as listener:
            said = connect(adb)
            works = listener.answers()             # also lets everybody in who came before it
            came = listener.came - 1
        ways = {address: " ".join(adb.shell(f"{ip} route get {address} 2>&1 || true").split()) for ip, address in OUTSIDE.items()}
    except BROKEN as error:
        raise NotAlone(f"no clear answer to whether the phone has a network: {type(error).__name__}: {error}") from error
    if word != "none":
        raise NotAlone(f"Android has a network ({word})")
    if not works:
        raise NotAlone("our listener does not answer this machine either, so nothing is proved")
    if came or listener.word in said:
        raise NotAlone(f"the phone reached {HERE}")
    if not re.search(rf"(?:{NO_WAY}|[Tt]imeout|timed out).* ended [1-9]\d*$", said) or re.search(r"ended 12[67]$", said):
        raise NotAlone(f"no clear answer to whether the phone reaches {HERE}: {said[:200]}")
    for address, way in ways.items():
        if not re.search(NO_WAY, way) or " dev " in way:
            raise NotAlone(f"no clear answer that there is no way to {address}: {way[:200]}")
    print(f"No network, asked without the browser: Android says {word}; {HERE}: {said[:120]}; " + "; ".join(f"{address}: {way[:120]}" for address, way in ways.items()))


def cut_off(adb: Adb, seconds: float = 30) -> None:
    until, last = time.monotonic() + seconds, ""
    while True:
        try:
            adb.cut_off()
            if (last := adb.network()) == "none":
                return
        except BROKEN as error:             # a service that is not up yet
            last = str(error)
        if time.monotonic() > until:
            raise NotAlone(f"Android's network could not be switched off: {last}")
        time.sleep(1)


def main() -> None:
    adb = Adb()
    try:
        result = control(adb)
    finally:
        cut_off(adb)                # whatever the control said
    print(f"A connection from the phone to this machine while its network was on: {result}\nThen its network was switched off")
    if name := os.environ.get("GITHUB_ENV"):        # for the next steps of the same job
        with open(name, "a", encoding="utf-8") as file:
            file.write(f"ANDROID_CONTROL={SUCCEEDED if result == SUCCEEDED else 'failed'}\n")


if __name__ == "__main__":
    main()
