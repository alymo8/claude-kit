#!/usr/bin/env python3
"""Check an HTML deck built from the present skill's template, then screenshot it.

Usage: check-deck.py DECK.html [--minutes N] [--slides 2,5] [--out DIR] [--no-render]

Checks: every ``<section class="slide">`` has a ``data-time="m:ss"`` start time,
the times rise, the last slide starts before ``--minutes``, and nothing loads
from the network. Then, unless ``--no-render``, the deck audits its own layout
in headless Chrome or Edge (text cut off, spilling or overlapping, images that
do not load, script errors), and every slide (or only ``--slides``) is rendered
at 1920x1080 into a new folder (``--out`` or a fresh temp dir). ``slide-NN.png``
is a slide with all its builds shown; ``slide-NN-builds.png`` is a sheet of its
builds in order, for slides that have any. Each path is printed so it can be
looked at. Exits 1 on a check failure, 2 when no browser is found
or ``--slides`` names a slide that does not exist.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

SLIDE = re.compile(r"<section\b[^>]*\bclass=\"[^\"]*\bslide\b[^\"]*\"[^>]*>", re.I)
TIME = re.compile(r"\bdata-time=\"(\d+):([0-5]\d)\"")
EXTERNAL = re.compile(
    r"(?:\b(?:src|href)\s*=\s*[\"']?|@import\s+[\"']?|url\(\s*[\"']?)(?:https?:)?//",
    re.I,
)
COMMENT = re.compile(r"<!--.*?-->", re.S)
START_SECONDS = 90
BROWSERS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)
NAMES = ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge")


def slide_times(html: str) -> list[str | None]:
    """Each slide's data-time value in order, or None where it is missing."""
    out = []
    for tag in SLIDE.findall(COMMENT.sub("", html)):
        match = TIME.search(tag)
        out.append(f"{match[1]}:{match[2]}" if match else None)
    return out


def seconds(value: str) -> int:
    minutes, secs = value.split(":")
    return int(minutes) * 60 + int(secs)


def problems(html: str, minutes: float) -> list[str]:
    """Every check failure, as one line each; empty when the deck is fine."""
    found = []
    times = slide_times(html)
    if not times:
        found.append('no <section class="slide"> found')
    for n, value in enumerate(times, 1):
        if value is None:
            found.append(f'slide {n}: missing data-time="m:ss"')
    known = [(n, seconds(v)) for n, v in enumerate(times, 1) if v]
    for (_, a), (n, b) in zip(known, known[1:], strict=False):
        if b <= a:
            found.append(f"slide {n}: start time out of order")
    if known and known[-1][1] >= minutes * 60:
        found.append(
            f"slide {known[-1][0]} starts at {times[known[-1][0] - 1]}, "
            f"not before {minutes:g}:00"
        )
    for match in EXTERNAL.finditer(COMMENT.sub("", html)):
        found.append(f"external resource near: {match.group(0)!r}")
    return found


def find_browser() -> str | None:
    override = os.environ.get("DECK_BROWSER")
    if override:
        return override
    for path in BROWSERS:
        if Path(path).is_file():
            return path
    for name in NAMES:
        if found := shutil.which(name):
            return found
    return None


def is_root() -> bool:
    """Whether this is root (a container), where Chrome needs --no-sandbox."""
    return hasattr(os, "geteuid") and os.geteuid() == 0


