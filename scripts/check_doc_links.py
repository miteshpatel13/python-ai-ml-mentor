#!/usr/bin/env python3
"""Verify external documentation links over the network (standard library only).

By default checks every URL in context/official-documentation.md. With --all,
checks every external URL in the plugin's Markdown outside fenced code blocks.
Prints one line per URL and a summary; exits 1 if any URL fails.

    python3 scripts/check_doc_links.py [--all] [--timeout 15] [--workers 8]

Run it on a machine with internet access before publishing, and update the
"Status" column and dates in context/official-documentation.md.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "context" / "official-documentation.md"
URL_RE = re.compile(r"https?://[^\s)<>`|\"']+")
FENCE_RE = re.compile(r"^\s*```")
USER_AGENT = "python-ai-ml-mentor-link-check/1.0"


def urls_outside_code(text: str) -> list[str]:
    found: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            found.extend(u.rstrip(".,;:") for u in URL_RE.findall(line))
    return found


def collect(all_files: bool) -> list[str]:
    files = sorted(ROOT.rglob("*.md")) if all_files else [REGISTRY]
    urls: set[str] = set()
    for f in files:
        if ".git" in f.parts or "evals" in f.parts:
            continue
        urls.update(urls_outside_code(f.read_text(encoding="utf-8")))
    return sorted(u for u in urls if "example" not in u)


def check(url: str, timeout: float) -> tuple[str, str]:
    if not url.startswith(("https://", "http://")):
        return url, "FAIL unsupported scheme"
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})  # noqa: S310 (scheme checked above)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                final = resp.geturl()
                note = f" -> {final}" if final.rstrip("/") != url.rstrip("/") else ""
                return url, f"OK {resp.status}{note}"
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in {403, 405, 429, 501}:
                continue  # some sites reject HEAD; retry with GET
            return url, f"FAIL {exc.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return url, f"FAIL {type(exc).__name__}: {exc}"
    return url, "FAIL"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="check every external URL in the plugin")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    urls = collect(args.all)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda u: check(u, args.timeout), urls))
    failures = 0
    for url, status in results:
        print(f"{status:<60} {url}")
        failures += status.startswith("FAIL")
    print(f"\n{len(results) - failures}/{len(results)} OK")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
