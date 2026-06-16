# SHA-256 File Integrity Manifest

A lightweight Python tool to **generate** and **verify** SHA-256 manifests for
directory trees — a foundational building block for file integrity monitoring.

## 🔐 Cybersecurity Context

This tool lives at the intersection of several security disciplines:

| Domain | Application |
|---|---|
| **File Integrity Monitoring (FIM)** | Detect unauthorized file modifications, malware injection, or accidental corruption by comparing current hashes against a trusted baseline. |
| **Software Supply Chain Security** | Generate SLSA-compatible provenance — verify that artifacts haven't been altered between build, staging, and production. |
| **Digital Forensics & Incident Response** | A pre-incident manifest lets responders quickly pinpoint exactly which files were added, modified, or deleted during an intrusion. |
| **Compliance** | Satisfies integrity verification requirements in frameworks like **PCI-DSS** (Req 11.5), **NIST SP 800-53** (SI-7), and **SOC 2**. |
| **DevSecOps / CI/CD** | Add a `--verify` step in your pipeline to catch unexpected file drift before a deployment. |

## Features

- **SHA-256** — industry-standard cryptographic hash (no collisions known).
- **Buffered reading** (64 KiB blocks) — handles multi-GB files without exhausting memory.
- **Deterministic output** — files are traversed in sorted order.
- **Two output formats** — `sha256sum`-style (interoperable with GNU coreutils) and JSON.
- **Built-in verification** — compares a scanned directory against an existing manifest and reports missing / extra / changed files.
- **Format auto-detection** during verify — accepts both `sha256sum`-style and JSON manifests.

## Installation

```bash
# Download the script
curl -O https://raw.githubusercontent.com/RushiVenkatadri/sha256-manifest/main/sha256_manifest.py

# Make it executable (optional)
chmod +x sha256_manifest.py
```

Requires Python 3.8+ (no third-party dependencies).

## Usage

### Generate a manifest

```bash
# sha256sum-style (default)
python sha256_manifest.py /path/to/dir -o manifest.sha256

# JSON format
python sha256_manifest.py /path/to/dir --format json -o manifest.json

# Use relative paths
python sha256_manifest.py /path/to/dir --relative -o manifest.sha256
```

Sample output (`sha256sum` format):

```
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  README.md
a591a6d40bf420404a011733cfb7b190d62c65bf0bcda190f400c0b3a6b8f1e3  src/main.py
```

### Verify files against a manifest

```bash
python sha256_manifest.py /path/to/dir --verify manifest.sha256
```

Output (only problems and a summary are printed):

```
MISSING  config.json
EXTRA    backup.tmp
CHANGED  src/main.py
  expected: a591a6d40bf420404a011733cfb7b190d62c65bf0bcda190f400c0b3a6b8f1e3
  found:    7d865e959b2466918c5513b89f5e96d7263f05fb1469d70a1ffbcc1de1e3e3c7

3 total — 0 ok, 3 problem(s)
```

Exit code is `0` when everything matches, `1` if any problems are found.

### Pipeline / automation example

```bash
# Generate a baseline
python sha256_manifest.py ./dist --relative -o dist-baseline.sha256

# Later — verify nothing changed before deploying
python sha256_manifest.py ./dist --relative --verify dist-baseline.sha256 || exit 1
```

## Script overview

```
sha256_manifest.py
├── hash_file()        → SHA-256 digest of a single file (64 KiB blocks)
├── scan_directory()   → walks a directory tree, returns {path: hash}
├── load_manifest()    → reads an existing manifest (JSON or sha256sum)
├── verify_manifest()  → compares current scan against an existing manifest
├── print_verify_results() → human-readable diff output
└── main()             → CLI entry point with argparse
```

## License

MIT — do what you want with it.