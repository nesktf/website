#!/usr/bin/env python3
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import os
import sys
import threading
from typing import Optional

import requests

API_BASE = "https://neocities.org/api"
TIMEOUT = 60

NC = "\033[0m"
RED = "\033[0;31m"
GREEN = "\033[0;32m"

_print_lock = threading.Lock()


def log(msg: str, *, err: bool = False) -> None:
    stream = sys.stderr if err else sys.stdout
    with _print_lock:
        print(msg, file=stream, flush=True)


def sha1_file(path: str) -> str:
    digest = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class NeocitiesClient:
    def __init__(self, api_key: str, site_dir: str, verbose: bool = False):
        self.api_key = api_key
        self.site_dir = os.path.abspath(site_dir)
        self.verbose = verbose
        self.headers = {"Authorization": f"Bearer {api_key}"}

    def _get_json(self, endpoint: str) -> dict:
        resp = requests.get(
            f"{API_BASE}/{endpoint}", headers=self.headers, timeout=TIMEOUT
        )
        data = resp.json()
        if not resp.ok or data.get("result") != "success":
            raise RuntimeError(f"Neocities API error ({endpoint}): {resp.text}")
        return data

    def info(self) -> dict:
        return self._get_json("info")

    def list_remote_sums(self) -> dict[str, str]:
        data = self._get_json("list")
        return {
            entry["path"]: entry.get("sha1_hash", "")
            for entry in data.get("files", [])
            if not entry.get("is_directory", False)
        }

    def list_local_files(self) -> list[str]:
        files: list[str] = []
        for root, _, filenames in os.walk(self.site_dir):
            for name in filenames:
                full_path = os.path.join(root, name)
                rel = os.path.relpath(full_path, self.site_dir)
                files.append(rel.replace(os.sep, "/"))
        files.sort()
        return files

    def pending_changes(self) -> tuple[list[str], list[str]]:
        local_sums = {
            rel: sha1_file(os.path.join(self.site_dir, rel))
            for rel in self.list_local_files()
        }
        remote_sums = self.list_remote_sums()

        to_upload = sorted(
            rel
            for rel, checksum in local_sums.items()
            if remote_sums.get(rel) != checksum
        )
        to_delete = sorted(rel for rel in remote_sums if rel not in local_sums)
        return to_upload, to_delete

    def upload_file(self, rel_path: str) -> bool:
        rel_posix = rel_path.replace(os.sep, "/").lstrip("/")
        full_path = os.path.join(self.site_dir, rel_posix)
        if not os.path.isfile(full_path):
            log(
                f"{RED}[FAIL]{NC} '{rel_posix}' is not a file or doesn't exist.",
                err=True,
            )
            return False

        try:
            with open(full_path, "rb") as f:
                resp = requests.post(
                    f"{API_BASE}/upload",
                    headers=self.headers,
                    files={rel_posix: (os.path.basename(full_path), f)},
                    timeout=TIMEOUT,
                )
            ok = resp.ok and resp.json().get("result") == "success"
        except Exception as exc:
            log(f"{RED}[FAIL]{NC} {rel_posix}", err=True)
            if self.verbose:
                log(f"Error: {exc}", err=True)
            return False

        if ok:
            log(f"{GREEN}[UPLOAD]{NC} {rel_posix}")
            return True

        log(f"{RED}[FAIL]{NC} {rel_posix}", err=True)
        if self.verbose:
            log(f'Server returned: "{resp.text}"', err=True)
        return False

    def delete_file(self, rel_path: str) -> bool:
        rel_posix = rel_path.replace(os.sep, "/").lstrip("/")
        try:
            resp = requests.post(
                f"{API_BASE}/delete",
                headers=self.headers,
                data={"filenames[]": rel_posix},
                timeout=TIMEOUT,
            )
            ok = resp.ok and resp.json().get("result") == "success"
        except Exception as exc:
            log(f"{RED}[FAIL]{NC} {rel_posix}", err=True)
            if self.verbose:
                log(f"Error: {exc}", err=True)
            return False

        if ok:
            log(f"{GREEN}[DELETE]{NC} {rel_posix}")
            return True

        log(f"{RED}[FAIL]{NC} {rel_posix}", err=True)
        if self.verbose:
            log(f'Server returned: "{resp.text}"', err=True)
        return False

    def push(self, max_workers: int) -> bool:
        to_upload, to_delete = self.pending_changes()
        if not to_upload and not to_delete:
            log("The site is up to date.")
            return True

        tasks: list[tuple[str, str]] = [("upload", path) for path in to_upload] + [
            ("delete", path) for path in to_delete
        ]

        all_ok = True
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(
                    self.upload_file if action == "upload" else self.delete_file,
                    rel_path,
                )
                for action, rel_path in tasks
            ]
            for fut in as_completed(futures):
                if not fut.result():
                    all_ok = False
        return all_ok

    def download_backup(self, max_workers: int) -> bool:
        site_name = self.info()["info"]["sitename"]
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        backup_dir = os.path.abspath(f"{site_name}-{stamp}")
        os.makedirs(backup_dir, exist_ok=True)
        remote_files = sorted(self.list_remote_sums().keys())

        def fetch_one(rel_path: str) -> bool:
            url = f"https://{site_name}.neocities.org/{rel_path}"
            dest = os.path.join(backup_dir, rel_path)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            try:
                resp = requests.get(url, timeout=TIMEOUT)
                resp.raise_for_status()
                with open(dest, "wb") as f:
                    f.write(resp.content)
                log(f"{GREEN}[OK]{NC} {rel_path}")
                return True
            except Exception as exc:
                log(f"{RED}[FAIL]{NC} {rel_path}", err=True)
                if self.verbose:
                    log(f"Error: {exc}", err=True)
                return False

        all_ok = True
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(fetch_one, rel) for rel in remote_files]
            for fut in as_completed(futures):
                if not fut.result():
                    all_ok = False
        return all_ok


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="upload.py",
        description="Upload and sync the exported static website to Neocities.",
    )
    parser.add_argument(
        "-d",
        "--dir",
        dest="site_dir",
        default="build/site",
        help="Site directory to upload (default: build/site)",
    )
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=4,
        help="Number of concurrent tasks (default: 4)",
    )
    parser.add_argument(
        "-V",
        "--verbose",
        action="store_true",
        help="Print detailed error responses from the server",
    )

    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("push", help="Upload changed files and delete removed remote files")
    sub.add_parser("status", help="Show pending uploads and deletions")

    list_cmd = sub.add_parser("list", help="List remote or local files")
    list_cmd.add_argument(
        "--local", action="store_true", help="List local files instead of remote files"
    )

    sub.add_parser("info", help="Display Neocities site info")
    sub.add_parser("download", help="Download a backup of the remote site")

    up_cmd = sub.add_parser("upload", help="Upload a single file")
    up_cmd.add_argument("file", help="Path relative to the site directory")

    del_cmd = sub.add_parser("delete", help="Delete a single file from the remote")
    del_cmd.add_argument("file", help="Path relative to the site directory")

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.jobs < 1:
        log(f"{RED}--jobs must be at least 1.{NC}", err=True)
        return 1

    needs_dir = args.command in {"push", "status", "upload"} or (
        args.command == "list" and args.local
    )
    if needs_dir and not os.path.isdir(args.site_dir):
        log(f"{RED}Site directory does not exist: {args.site_dir}{NC}", err=True)
        return 1

    if args.command == "list" and args.local:
        client = NeocitiesClient("", args.site_dir, verbose=args.verbose)
        for rel in client.list_local_files():
            print(rel)
        return 0

    api_key = os.environ.get("NEOCITIES_API_KEY", "").strip()
    if not api_key:
        log(f"{RED}NEOCITIES_API_KEY environment variable is not set.{NC}", err=True)
        return 1

    client = NeocitiesClient(api_key, args.site_dir, verbose=args.verbose)

    if args.command == "info":
        print(json.dumps(client.info(), indent=2))
        return 0

    if args.command == "list":
        for rel in sorted(client.list_remote_sums().keys()):
            print(rel)
        return 0

    if args.command == "status":
        to_upload, to_delete = client.pending_changes()
        if not to_upload and not to_delete:
            print("The site is up to date.")
            return 0
        print("Pending changes on the remote:")
        for rel in to_upload:
            print(f"upload\t{rel}")
        for rel in to_delete:
            print(f"delete\t{rel}")
        return 0

    if args.command == "push":
        return 0 if client.push(args.jobs) else 1

    if args.command == "upload":
        return 0 if client.upload_file(args.file) else 1

    if args.command == "delete":
        return 0 if client.delete_file(args.file) else 1

    if args.command == "download":
        return 0 if client.download_backup(args.jobs) else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
