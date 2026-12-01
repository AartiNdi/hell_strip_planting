#!/usr/bin/env python3
"""
Create GitHub issues from github-issues-draft.md.

Usage:
    python3 create-issues.py [path/to/github-issues-draft.md]

Requires: gh CLI authenticated for the target repository.
"""

import re
import subprocess
import sys
from pathlib import Path


def parse_issues(md_text: str) -> list[dict]:
    """Parse the draft markdown into a list of issue dicts."""
    # Split on ## Issue headers
    blocks = re.split(r"^## Issue \d+:.*$", md_text, flags=re.MULTILINE)
    # First block is the preamble; drop it
    blocks = [b.strip() for b in blocks[1:] if b.strip()]

    issues = []
    for block in blocks:
        title_match = re.search(r"^\*\*Title:\*\*\s*(.+)$", block, re.MULTILINE)
        labels_match = re.search(r"^\*\*Labels:\*\*\s*(.+)$", block, re.MULTILINE)
        body_match = re.search(r"^\*\*Body:\*\*\s*\n(.*)", block, re.DOTALL | re.MULTILINE)

        if not (title_match and labels_match and body_match):
            print(f"Warning: could not parse a block, skipping.", file=sys.stderr)
            continue

        title = title_match.group(1).strip()
        labels_raw = labels_match.group(1).strip()
        # Labels are like `agent-ready`, `phase-0`, `docs`
        labels = [lab.strip().strip("`") for lab in labels_raw.split(",") if lab.strip()]
        body = body_match.group(1).strip()
        # Remove trailing --- if present
        body = re.sub(r"\n---\s*$", "", body).strip()

        issues.append({"title": title, "labels": labels, "body": body})

    return issues


def ensure_labels(labels: set[str]) -> None:
    """Create any labels that do not already exist in the repo."""
    # Get existing labels
    result = subprocess.run(
        ["gh", "label", "list", "--limit", "100", "--json", "name"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"Warning: could not list labels: {result.stderr.strip()}", file=sys.stderr)
        existing = set()
    else:
        import json
        existing = {item["name"] for item in json.loads(result.stdout)}

    missing = labels - existing
    for label in sorted(missing):
        print(f"Creating missing label: {label}")
        # Default color; GitHub will accept it
        subprocess.run(
            ["gh", "label", "create", label, "--color", "0E8A16", "--force"],
            check=False
        )


def create_issue(issue: dict) -> None:
    """Call gh issue create for one issue."""
    cmd = [
        "gh", "issue", "create",
        "--title", issue["title"],
        "--body", issue["body"],
    ]
    if issue["labels"]:
        cmd.extend(["--label", ",".join(issue["labels"])])

    print(f"Creating: {issue['title']}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  Error: {result.stderr.strip()}", file=sys.stderr)
        sys.exit(result.returncode)
    else:
        print(f"  Created: {result.stdout.strip()}")


def main() -> None:
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
    else:
        path = Path("github-issues-draft.md")

    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)

    text = path.read_text(encoding="utf-8")
    issues = parse_issues(text)

    if not issues:
        print("No issues parsed from the file.", file=sys.stderr)
        sys.exit(1)

    # Collect all labels and ensure they exist
    all_labels = set()
    for issue in issues:
        all_labels.update(issue["labels"])
    ensure_labels(all_labels)

    print(f"Found {len(issues)} issues. Creating...")
    for issue in issues:
        create_issue(issue)

    print("Done.")


if __name__ == "__main__":
    main()
