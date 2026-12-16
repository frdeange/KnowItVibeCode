import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

PROFILE_PATH = Path(__file__).with_name("internal-web.json")
PROFILE_DIR = Path(__file__).with_name("profiles")
EXACT_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
COMPONENT_PROFILES = {
    "frontendProfile": Path("frontend") / "react-spa.json",
    "backendProfile": Path("backend") / "fastapi-api.json",
    "designProfile": Path("design") / "css-tokens.json",
    "databaseProfile": Path("data") / "no-database.json",
}
DESIGN_FEATURES = {
    "css-custom-properties": re.compile(r"--[\w-]+\s*:"),
    "light-theme": re.compile(r"color-scheme\s*:\s*light\b"),
    "dark-theme": re.compile(r"color-scheme\s*:\s*dark\b"),
    "visible-keyboard-focus": re.compile(r":focus-visible"),
}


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
        elif not EXACT_VERSION.fullmatch(version) or version != line:
            errors.append(f"{label}: {name} must pin exact profile version {line}")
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
    components = {}
    for key, relative_path in COMPONENT_PROFILES.items():
        component = json.loads((PROFILE_DIR / relative_path).read_text(encoding="utf-8"))
        components[key] = component
        if profile.get(key) != component.get("id"):
            errors.append(f"internal-web.json: {key} must reference {component.get('id')}")

    frontend_profile = components["frontendProfile"]
    backend_profile = components["backendProfile"]
    design_profile = components["designProfile"]
    database_profile = components["databaseProfile"]
    if frontend_profile.get("designProfile") != design_profile.get("id"):
        errors.append("react-spa@1: designProfile must match the selected design profile")
    if database_profile.get("database") is not None or database_profile.get("persistentState"):
        errors.append("no-database@1: database and persistentState must be disabled")
    if database_profile.get("credentialsRequired") is not False:
        errors.append("no-database@1: credentialsRequired must be false")

    runtime_versions = {
        ".python-version": backend_profile["runtime"]["python"],
        ".node-version": frontend_profile["runtime"]["node"],
    }
    for filename, version in runtime_versions.items():
        if (root / filename).read_text(encoding="utf-8").strip() != version:
            errors.append(f"{filename}: required version is {version}")

    frontend = json.loads((root / "frontend" / "package.json").read_text(encoding="utf-8"))
    if frontend.get("engines", {}).get("node") != frontend_profile["runtime"]["node"]:
        errors.append("frontend/package.json: engines.node must match the profile")
    for key in ("dependencies", "devDependencies"):
        errors.extend(
            check_versions(frontend.get(key, {}), frontend_profile[key], f"npm {key}")
        )

    npm_lock = json.loads(
        (root / "frontend" / "package-lock.json").read_text(encoding="utf-8")
    )
    locked_npm = npm_lock["packages"]
    npm_lock_root = locked_npm.get("", {})
    for key in ("dependencies", "devDependencies", "engines"):
        if npm_lock_root.get(key) != frontend.get(key, {}):
            errors.append(f"package-lock.json: root {key} must match package.json")
    for name, version in {
        **frontend_profile["dependencies"],
        **frontend_profile["devDependencies"],
    }.items():
        package = locked_npm.get(f"node_modules/{name}")
        if package is None or package.get("version") != version:
            errors.append(f"package-lock.json: {name} must lock profile version {version}")
    for package, details in npm_lock["packages"].items():
        if not package:
            continue
        url = details.get("resolved")
        if details.get("link") or not details.get("integrity") or (
            url is not None and not approved_npm_source(url)
        ):
            errors.append(f"package-lock.json: unapproved package source for {package}")

    back = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    python_version = backend_profile["runtime"]["python"]
    if back["project"]["requires-python"] != f">={python_version},<3.14":
        errors.append("pyproject.toml: requires-python must match the profile")
    errors.extend(
        check_versions(
            python_pins(back["project"]["dependencies"]),
            backend_profile["dependencies"],
            "Python",
        )
    )
    errors.extend(
        check_versions(
            python_pins(back["dependency-groups"]["dev"]),
            backend_profile["devDependencies"],
            "Python dev",
        )
    )
    python_lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    locked_python = {
        package["name"]: package["version"] for package in python_lock["package"]
    }
    for name, version in {
        **backend_profile["dependencies"],
        **backend_profile["devDependencies"],
    }.items():
        if locked_python.get(name) != version:
            errors.append(f"uv.lock: {name} must lock profile version {version}")
    for package in python_lock["package"]:
        source = package["source"]
        if source == {"virtual": "."} and package["name"] == back["project"]["name"]:
            continue
        if source != {"registry": "https://pypi.org/simple"}:
            errors.append(f"uv.lock: unapproved package source for {package['name']}")

    ci_workflow = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    uv_setup = re.search(
        r"astral-sh/setup-uv@[^\n]*\n\s+with:\s*\n\s+version:\s*[\"']([^\"']+)[\"']",
        ci_workflow,
    )
    if uv_setup is None or uv_setup[1] != backend_profile["runtime"]["uv"]:
        errors.append("ci.yml: setup-uv version must match the backend profile")

    dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
    stages = re.findall(r"^[ \t]*FROM[ \t]+(.+)$", dockerfile, re.IGNORECASE | re.MULTILINE)
    if stages != profile["dockerStages"]:
        errors.append("Dockerfile: build and runtime stages must use the approved image digests")

    stylesheet = (root / "frontend" / "src" / "style.css").read_text(encoding="utf-8")
    for feature in design_profile["requiredFeatures"]:
        marker = DESIGN_FEATURES.get(feature)
        if marker is None or marker.search(stylesheet) is None:
            errors.append(f"css-tokens@1: required design feature is missing: {feature}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a repository against internal-web@1.")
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
