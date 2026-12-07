#!/usr/bin/env python3
"""Read official release metadata and inspect a pristine pinned Mihomo parser."""

import json
import os
import re
import subprocess
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


MIHOMO = "MetaCubeX/mihomo"
CMFA = "MetaCubeX/ClashMetaForAndroid"
GITLINK = "core/src/foss/golang/clash"
SHA = re.compile(r"[0-9a-f]{40}")


def github(path):
    request = Request(
        "https://api.github.com/" + path,
        headers={"User-Agent": "JZH-MT-Core-build", "Accept": "application/vnd.github+json"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            return json.load(response)
    except HTTPError as error:
        if error.code not in {403, 429}:
            raise
        env = os.environ | {"GH_PROMPT_DISABLED": "1"}
        query = subprocess.run(["gh", "api", "--hostname", "github.com", path], capture_output=True,
                               check=False, env=env, timeout=25)
        if query.returncode:
            raise error
        return json.loads(query.stdout)


def stable(repo):
    release = github(f"repos/{repo}/releases/latest")
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError(f"Invalid stable release response for {repo}")
    sha = github(f"repos/{repo}/commits/{quote(tag, safe='')}")["sha"]
    if not SHA.fullmatch(sha):
        raise ValueError(f"Invalid stable commit for {repo}")
    return {"tag": tag, "commit": sha, "url": release["html_url"]}


def parser_hint(repo, commit):
    if not repo.is_dir() or not commit:
        return "UNKNOWN"
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)

    head = git("rev-parse", "HEAD")
    clean = git("status", "--porcelain", "--untracked-files=all")
    if head.returncode or clean.returncode or head.stdout.strip() != commit or clean.stdout:
        return "UNKNOWN"
    parser = git("show", f"{commit}:listener/parse.go")
    if parser.returncode:
        return "UNKNOWN"
    return "TAILSCALE_CASE_PRESENT" if re.search(r'\bcase\s+"tailscale"\s*:', parser.stdout) else "TAILSCALE_CASE_ABSENT"


def inspect(pinned, pristine, offline):
    result = {
        "status": "UPSTREAM_UNKNOWN",
        "pinned_mihomo": pinned,
        "official_mihomo": None,
        "official_android": None,
        "offline": offline,
        "native_acceptance": "NOT_RUN",
    }
    try:
        if not offline:
            result["official_mihomo"] = stable(MIHOMO)
            android = stable(CMFA)
            link = github(f"repos/{CMFA}/contents/{GITLINK}?ref={android['commit']}")
            if link["type"] != "submodule" or not SHA.fullmatch(link["sha"]):
                raise ValueError("Invalid official Android Mihomo gitlink")
            if link["submodule_git_url"].removesuffix(".git") != f"https://github.com/{MIHOMO}":
                raise ValueError("Unexpected official Android Mihomo repository")
            android["mihomo_commit"] = link["sha"]
            result["official_android"] = android
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as error:
        result["lookup_error"] = str(error)
    desktop_commit = (result["official_mihomo"] or pinned)["commit"]
    result["desktop_parser_hint"] = parser_hint(pristine, desktop_commit)
    if result["official_android"] and result["official_android"]["mihomo_commit"] == desktop_commit:
        result["android_parser_hint"] = result["desktop_parser_hint"]
    else:
        result["android_parser_hint"] = "UNKNOWN"
    return result
