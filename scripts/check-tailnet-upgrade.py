"""Compare sanitized observations collected during a real Tailnet upgrade and rollback."""

import argparse
import json
from pathlib import Path
import re


SHA256 = re.compile(r"[0-9a-f]{64}")
CONTINUITY = ("identity_sha256", "state_context_sha256", "network_config_sha256", "tailnet_addresses_sha256")
EXPECTED = {"online": True, "forwarding_ok": True, "acl_ok": True,
            "duplicate_device": False, "reauth_required": False}


def is_sha256(value):
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def check(observations, previous_core, candidate_core):
    if not isinstance(observations, dict):
        raise ValueError("Expected an upgrade observation object")
    if not all(map(is_sha256, (previous_core, candidate_core))):
        raise ValueError("Provide both expected core SHA-256 digests")

    before = observations.get("before")
    baseline = before if isinstance(before, dict) else {}
    expected_cores = {"before": previous_core, "upgraded": candidate_core, "rolled_back": previous_core}
    failures = []
    for phase, core in expected_cores.items():
        observed = observations.get(phase)
        if not isinstance(observed, dict):
            failures.append(f"{phase}: missing observation")
            continue
        if observed.get("core_sha256") != core:
            failures.append(f"{phase}: core_sha256 mismatch")
        for field in CONTINUITY:
            value = observed.get(field)
            if not is_sha256(value):
                failures.append(f"{phase}: missing or invalid {field}")
            elif phase != "before" and value != baseline.get(field):
                failures.append(f"{phase}: {field} changed")
        for field, expected in EXPECTED.items():
            if observed.get(field) is not expected:
                failures.append(f"{phase}: expected {field}={str(expected).lower()}")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--previous-core", required=True)
    parser.add_argument("--candidate-core", required=True)
    args = parser.parse_args()
    with args.observations.open(encoding="utf-8-sig") as source:
        failures = check(json.load(source), args.previous_core, args.candidate_core)
    print(json.dumps({"status": "TAILNET_UPGRADE_BLOCKED" if failures else "TAILNET_UPGRADE_EVIDENCE_MATCH",
                      "failures": failures}, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
