"""Compare the reviewed upstream revisions with current official metadata."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from subprocess import SubprocessError
from urllib.parse import quote

from check_official import SHA, github, stable


LOCK = Path(__file__).resolve().parents[1] / "upstream-lock.json"


def inspect(name, locked, offline):
    row = {"track": name, "locked": locked, "observed": None, "status": "OFFLINE_PINNED"}
    if offline:
        return row
    repo = locked["repo"]
    try:
        if "branch" in locked:
            branch = quote(locked["branch"], safe="")
            revision = github(f"repos/{repo}/git/ref/heads/{branch}")["object"]
            if revision["type"] != "commit" or not SHA.fullmatch(revision["sha"]):
                raise ValueError("invalid branch revision")
            current = {"branch": locked["branch"], "commit": revision["sha"]}
        else:
            current = stable(repo)
        row["observed"] = current
        same_ref = all(locked.get(key) == current.get(key) for key in ("tag", "branch", "commit"))
        row["status"] = "LOCK_MATCH" if same_ref else "REVIEW_REQUIRED"
        if locked["commit"] != current["commit"]:
            delta = github(f"repos/{repo}/compare/{locked['commit']}...{current['commit']}")
            row["delta"] = {"ahead": delta["ahead_by"], "behind": delta["behind_by"],
                            "relationship": delta["status"],
                            "changed_files_sample": [f["filename"] for f in delta.get("files", [])[:12]]}
    except (OSError, ValueError, KeyError, TypeError, SubprocessError) as error:
        row.update(status="UPSTREAM_CHECK_INCOMPLETE", error=str(error))
    return row


def show_summary(tracks):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with Path(path).open("a", encoding="utf-8") as summary:
            summary.write("## Upstream check\n\n| Track | Locked | Observed | Result |\n|---|---|---|---|\n")
            for row in tracks:
                locked = row["locked"]
                current = row["observed"] or {}
                before = locked.get("tag") or locked["commit"][:12]
                after = current.get("tag") or current.get("commit", "")[:12] or "—"
                summary.write(f"| {row['track']} | {before} | {after} | {row['status']} |\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    locked = json.loads(LOCK.read_bytes())
    with ThreadPoolExecutor(max_workers=4) as pool:
        tracks = list(pool.map(lambda item: inspect(*item, args.offline), locked.items()))
    failed = any(row["status"] == "UPSTREAM_CHECK_INCOMPLETE" for row in tracks)
    changed = any(row["status"] == "REVIEW_REQUIRED" for row in tracks)
    status = ("UPSTREAM_CHECK_INCOMPLETE" if failed else "REVIEW_REQUIRED" if changed
              else "OFFLINE_PINNED" if args.offline else "LOCKS_CURRENT")
    body = json.dumps({"status": status, "tracks": tracks}, ensure_ascii=True, indent=2) + "\n"
    if args.report:
        args.report.write_text(body, encoding="utf-8")
    print(body, end="")
    show_summary(tracks)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
