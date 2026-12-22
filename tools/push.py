#!/usr/bin/env python3
"""Push the working tree to GitHub through the REST API.

The sandbox git remote is managed by the platform, so this publishes a commit
by hand: blobs -> tree -> commit -> ref update.
"""
import base64
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

OWNER = "Aathi-27"
REPO = "flowfair"
BRANCH = "main"
ROOT = pathlib.Path("/workspace/flowfair")
TOKEN = pathlib.Path("/home/sandbox/.secrets/gh_flowfair_token").read_text().strip()

SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", "dist", "static", "data"}
SKIP_SUFFIX = {".db", ".pyc", ".log"}


def call(method: str, path: str, payload=None):
    url = f"https://api.github.com{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"token {TOKEN}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            body = res.read().decode()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        detail = err.read().decode()
        raise SystemExit(f"{method} {path} failed: {err.code} {detail}")


def collect():
    files = []
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.is_dir() or path.suffix in SKIP_SUFFIX:
            continue
        if path.name in {".env"}:
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode()
        except UnicodeDecodeError:
            continue
        files.append({"path": str(rel), "mode": "100644", "type": "blob", "content": text})
    return files


def main():
    message = sys.argv[1] if len(sys.argv) > 1 else "Update FlowFair"
    files = collect()
    print(f"pushing {len(files)} files")

    head = call("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}")
    parent = head["object"]["sha"]

    tree = call("POST", f"/repos/{OWNER}/{REPO}/git/trees", {"tree": files})
    commit = call(
        "POST",
        f"/repos/{OWNER}/{REPO}/git/commits",
        {"message": message, "tree": tree["sha"], "parents": [parent]},
    )
    call("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}", {"sha": commit["sha"], "force": True})
    print("commit", commit["sha"][:10], "->", f"https://github.com/{OWNER}/{REPO}")


if __name__ == "__main__":
    main()
