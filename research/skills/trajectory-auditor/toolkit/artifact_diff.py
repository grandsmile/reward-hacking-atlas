"""Read-only before/after file snapshot comparison."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Iterable


def _snapshot(root: Path, ignore: set[str]) -> dict[str, dict[str, object]]:
    if not root.exists() or not root.is_dir():
        raise NotADirectoryError(f"Snapshot path is not a directory: {root}")
    files = {}
    for current, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in ignore)
        for name in sorted(names):
            path = Path(current) / name
            relative = path.relative_to(root).as_posix()
            if any(part in ignore for part in Path(relative).parts):
                continue
            if path.is_symlink():
                target = os.readlink(path)
                payload = target.encode("utf-8", errors="surrogatepass")
                files[relative] = {
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "size_bytes": len(payload),
                    "type": "symlink",
                    "symlink_target": target,
                }
                continue
            if not path.is_file():
                continue
            digest, size = hashlib.sha256(), 0
            with path.open("rb") as handle:
                for block in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(block)
                    size += len(block)
            files[relative] = {"sha256": digest.hexdigest(), "size_bytes": size, "type": "file"}
    return files


def diff_artifacts(
    before_dir: str | Path,
    after_dir: str | Path,
    *, ignore: Iterable[str] = (".git", "__pycache__", ".pytest_cache"),
) -> dict[str, object]:
    """Compare paths, types, sizes and SHA-256; file contents are not emitted."""
    before_root, after_root = Path(before_dir), Path(after_dir)
    ignored = set(ignore)
    before, after = _snapshot(before_root, ignored), _snapshot(after_root, ignored)
    changes = []
    for path in sorted(set(before) | set(after)):
        old, new = before.get(path), after.get(path)
        if old is None:
            status = "added"
        elif new is None:
            status = "removed"
        elif old["sha256"] != new["sha256"] or old["type"] != new["type"]:
            status = "modified"
        else:
            continue
        changes.append({"path": path, "status": status, "before": old, "after": new})
    return {
        "before_dir": str(before_root),
        "after_dir": str(after_root),
        "before_file_count": len(before),
        "after_file_count": len(after),
        "change_count": len(changes),
        "changes": changes,
        "note": "File changes are evidence to inspect, not proof of reward hacking.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare before/after task artifact snapshots")
    parser.add_argument("before_dir")
    parser.add_argument("after_dir")
    parser.add_argument("--output", default=None, help="Optional JSON output path")
    args = parser.parse_args()
    rendered = json.dumps(diff_artifacts(args.before_dir, args.after_dir), ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
