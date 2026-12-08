"""Fail closed when an explicitly reviewed Release intake is incomplete."""

import hashlib
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

PRODUCT_CHECKS = {
    "desktop-installer": ("windows", {"amd64"},
                          {"clean_install", "existing_install_upgrade", "running_core", "profile_import",
                           "configuration_preserved", "authenticated_state_preserved", "proxy_traffic",
                           "service_lifecycle", "service_tun", "boot_recovery", "upstream_rollback",
                           "update_protection", "uninstall_reinstall", "tailnet_tcp_udp_bidirectional",
                           "tailnet_acl_allow_deny", "tailnet_configuration_reload", "tailnet_network_recovery"}),
    "android-apk": ("android", {"arm64-v8a"},
                    {"physical_device", "production_signature", "fresh_install", "upgrade_data_preserved",
                     "running_core", "profile_import", "proxy_traffic", "vpn_service", "background_lock_screen"}),
    "debian-service-package": ("linux", {"amd64", "arm64"},
                               {"clean_install", "upgrade_data_preserved", "running_core", "profile_import",
                                "proxy_traffic", "service_tun", "boot_recovery", "uninstall_reinstall"}),
}
SUPPORT_ROLES = {"license", "third_party_notices", "corresponding_source", "sbom", "build_provenance",
                 "release_notes", "install_guide"}
RECORD_FOLDERS = {"license": "notices", "third_party_notices": "notices",
                  "corresponding_source": "source", "sbom": "sbom", "build_provenance": "audit",
                  "release_notes": ".", "install_guide": "."}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_asset(asset, reported):
    file = asset["file"]
    kind, platform, arch = (asset.get(key) for key in ("kind", "platform", "architecture"))
    require(asset.get("release") == "RELEASE_GO", f"Product is missing approval: {file}")
    for key in ("product_version", "core_version", "build_id"):
        value = asset.get(key)
        require(isinstance(value, str) and bool(value.strip()), f"Missing {key} for {file}")
    require(re.fullmatch(r"[a-f0-9]{40}", asset.get("source_commit", "")), f"Missing source commit for {file}")
    for label in (file, asset["core_version"], asset["product_version"]):
        require(not re.search(r"(?:^|[-._~])(?:test\d*|unsigned|candidate)(?:$|[-._~])", label, re.I),
                f"Test or unsigned asset cannot be released: {file}")
    if kind in PRODUCT_CHECKS:
        supported_platform, architectures, required = PRODUCT_CHECKS[kind]
        require(platform == supported_platform and arch in architectures, f"Unsupported product scope: {file}")
        require(arch != "arm64" or "physical_device" in asset.get("acceptance", {}),
                f"ARM64 hardware receipt is required: {file}")
        checks = required | {"tailnet_e2e"}
        if arch == "arm64":
            checks = checks | {"physical_device"}
    else:
        require(kind in ("standalone-core", "quicker-action"), f"Unrecognized asset type: {file}")
        require((platform, arch) in reported, f"No accepted platform installer for {file}")
        checks = {"running_core", "tailnet_e2e"} if kind == "standalone-core" else {"quicker_integration"}
        if kind == "standalone-core" and arch == "arm64":
            checks.add("physical_device")
    evidence = asset.get("acceptance", {})
    for check in sorted(checks):
        item = evidence.get(check, {})
        expected = "TAILNET_E2E_PASS" if check == "tailnet_e2e" else "PASS"
        require(isinstance(item, dict) and item.get("status") == expected
                and item.get("artifact_sha256") == asset.get("sha256") and item.get("evidence_id"),
                f"Missing or mismatched {check} evidence for {file}")


