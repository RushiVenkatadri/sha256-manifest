#!/usr/bin/env python3
"""Recursively scan a directory and generate a SHA-256 manifest file."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

BLOCK_SIZE = 65536  # 64 KiB read buffer


def hash_file(path: Path) -> str:
    """Return the hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(BLOCK_SIZE):
            h.update(chunk)
    return h.hexdigest()


def scan_directory(root: Path, relative: bool = False) -> dict[str, str]:
    """Walk *root* recursively and return {relative_path: sha256_hex}."""
    manifest: dict[str, str] = {}
    for entry in sorted(root.rglob("*")):
        if entry.is_file():
            key = entry.relative_to(root).as_posix() if relative else str(entry)
            manifest[key] = hash_file(entry)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a SHA-256 manifest for all files in a directory tree."
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Root directory to scan",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output file (default: print to stdout)",
    )
    parser.add_argument(
        "--relative",
        action="store_true",
        help="Use paths relative to the scanned directory",
    )
    parser.add_argument(
        "--format",
        choices={"json", "sha256sum"},
        default="sha256sum",
        help="Output format (default: sha256sum-style lines)",
    )
    parser.add_argument(
        "--verify",
        type=Path,
        default=None,
        metavar="MANIFEST",
        help="Verify files against an existing manifest (implies --format json; "
             "accepts both sha256sum-style and JSON manifests)",
    )
    args = parser.parse_args()

    if not args.directory.is_dir():
        parser.error(f"Not a directory: {args.directory}")

    manifest = scan_directory(args.directory, relative=args.relative)

    # ── Verify mode ────────────────────────────────────────────────
    if args.verify:
        existing = load_manifest(args.verify)
        results = verify_manifest(manifest, existing, args.directory)
        print_verify_results(results, args.output)
        sys.exit(0 if all(r["status"] == "ok" for r in results) else 1)

    # ── Generate mode ──────────────────────────────────────────────
    out_fh = open(args.output, "w") if args.output else sys.stdout
    try:
        if args.format == "json":
            json.dump(manifest, out_fh, indent=2)
            out_fh.write("\n")
        else:
            for path, digest in manifest.items():
                out_fh.write(f"{digest}  {path}\n")
    finally:
        if args.output and out_fh is not sys.stdout:
            out_fh.close()


# ── Verify helpers (only imported when needed) ──────────────────────


def load_manifest(path: Path) -> dict[str, str]:
    """Read a manifest file — auto-detect JSON or sha256sum format."""
    text = path.read_text()
    # Try JSON first
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass

    # sha256sum-style: "<digest>  <path>"
    result: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # sha256sum uses two spaces or a single space as separator
        parts = line.split(None, 1)
        if len(parts) == 2:
            result[parts[1]] = parts[0]
    return result


def verify_manifest(
    current: dict[str, str], expected: dict[str, str], root: Path
) -> list[dict]:
    """Compare current hashes against expected. Returns a list of result dicts."""
    results: list[dict] = []
    all_keys = set(current) | set(expected)

    for key in sorted(all_keys):
        if key not in current:
            results.append({"path": key, "status": "missing", "expected": expected[key]})
        elif key not in expected:
            results.append({"path": key, "status": "extra"})
        elif current[key] != expected[key]:
            results.append(
                {
                    "path": key,
                    "status": "changed",
                    "expected": expected[key],
                    "found": current[key],
                }
            )
        else:
            results.append({"path": key, "status": "ok"})
    return results


def print_verify_results(results: list[dict], output: Path | None) -> None:
    """Print verification results."""
    out_fh = open(output, "w") if output else sys.stdout
    ok_count = sum(1 for r in results if r["status"] == "ok")
    problem_count = len(results) - ok_count

    try:
        for r in results:
            match r["status"]:
                case "ok":
                    continue  # silence OK entries unless you want --verbose
                case "missing":
                    out_fh.write(f"MISSING  {r['path']}\n")
                case "extra":
                    out_fh.write(f"EXTRA    {r['path']}\n")
                case "changed":
                    out_fh.write(f"CHANGED  {r['path']}\n")
                    out_fh.write(f"  expected: {r['expected']}\n")
                    out_fh.write(f"  found:    {r['found']}\n")

        total = len(results)
        out_fh.write(
            f"\n{total} total — {ok_count} ok, {problem_count} problem(s)\n"
        )
    finally:
        if output and out_fh is not sys.stdout:
            out_fh.close()


if __name__ == "__main__":
    main()