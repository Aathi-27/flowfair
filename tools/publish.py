#!/usr/bin/env python3
"""Publish the working tree (text and binary) and attach the demo video to a release."""
import base64
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

OWNER = "Aathi-27"
REPO = "flowfair"
BRANCH = "main"
ROOT = pathlib.Path("/workspace/flowfair")
TOKEN = pathlib.Path("/home/sandbox/.secrets/gh_flowfair_token").read_text().strip()

SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", "dist", "static", "data"}
SKIP_SUFFIX = {".db", ".pyc", ".log"}


def call(method, path, payload=None, raw=None, content_type="application/json"):
    url = path if path.startswith("https://") else f"https://api.github.com{path}"
    data = raw if raw is not None else (json.dumps(payload).encode() if payload is not None else None)
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"token {TOKEN}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=120) as res:
            body = res.read().decode()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        raise SystemExit(f"{method} {path} -> {err.code}: {err.read().decode()[:500]}")


def collect():
    entries = []
    binary = 0
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts) or path.is_dir():
            continue
        if path.suffix in SKIP_SUFFIX or path.name == ".env":
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode()
            entries.append({"path": str(rel), "mode": "100644", "type": "blob", "content": text})
        except UnicodeDecodeError:
            blob = call("POST", f"/repos/{OWNER}/{REPO}/git/blobs",
                        {"content": base64.b64encode(raw).decode(), "encoding": "base64"})
            entries.append({"path": str(rel), "mode": "100644", "type": "blob", "sha": blob["sha"]})
            binary += 1
    return entries, binary


def main():
    message = sys.argv[1] if len(sys.argv) > 1 else "Update FlowFair"
    entries, binary = collect()
    print(f"pushing {len(entries)} files ({binary} binary)")

    head = call("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}")
    tree = call("POST", f"/repos/{OWNER}/{REPO}/git/trees", {"tree": entries})
    commit = call("POST", f"/repos/{OWNER}/{REPO}/git/commits",
                  {"message": message, "tree": tree["sha"], "parents": [head["object"]["sha"]]})
    call("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}", {"sha": commit["sha"], "force": True})
    print("commit", commit["sha"][:10])

    video = ROOT / "docs/media/flowfair-demo.mp4"
    if video.exists():
        releases = call("GET", f"/repos/{OWNER}/{REPO}/releases")
        tag = "v0.2-round2-demo"
        existing = next((r for r in releases if r.get("tag_name") == tag), None)
        if existing is None:
            existing = call("POST", f"/repos/{OWNER}/{REPO}/releases", {
                "tag_name": tag,
                "name": "FlowFair Round 2 demo video",
                "body": "Silent screen recording of the hosted prototype: booking, pump token, metered "
                        "delivery, settlement, then a dry run that trips the pump. The pump, sensor and "
                        "faults are simulated and payment is a test-credit ledger.",
            })
        assets = call("GET", f"/repos/{OWNER}/{REPO}/releases/{existing['id']}/assets")
        if not any(a.get("name") == video.name for a in assets):
            query = urllib.parse.urlencode({"name": video.name})
            asset = call(
                "POST",
                f"https://uploads.github.com/repos/{OWNER}/{REPO}/releases/{existing['id']}/assets?{query}",
                raw=video.read_bytes(),
                content_type="video/mp4",
            )
            print("asset", asset.get("browser_download_url"))
        else:
            found = next(a for a in assets if a.get("name") == video.name)
            print("asset", found.get("browser_download_url"))


if __name__ == "__main__":
    main()