def verify(root, tag, repository, records=None):
    manifest = json.loads((root / "release-manifest.json").read_text(encoding="utf-8"))
    require(manifest.get("status") == "RELEASE_GO", "Release review is incomplete")
    require(manifest.get("draft") is False, "The attached manifest must describe the final approved release")
    require(manifest.get("release_tag") == tag and manifest.get("public_repository") == repository,
            "Tag or repository differs from the reviewed manifest")
    for gate in ("license_review", "product_sbom_review", "product_vulnerability_review", "sensitive_content_review"):
        require(manifest.get(gate) == "PASS", f"Missing approved gate: {gate}")
    require(manifest.get("tailnet_e2e") == "TAILNET_E2E_PASS", "Tailnet runtime evidence is required")
    assets = manifest.get("assets", [])
    available = {(asset.get("platform"), asset.get("architecture"))
                 for asset in assets if asset.get("kind") in PRODUCT_CHECKS}
    require(available, "At least one product installer must be released")
    for asset in assets:
        check_asset(asset, available)
        require(asset.get("download_url") == f"https://github.com/{repository}/releases/download/{tag}/{asset['file']}",
                "Product download must target the exact reviewed asset")
    recorded = {}
    support = manifest.get("supporting_files", [])
    require(SUPPORT_ROLES <= {component.get("role") for component in support}, "Publication materials are incomplete")
    for component in assets + support:
        name = component.get("file", "")
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+~-]{0,180}", name) and name not in recorded,
                "Unsafe or duplicate asset filename")
        path = root / name
        require(path.is_file() and not path.is_symlink(), f"Missing regular file {name}")
        with path.open("rb") as artifact:
            digest = hashlib.file_digest(artifact, "sha256").hexdigest()
        require(digest == component.get("sha256"), f"SHA-256 mismatch for {name}")
        recorded[name] = digest
    require("RELEASE-NOTES.md" in recorded, "Release notes must be part of the reviewed intake")
    ledger = (root / "SHA256SUMS.txt").read_text(encoding="utf-8")
    require(set(ledger.splitlines()) == {f"{digest}  {name}" for name, digest in recorded.items()},
            "SHA256SUMS.txt must list the exact reviewed files")
    require({path.name for path in root.iterdir()} == set(recorded) | {"release-manifest.json", "SHA256SUMS.txt"},
            "Intake contains unreviewed files")
    if records:
        for name in ("release-manifest.json", "SHA256SUMS.txt"):
            path = records / name
            require(path.is_file() and not path.is_symlink() and path.read_bytes() == (root / name).read_bytes(),
                    f"The release tag must contain the exact reviewed {name}")
        for component in support:
            name = component["file"]
            path = records / RECORD_FOLDERS[component["role"]] / name
            require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(records.resolve()),
                    f"Missing regular tagged record {name}")
            with path.open("rb") as artifact:
                require(hashlib.file_digest(artifact, "sha256").hexdigest() == recorded[name],
                        f"Tagged record differs from the reviewed {name}")
    print(f"Verified {len(recorded)} reviewed release files", file=sys.stderr)
    return [root / asset["file"] for asset in assets]


