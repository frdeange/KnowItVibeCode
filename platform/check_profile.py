import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

PROFILE_PATH = Path(__file__).with_name("internal-web.json")
EXACT_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")


def check_versions(
    dependencies: dict[str, str], approved: dict[str, str], label: str
) -> list[str]:
    errors = []
    for name in sorted(approved.keys() - dependencies.keys()):
        errors.append(f"{label}: missing profile dependency {name}")
    for name, version in dependencies.items():
        line = approved.get(name)
        if line is None:
            errors.append(f"{label}: dependency {name} is not approved")
        elif not EXACT_VERSION.fullmatch(version) or not version.startswith(f"{line}."):
            errors.append(f"{label}: {name} must pin an exact {line}.x version")
    return errors


def python_pins(requirements: list[str]) -> dict[str, str]:
    pins: dict[str, str] = {}
    for requirement in requirements:
        match = re.fullmatch(r"([a-zA-Z0-9_-]+)==([0-9]+\.[0-9]+\.[0-9]+)", requirement)
        if not match:
            raise ValueError(f"Python dependency must use an exact version: {requirement}")
        name = re.sub(r"[-_.]+", "-", match[1]).lower()
        if name in pins:
            raise ValueError(f"Duplicate Python dependency: {name}")
        pins[name] = match[2]
    return pins


def approved_npm_source(url: str) -> bool:
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.netloc == "registry.npmjs.org"


def validate(root: Path) -> list[str]:
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    errors = []
    for filename, key in ((".python-version", "python"), (".node-version", "node")):
        if (root / filename).read_text(encoding="utf-8").strip() != profile[key]:
            errors.append(f"{filename}: required version is {profile[key]}")

    frontend = json.loads((root / "frontend" / "package.json").read_text(encoding="utf-8"))
    if frontend.get("engines", {}).get("node") != profile["node"]:
        errors.append("frontend/package.json: engines.node must match the profile")
    for key, policy in (("dependencies", "npmDependencies"), ("devDependencies", "npmDevDependencies")):
        errors.extend(check_versions(frontend.get(key, {}), profile[policy], f"npm {key}"))

    npm_lock = json.loads(
        (root / "frontend" / "package-lock.json").read_text(encoding="utf-8")
    )
    for package, details in npm_lock["packages"].items():
        if not package:
            continue
        url = details.get("resolved")
        if details.get("link") or not details.get("integrity") or (
            url is not None and not approved_npm_source(url)
        ):
            errors.append(f"package-lock.json: unapproved package source for {package}")

    back = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    if back["project"]["requires-python"] != f'>={profile["python"]},<3.14':
        errors.append("pyproject.toml: requires-python must match the profile")
    errors.extend(check_versions(
        python_pins(back["project"]["dependencies"]), profile["pythonDependencies"], "Python"
    ))
    errors.extend(check_versions(
        python_pins(back["dependency-groups"]["dev"]), profile["pythonDevDependencies"], "Python dev"
    ))
    python_lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    for package in python_lock["package"]:
        source = package["source"]
        if source == {"virtual": "."} and package["name"] == back["project"]["name"]:
            continue
        if source != {"registry": "https://pypi.org/simple"}:
            errors.append(f"uv.lock: unapproved package source for {package['name']}")

    dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
    stages = re.findall(r"^[ \t]*FROM[ \t]+(.+)$", dockerfile, re.IGNORECASE | re.MULTILINE)
    if stages != profile["dockerStages"]:
        errors.append("Dockerfile: build and runtime stages must use the approved image digests")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Check an internal-web@1 repository.")
    parser.add_argument("repository", type=Path)
    target = parser.parse_args().repository

    try:
        errors = validate(target)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Profile check could not read or interpret its inputs: {error}", file=sys.stderr)
        return 2
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print("Repository matches internal-web@1.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
