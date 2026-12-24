import argparse
import json
import os

import httpx


def request(method: str, path: str, token: str | None = None, data: dict | None = None) -> object:
    base = os.getenv("YAKA_API_URL", "http://localhost:8000").rstrip("/")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = httpx.request(method, f"{base}{path}", headers=headers, json=data, timeout=30)
    response.raise_for_status()
    return response.json()


def main() -> None:
    parser = argparse.ArgumentParser(prog="yaka")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("health")
    providers = sub.add_parser("providers")
    providers_sub = providers.add_subparsers(dest="providers_command", required=True)
    providers_sub.add_parser("list")
    args = parser.parse_args()

    if args.command == "init":
        print("YAKA.AI initialized for Docker deployment. Copy .env.example to .env.")
    elif args.command == "health":
        print(json.dumps(request("GET", "/health"), indent=2))
    elif args.command == "providers" and args.providers_command == "list":
        token = os.getenv("YAKA_TOKEN")
        print(json.dumps(request("GET", "/api/providers", token), indent=2))


if __name__ == "__main__":
    main()