class Browser:
    """One headless browser page, driven over its DevTools socket (stdlib only)."""

    def __init__(self, exe: str) -> None:
        self.profile = Path(tempfile.mkdtemp(prefix="deck-profile-"))
        self.sock: socket.socket | None = None
        self.count = 0
        self.process = subprocess.Popen(
            [
                exe,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-first-run",
                "--disable-extensions",
                "--use-mock-keychain",  # no macOS keychain prompt
                *(["--no-sandbox"] if is_root() else []),
                "--remote-debugging-port=0",
                f"--user-data-dir={self.profile}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            self._connect()
        except BaseException:
            self.close()
            raise

    def __enter__(self) -> Browser:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _connect(self) -> None:
        port_file = self.profile / "DevToolsActivePort"
        deadline = time.monotonic() + START_SECONDS
        target = None
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        while target is None:
            if time.monotonic() > deadline or self.process.poll() is not None:
                raise RuntimeError("the browser did not start")
            try:
                port = int(port_file.read_text().split()[0])
                listing = f"http://127.0.0.1:{port}/json/list"
                with opener.open(listing, timeout=5) as reply:
                    pages = [t for t in json.load(reply) if t["type"] == "page"]
                target = pages[0]["webSocketDebuggerUrl"]
            except (OSError, ValueError, IndexError):
                time.sleep(0.1)
        path = target.split(str(port), 1)[1]
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n".encode()
        )
        head = b""
        while not head.endswith(b"\r\n\r\n"):
            head += self._read(1)
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise RuntimeError("the browser refused the DevTools connection")
        self.call("Page.enable")
        self.call(
            "Emulation.setDeviceMetricsOverride",
            width=1920,
            height=1080,
            deviceScaleFactor=1,
            mobile=False,
        )

    def _read(self, size: int) -> bytes:
        data = b""
        while len(data) < size:
            chunk = self.sock.recv(size - len(data))
            if not chunk:
                raise RuntimeError("the browser closed the connection")
            data += chunk
        return data

    def _send(self, text: str) -> None:
        data = text.encode()
        size = len(data)
        if size < 126:
            head = struct.pack("!BB", 0x81, 0x80 | size)
        elif size < 65536:
            head = struct.pack("!BBH", 0x81, 0xFE, size)
        else:
            head = struct.pack("!BBQ", 0x81, 0xFF, size)
        mask = os.urandom(4)
        body = bytes(byte ^ mask[n % 4] for n, byte in enumerate(data))
        self.sock.sendall(head + mask + body)

    def _receive(self) -> dict:
        text = b""
        while True:
            first, size = self._read(2)
            if size == 126:
                (size,) = struct.unpack("!H", self._read(2))
            elif size == 127:
                (size,) = struct.unpack("!Q", self._read(8))
            data = self._read(size)
            if first & 0x0F in (0, 1):  # text, or its continuation
                text += data
                if first & 0x80:
                    return json.loads(text)

    def call(self, method: str, **params: object) -> dict:
        self.count += 1
        self._send(json.dumps({"id": self.count, "method": method, "params": params}))
        while True:
            reply = self._receive()
            if reply.get("id") == self.count:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']['message']}")
                return reply["result"]

    def run(self, script: str) -> object:
        """The value of a JavaScript expression; a promise is awaited."""
        result = self.call(
            "Runtime.evaluate",
            expression=script,
            awaitPromise=True,
            returnByValue=True,
        )
        return result["result"].get("value")

    def open(self, url: str) -> None:
        self.call("Page.navigate", url=url)
        # The old page may still answer, and a deck rewrites its own #hash.
        wanted = json.dumps(url.split("#")[0])
        ready = f"location.href.split('#')[0] === {wanted} && document.readyState"
        deadline = time.monotonic() + 60
        while self.run(ready) != "complete":
            if time.monotonic() > deadline:
                raise RuntimeError(f"the page did not load: {url}")
            time.sleep(0.02)

    def shoot(self, png: Path) -> Path:
        shot = self.call("Page.captureScreenshot", format="png")
        png.write_bytes(base64.b64decode(shot["data"]))
        return png

    def close(self) -> None:
        if self.sock:
            try:
                self.call("Browser.close")  # also ends the browser's children
            except (OSError, RuntimeError):
                pass
            self.sock.close()
        else:
            self.process.terminate()
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        for _ in range(50):  # Windows holds the files for a moment longer
            shutil.rmtree(self.profile, ignore_errors=True)
            if not self.profile.exists():
                return
            time.sleep(0.1)


def audit(deck: Path, page: Browser) -> dict | None:
    """What the deck found in its own layout; None for a deck without an audit."""
    page.open(f"{deck.resolve().as_uri()}?audit")
    for _ in range(50):
        if found := page.run("document.documentElement.dataset.audit"):
            return json.loads(found)
        time.sleep(0.1)
    return None


def sheet(shots: list[Path], out: Path, page: Browser) -> Path:
    """One picture with a slide's builds in order, left to right."""
    columns = max(2, math.ceil(math.sqrt(len(shots))))
    cells = "".join(f'<img src="{shot.name}">' for shot in shots)
    grid = out.with_suffix(".html")
    grid.write_text(
        "<!doctype html><style>body{margin:0;background:#888;display:grid;gap:12px;"
        f"padding:12px;grid-template-columns:repeat({columns},1fr)}}"
        f"img{{width:100%}}</style>{cells}",
        encoding="utf-8",
    )
    page.open(grid.resolve().as_uri())
    page.shoot(out)
    grid.unlink()
    return out


def render(
    deck: Path, numbers: list[int], steps: list[int], out: Path, page: Browser
) -> list[Path]:
    """Screenshot the slides and their builds; return the PNGs to look at."""
    out.mkdir(parents=True, exist_ok=True)
    base = deck.resolve().as_uri()
    look_at = []
    for n in numbers:
        last = steps[n - 1]
        shots = []
        for step in range(last + 1):
            name = f"slide-{n:02d}" + ("" if step == last else f"-build-{step}")
            page.open(f"{base}?still={n}.{step}#{n}" + (f".{step}" if step else ""))
            shots.append(page.shoot(out / f"{name}.png"))
        look_at.append(shots[-1])
        if last:
            look_at.append(sheet(shots, out / f"slide-{n:02d}-builds.png", page))
    return look_at


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("deck", type=Path)
    parser.add_argument("--minutes", type=float, default=10)
    parser.add_argument("--slides", help="comma-separated slide numbers to render")
    parser.add_argument("--out", type=Path, help="screenshot folder (default: new)")
    parser.add_argument("--no-render", action="store_true")
    args = parser.parse_args(argv)

    html = args.deck.read_text(encoding="utf-8")
    times = slide_times(html)
    print(f"{len(times)} slides, starts: {', '.join(t or '?' for t in times)}")
    found = problems(html, args.minutes)
    for line in found:
        print(f"FAIL {line}")
    if found:
        return 1
    if args.no_render:
        return 0

    browser = find_browser()
    if not browser:
        print("no Chrome or Edge found; set DECK_BROWSER", file=sys.stderr)
        return 2
    numbers = (
        [int(n) for n in args.slides.split(",")]
        if args.slides
        else list(range(1, len(times) + 1))
    )
    if wrong := [n for n in numbers if not 1 <= n <= len(times)]:
        print(f"no slide {wrong[0]} in this deck", file=sys.stderr)
        return 2
    out = args.out or Path(tempfile.mkdtemp(prefix="deck-shots-"))
    try:
        with Browser(browser) as page:
            layout = audit(args.deck, page)
            if layout is None and "__faults" in html:
                for line in page.run("window.__faults") or []:
                    print(f"FAIL {line}")
                print("FAIL the deck's script did not finish")
                return 1
            if layout is None:
                print("no layout audit: not the current template", file=sys.stderr)
                layout = {"steps": [0] * len(times), "problems": []}
            for line in layout["problems"]:
                print(f"FAIL {line}")
            for png in render(args.deck, numbers, layout["steps"], out, page):
                print(png)
    except (OSError, RuntimeError) as error:
        print(f"rendering failed: {error}", file=sys.stderr)
        return 1
    return 1 if layout["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