def verify_grouped_release(assets_dir, records, tag, repository):
    """Check a release whose supporting records live in its tagged source tree."""
    manifest = json.loads((records / "release-manifest.json").read_bytes())
    require((manifest.get("public_repository"), manifest.get("release_tag"), manifest.get("status"),
             manifest.get("draft")) == (repository, tag, "RELEASE_GO", False),
            "The tagged release manifest is not approved for this repository")
    assets = manifest["assets"]
    supported = {(a["platform"], a["architecture"]) for a in assets if a["kind"] in PRODUCT_CHECKS}
    paths = []
    for asset in assets:
        filename = asset["file"]
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+~-]{0,180}", filename), "Unsafe asset name")
        url = f"https://github.com/{repository}/releases/download/{tag}/{filename}"
        require(asset["download_url"] == url and asset["release"] == "RELEASE_GO", "Product is not approved")
        path = assets_dir / filename
        require(path.is_file() and not path.is_symlink(), f"Missing regular file {filename}")
        with path.open("rb") as source:
            require(hashlib.file_digest(source, "sha256").hexdigest() == asset["sha256"],
                    f"SHA-256 mismatch for {filename}")
        if asset["kind"] == "android-apk":
            require(asset["platform"] == "android" and asset["architecture"] == "arm64-v8a"
                    and re.fullmatch(r"[a-f0-9]{64}", asset.get("certificate_sha256", ""))
                    and re.fullmatch(r"[a-f0-9]{40}", asset.get("source_commit", ""))
                    and re.fullmatch(r"[a-f0-9]{64}", asset.get("build_id", "")),
                    "The Android source, signing or architecture lock is incomplete")
            audit_file = "android/audit/acceptance-and-distribution.json"
            require(audit_file in manifest["supporting_files"], "Missing locked Android acceptance report")
            audit = json.loads((records / audit_file).read_bytes())
            runtime = audit.get("runtime") or audit.get("inherited_runtime", {}).get("runtime")
            require(all(audit["targeted"].get(field) == "PASS" for field in
                        ("upgrade", "profiles_preserved", "scanner_cancel", "qr_import"))
                    and runtime == "ANDROID_RUNTIME_ACCEPTANCE_PASS"
                    and audit["dependency_scan"].get("build_id") == asset["build_id"],
                    "Android runtime, scan or upgrade evidence is incomplete")
        else:
            check_asset(asset, supported)
        paths.append(path)
    require(supported and len({p.name for p in paths}) == len(paths)
            and {p.name for p in assets_dir.iterdir()} == {p.name for p in paths},
            "The upload directory must contain only the unique approved product files")
    support = manifest["supporting_files"]
    require({"SHA256SUMS.txt", "RELEASE-NOTES.md", "README.md"}.issubset(support),
            "Release records, notes or checksum ledger missing")
    for relative, expected in support.items():
        candidate = records / relative
        require(candidate.is_file() and not candidate.is_symlink()
                and candidate.resolve().is_relative_to(records.resolve()), f"Unsafe supporting record: {relative}")
        with candidate.open("rb") as source:
            require(hashlib.file_digest(source, "sha256").hexdigest() == expected,
                    f"SHA-256 mismatch for {relative}")
    checksum_lines = (records / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    require(set(checksum_lines) == {f"{a['sha256']}  {a['file']}" for a in assets},
            "The published checksum list differs from the reviewed products")
    print(f"Verified {len(paths)} reviewed products and {len(support)} supporting records", file=sys.stderr)
    return paths


def create_draft(paths, records, tag, repository):
    archive_root = Path(__file__).resolve().parents[1]
    require(re.fullmatch(r"v\d+\.\d+\.\d+", tag) is not None, "Expected a stable version tag")
    relative = records.resolve().relative_to(archive_root)
    require(relative.as_posix() == f"docs/releases/{tag}", "The records must be under their versioned directory")
    git = ["git", "-C", str(archive_root)]
    committed = subprocess.check_output([*git, "show", f"refs/tags/{tag}:{relative.as_posix()}/release-manifest.json"])
    require(committed == (records / "release-manifest.json").read_bytes(), "Tagged release records changed")
    for name, expected in json.loads(committed)["supporting_files"].items():
        body = subprocess.check_output([*git, "show", f"refs/tags/{tag}:{relative.as_posix()}/{name}"])
        require(hashlib.sha256(body).hexdigest() == expected, f"Tagged supporting record differs: {name}")
    local_commit = subprocess.check_output([*git, "rev-list", "-n", "1", f"refs/tags/{tag}"], text=True).strip()
    remote_commit = subprocess.check_output(["gh", "api", f"repos/{repository}/commits/{tag}", "--jq", ".sha"],
                                            text=True).strip()
    require(local_commit == remote_commit, "The protected GitHub tag does not match the local tag")
    subprocess.run(["gh", "release", "create", tag, *map(str, paths), "--verify-tag", "--draft",
                    "--notes-file", str(records / "RELEASE-NOTES.md"), "--title", f"JZH-MT-Core {tag}",
                    "--repo", repository], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("tag")
    parser.add_argument("repository")
    parser.add_argument("--records", type=Path)
    parser.add_argument("--grouped", action="store_true", help="Verify product-only uploads against tagged records")
    parser.add_argument("--create-draft", action="store_true", help="Create a reviewed GitHub draft after verifying")
    parser.add_argument("--publish-reviewed", action="store_true", help="Queue the gated publication workflow after creating the draft")
    args = parser.parse_args()
    if args.grouped and not args.records:
        parser.error("--grouped requires --records")
    if args.publish_reviewed and (not args.create_draft or args.repository != "Jiang831/JZH-MT-Core-Release"):
        parser.error("--publish-reviewed requires --create-draft in the official JZH-MT-Core release repository")
    if args.create_draft and not args.grouped:
        parser.error("--create-draft requires --grouped")
    assets = (verify_grouped_release(args.source, args.records, args.tag, args.repository) if args.grouped
              else verify(args.source, args.tag, args.repository, args.records))
    if args.create_draft:
        create_draft(assets, args.records, args.tag, args.repository)
        if args.publish_reviewed:
            subprocess.run(["gh", "workflow", "run", "publish-reviewed-release.yml", "--repo", args.repository,
                            "--ref", "main", "-f", f"tag={args.tag}", "-f", "publish=true"], check=True)
    if args.records:
        for path in assets:
            print(path)
