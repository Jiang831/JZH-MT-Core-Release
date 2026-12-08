"""Verify a prepared JZH-MT-Core Release and optionally publish its draft."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile


REPO = "Jiang831/JZH-MT-Core-Release"
TAG = re.compile(r"v\d+\.\d+\.\d+")
ASSET = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+~-]{0,180}")
ROOT = Path(__file__).resolve().parents[1]


def run(*args, timeout=120):
    return subprocess.check_output(args, cwd=ROOT, text=True, timeout=timeout)


def api(path, *args):
    return json.loads(run("gh", "api", f"repos/{REPO}/{path}", *args))


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stable_version(value):
    return tuple(map(int, value[1:].split(".")))


def verify_audits(records, manifest):
    for asset in manifest["assets"]:
        if asset["kind"] == "desktop-installer":
            name = "windows/audit/release-audit.json"
            if name not in manifest["supporting_files"]:
                raise ValueError("Missing the locked Windows distribution audit")
            audit = json.loads((records / name).read_bytes())
            gates = ("license_review", "product_sbom_review", "product_vulnerability_review", "sensitive_content_review")
            if audit.get("release") != "RELEASE_GO" or any(audit.get(gate) != "PASS" for gate in gates):
                raise ValueError("Windows release review is incomplete")
        if asset["kind"] == "android-apk":
            name = "android/audit/acceptance-and-distribution.json"
            if name not in manifest["supporting_files"]:
                raise ValueError("Missing the locked Android distribution audit")
            audit = json.loads((records / name).read_bytes())
            if (audit.get("source_secret_findings_unresolved") != 0 or audit.get("apk_printable_content_secret_findings") != 0
                    or audit.get("dependency_scan", {}).get("status") != "DEPENDENCY_SCAN_PASS"):
                raise ValueError("Android distribution screening is incomplete")


def matching_assets(release, manifest):
    required = {asset["file"]: f"sha256:{asset['sha256']}" for asset in manifest["assets"]}
    staged = {asset["name"]: asset["digest"] for asset in release["assets"] if asset["state"] == "uploaded"}
    if not required or len(required) != len(manifest["assets"]) or len(staged) != len(release["assets"]) or staged != required:
        raise ValueError("GitHub assets do not exactly match the reviewed manifest")


def verify_downloads(tag, release, manifest, directory):
    directory.mkdir()
    matching_assets(release, manifest)
    for item in manifest["assets"]:
        name = item["file"]
        if not ASSET.fullmatch(name):
            raise ValueError("Unexpected asset filename")
        output = directory / name
        if release["draft"]:
            run("gh", "release", "download", tag, "--repo", REPO, "--pattern", name, "--dir", str(directory), timeout=300)
        else:
            url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
            run("curl", "--disable", "--fail", "--silent", "--show-error", "--location", "--retry", "2", "--max-time", "240",
                "--output", str(output), url, timeout=300)
        if sha256(output) != item["sha256"]:
            raise ValueError(f"Downloaded digest does not match for {name}")
    return directory


def check(tag, publish):
    if os.environ.get("GITHUB_REPOSITORY") != REPO or not TAG.fullmatch(tag):
        raise ValueError("Use the official release repository and a stable version tag")
    ref = f"refs/tags/{tag}"
    run("git", "fetch", "--no-tags", "origin", f"{ref}:{ref}", timeout=240)
    sha = run("git", "rev-parse", f"{ref}^{{commit}}").strip()
    if api(f"commits/{tag}")["sha"] != sha:
        raise ValueError("GitHub tag differs from checked-out source")
    relative = f"docs/releases/{tag}"
    manifest = json.loads(run("git", "show", f"{ref}:{relative}/release-manifest.json"))
    if manifest.get("status") != "RELEASE_GO" or manifest.get("draft") is not False:
        raise ValueError("Prepare the candidate using the approved release intake before publishing")
    pages = api("releases?per_page=100", "--paginate", "--slurp")
    matches = [release for page in pages for release in page if release["tag_name"] == tag]
    if len(matches) != 1 or matches[0]["prerelease"]:
        raise ValueError("Exactly one stable GitHub draft or release is required")
    release = matches[0]
    if publish and not release["draft"]:
        raise ValueError("An existing release can only be checked with verify_only")
    with tempfile.TemporaryDirectory(prefix="jzh-release-") as temporary:
        work = Path(temporary)
        archive = work / "records.tar"
        run("git", "archive", f"--output={archive}", ref, relative)
        with tarfile.open(archive) as source:
            source.extractall(work, filter="data")
        records = work / relative
        if release["body"].replace("\r\n", "\n").strip() != (records / "RELEASE-NOTES.md").read_text(encoding="utf-8").strip():
            raise ValueError("GitHub release description differs from tagged notes")
        assets = verify_downloads(tag, release, manifest, work / "assets")
        print(run(sys.executable, ROOT / "scripts/verify-release-intake.py", assets, tag, REPO,
                  "--records", records, "--grouped"), end="")
        verify_audits(records, manifest)
        if publish:
            current = api(f"releases/{release['id']}")
            matching_assets(current, manifest)
            if current["body"] != release["body"] or not current["draft"] or api(f"commits/{tag}")["sha"] != sha:
                raise ValueError("The reviewed draft or tag changed while checks were running")
            previous = api("releases/latest")
            if not previous["immutable"] or not TAG.fullmatch(previous["tag_name"]) or stable_version(tag) <= stable_version(previous["tag_name"]):
                raise ValueError("The new release must supersede the current immutable stable version")
            if os.environ.get("RELEASE_IMMUTABILITY_VERIFIED") != "true":
                raise ValueError("The workflow must verify repository release immutability before publishing")
            run("git", "fetch", "--no-tags", "origin", "refs/heads/main:refs/remotes/origin/main")
            run("git", "merge-base", "--is-ancestor", "refs/remotes/origin/main", sha)
            for name in ("README.md", "README.en.md"):
                homepage = run("git", "show", f"{ref}:{name}")
                if not all(asset["download_url"] in homepage for asset in manifest["assets"]):
                    raise ValueError(f"{name} must point to the reviewed download URLs")
            run("gh", "release", "edit", tag, "--repo", REPO, "--draft=false", "--latest")
            released = api("releases/latest")
            if released["id"] != release["id"] or not released["immutable"] or released["draft"]:
                raise ValueError("GitHub has not confirmed the expected immutable release")
            verify_downloads(tag, released, manifest, work / "anonymous")
            run("git", "push", "origin", f"{sha}:refs/heads/main")
            print(f"Published {released['html_url']} and verified all anonymous downloads.")
        else:
            print(f"Verified {tag} and all packaged assets.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    check(args.tag, args.publish)
