#!/usr/bin/env python3
"""Prepare and verify configuration for an isolated development-only iPhone build."""
import argparse
import plistlib
from pathlib import Path

BUNDLE = "jp.aikawa.futarikakeibo.test"
CONTAINER = "iCloud." + BUNDLE
LABEL = "家計簿テスト"
TEAM = "79XN3292J9"
CLOUD_CONTAINERS = "com.apple.developer.icloud-container-identifiers"
CLOUD_ENV = "com.apple.developer.icloud-container-environment"
CLOUD_SERVICES = "com.apple.developer.icloud-services"
KV = "com.apple.developer.ubiquity-kvstore-identifier"


def load(path):
    with path.open("rb") as f:
        return plistlib.load(f)


def write(path, value):
    # Never replace an existing configuration.
    with path.open("xb") as f:
        plistlib.dump(value, f)


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def prepare(info_path, directory):
    info = load(info_path)
    require(info.get("CFBundleIdentifier") == "$(PRODUCT_BUNDLE_IDENTIFIER)", "Unexpected source Info.plist")
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    info["CFBundleDisplayName"] = LABEL
    modes = [mode for mode in info.get("UIBackgroundModes", []) if mode != "remote-notification"]
    if modes:
        info["UIBackgroundModes"] = modes
    else:
        info.pop("UIBackgroundModes", None)
    write(directory / "Info.plist", info)
    write(directory / "Test.entitlements", {CLOUD_CONTAINERS: [CONTAINER], CLOUD_SERVICES: ["CloudKit"]})


def verify(info_path, signed_path):
    info, signed = load(info_path), load(signed_path)
    require(info.get("CFBundleIdentifier") == BUNDLE, "Wrong bundle identifier")
    require(info.get("CFBundleDisplayName") == LABEL, "Wrong test application name")
    require("remote-notification" not in info.get("UIBackgroundModes", []), "Unexpected notification mode")
    require(signed.get("application-identifier") == TEAM + "." + BUNDLE, "Wrong signing application identifier")
    require(signed.get(CLOUD_CONTAINERS) == [CONTAINER], "Wrong CloudKit container allowlist")
    require(signed.get(CLOUD_SERVICES) == ["CloudKit"], "Wrong iCloud service allowlist")
    require(signed.get(CLOUD_ENV) == "Development", "Non-development CloudKit environment")
    require("aps-environment" not in signed and KV not in signed, "Unexpected entitlement")
    print("Verified: isolated test bundle, dedicated CloudKit container, Development.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    pre = commands.add_parser("prepare")
    pre.add_argument("info", type=Path)
    pre.add_argument("output", type=Path)
    check = commands.add_parser("verify")
    check.add_argument("info", type=Path)
    check.add_argument("signed", type=Path)
    args = parser.parse_args()
    if args.mode == "prepare":
        prepare(args.info, args.output)
    else:
        verify(args.info, args.signed)


if __name__ == "__main__":
    main()
