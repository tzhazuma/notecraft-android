#!/usr/bin/env python3
"""Publish one NoteCraft APK asset into the shared ArtCraft suite release feed
(tzhazuma/artcraft-android, release v2026.12.22) and refresh its SHA256SUMS.txt
from GitHub's reported asset digests (no APKs are downloaded).

Usage:
    publish-suite-asset.py --apk <path/to.apk> --asset-name <name.apk>
                           [--repo tzhazuma/artcraft-android] [--tag v2026.12.22]

Requires the `gh` CLI authenticated via GH_TOKEN/GITHUB_TOKEN with access to the
target repo (the default workflow token is scoped to this repo only, so the
workflow passes a dedicated secret).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time


def run(args):
    return subprocess.run(args, capture_output=True, text=True)


def gh_retry(args, attempts=6, delay=3):
    last = None
    for i in range(attempts):
        p = run(args)
        if p.returncode == 0:
            return p
        last = p
        time.sleep(delay + i)
    return last


def get_assets(repo, tag):
    for i in range(8):
        p = run(["gh", "api", f"repos/{repo}/releases/tags/{tag}"])
        if p.returncode == 0 and p.stdout.strip():
            try:
                return json.loads(p.stdout).get("assets", [])
            except Exception:
                pass
        time.sleep(2 + i)
    raise SystemExit(f"failed to read release {repo}@{tag}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk", required=True)
    ap.add_argument("--asset-name", required=True)
    ap.add_argument("--repo", default="tzhazuma/artcraft-android")
    ap.add_argument("--tag", default="v2026.12.22")
    args = ap.parse_args()

    if not os.path.isfile(args.apk):
        raise SystemExit(f"APK not found: {args.apk}")
    if not args.asset_name.endswith(".apk"):
        raise SystemExit("--asset-name must end with .apk")

    tmp = tempfile.mkdtemp(prefix="suite-upload-")
    try:
        staged = os.path.join(tmp, args.asset_name)
        shutil.copyfile(args.apk, staged)

        # Only ever touch our own filename and SHA256SUMS.txt.
        p = gh_retry(["gh", "release", "upload", args.tag, "-R", args.repo, staged, "--clobber"], attempts=5)
        if p.returncode != 0:
            print(p.stdout)
            print(p.stderr, file=sys.stderr)
            raise SystemExit(f"failed to upload {args.asset_name}")

        assets = get_assets(args.repo, args.tag)
        lines = []
        for a in sorted(assets, key=lambda x: x["name"]):
            nm = a["name"]
            if nm == "SHA256SUMS.txt":
                continue
            dig = (a.get("digest") or "").replace("sha256:", "").strip()
            if len(dig) == 64:
                lines.append(f"{dig}  {nm}")
        sums = os.path.join(tmp, "SHA256SUMS.txt")
        with open(sums, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))
        print(f"SHA256SUMS entries={len(lines)}")

        p = gh_retry(["gh", "release", "upload", args.tag, "-R", args.repo, sums, "--clobber"], attempts=5)
        if p.returncode != 0:
            print(p.stderr, file=sys.stderr)
            raise SystemExit("failed to upload SHA256SUMS.txt")

        assets = get_assets(args.repo, args.tag)
        ours = [a for a in assets if a["name"] == args.asset_name]
        if not ours:
            raise SystemExit(f"uploaded asset {args.asset_name} not visible in release")
        a = ours[0]
        print(
            "ASSET_OK name={} size={} sha256={} url={}".format(
                a["name"], a["size"], a.get("digest", ""), a.get("browser_download_url", "")
            )
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
