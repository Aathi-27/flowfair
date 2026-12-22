#!/usr/bin/env python3
"""Create (or update) the FlowFair web service on Render and report its URL."""
import json
import pathlib
import sys
import urllib.error
import urllib.request

API = "https://api.render.com/v1"
KEY = pathlib.Path("/home/sandbox/.secrets/render_api_key").read_text().strip()
NEON = pathlib.Path("/home/sandbox/.vault/neon-database-url-v2-334bdd/password").read_text().strip()
OWNER_ID = "tea-dah47jht0dsc73egj4hg"


def call(method, path, payload=None):
    url = f"{API}{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {KEY}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=90) as res:
            body = res.read().decode()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        raise SystemExit(f"{method} {path} -> {err.code}: {err.read().decode()[:800]}")


def find_service():
    services = call("GET", "/services?limit=50")
    for item in services:
        svc = item.get("service", item)
        if svc.get("name") == "flowfair":
            return svc
    return None


def create():
    body = {
        "type": "web_service",
        "name": "flowfair",
        "ownerId": OWNER_ID,
        "repo": "https://github.com/Aathi-27/flowfair",
        "branch": "main",
        "autoDeploy": "yes",
        "serviceDetails": {
            "env": "docker",
            "plan": "free",
            "region": "singapore",
            "healthCheckPath": "/api/health",
            "envSpecificDetails": {"dockerfilePath": "./Dockerfile"},
        },
        "envVars": [
            {"key": "DATABASE_URL", "value": NEON},
            {"key": "JWT_SECRET", "generateValue": True},
            {"key": "SEED_ON_START", "value": "1"},
            {"key": "DEMO_MODE", "value": "1"},
            {"key": "TICK_SECONDS", "value": "1"},
            {"key": "WEB_CONCURRENCY", "value": "1"},
        ],
    }
    res = call("POST", "/services", body)
    return res.get("service", res)


def status(service_id):
    svc = call("GET", f"/services/{service_id}")
    return svc.get("service", svc)


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "create"
    svc = find_service()
    if action == "create":
        if svc:
            print("exists", svc["id"], svc.get("serviceDetails", {}).get("url"))
        else:
            svc = create()
            print("created", svc["id"], svc.get("serviceDetails", {}).get("url"))
    else:
        if not svc:
            raise SystemExit("no service named flowfair")
        info = status(svc["id"])
        print(json.dumps({
            "id": info.get("id"),
            "url": info.get("serviceDetails", {}).get("url"),
            "suspended": info.get("suspended"),
            "type": info.get("type"),
        }, indent=2))
