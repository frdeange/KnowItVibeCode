import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

PROFILE_DIR = Path(__file__).with_name("profiles")
EXACT_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
COMPOSITIONS = ("internal-web@1", "static-web@1", "internal-web-sql@1")
COMPONENT_PROFILES = {
    "react-spa@1": Path("frontend") / "react-spa.json",
    "fastapi-api@1": Path("backend") / "fastapi-api.json",
    "css-tokens@1": Path("design") / "css-tokens.json",
    "no-database@1": Path("data") / "no-database.json",
    "fabric-sql-schema@1": Path("data") / "fabric-sql-schema.json",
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


def load_profile(path: Path, expected_id: str) -> dict:
    profile = json.loads(path.read_text(encoding="utf-8"))
    if profile["id"] != expected_id:
        raise ValueError(f"{path.name}: expected profile {expected_id}")
    return profile


def load_component(component_id: str) -> dict:
    return load_profile(PROFILE_DIR / COMPONENT_PROFILES[component_id], component_id)


def check_runtime(root: Path, filename: str, version: str) -> list[str]:
    if (root / filename).read_text(encoding="utf-8").strip() != version:
        return [f"{filename}: required version is {version}"]
    return []


def check_frontend(root: Path, frontend_profile: dict) -> list[str]:
    errors = []
    node_version = frontend_profile["runtime"]["node"]
    errors.extend(check_runtime(root, ".node-version", node_version))
    frontend = json.loads((root / "frontend" / "package.json").read_text(encoding="utf-8"))
    if frontend.get("engines", {}).get("node") != node_version:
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
    return errors


def check_backend(root: Path, backend_profile: dict, data_dependencies: dict[str, str]) -> list[str]:
    python_version = backend_profile["runtime"]["python"]
    errors = check_runtime(root, ".python-version", python_version)
    dependencies = backend_profile["dependencies"] | data_dependencies
    back = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    if back["project"]["requires-python"] != f">={python_version},<3.14":
        errors.append("pyproject.toml: requires-python must match the profile")
    errors.extend(
        check_versions(
            python_pins(back["project"]["dependencies"]),
            dependencies,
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
        **dependencies,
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
    return errors


def validate(root: Path, composition: str = "internal-web@1") -> list[str]:
    if composition not in COMPOSITIONS:
        raise ValueError(f"Unknown starter composition: {composition}")
    profile_path = Path(__file__).with_name(f"{composition.split('@')[0]}.json")
    profile = load_profile(profile_path, composition)
    frontend_profile = load_component(profile["frontendProfile"])
    design_profile = load_component(profile["designProfile"])
    database_profile = load_component(profile["databaseProfile"])
    errors = check_frontend(root, frontend_profile)
    if frontend_profile["designProfile"] != design_profile["id"]:
        errors.append("react-spa@1: designProfile must match the selected design profile")
    if database_profile["credentialsRequired"] is not False:
        errors.append(f"{database_profile['id']}: credentialsRequired must be false")

    data_dependencies = {}
    if database_profile["id"] == "no-database@1":
        if database_profile["database"] is not None or database_profile["persistentState"] is not False:
            errors.append("no-database@1: database and persistentState must be disabled")
    else:
        data_dependencies = database_profile["dependencies"]
        for path in ("backend/fabric_sql.py", "migrations/001_starter_probe.sql"):
            if not (root / path).is_file():
                errors.append(f"fabric-sql-schema@1: required starter input is missing: {path}")

    if profile["backendProfile"] is None:
        if database_profile["id"] != "no-database@1":
            errors.append("A data profile requires an application backend.")
        for path in ("backend", ".python-version", "pyproject.toml", "uv.lock"):
            if (root / path).exists():
                errors.append(f"{composition}: unexpected backend input: {path}")
    else:
        backend_profile = load_component(profile["backendProfile"])
        errors.extend(check_backend(root, backend_profile, data_dependencies))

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
    parser = argparse.ArgumentParser(description="Check a repository against a starter composition.")
    parser.add_argument("repository", type=Path)
    parser.add_argument("--composition", choices=COMPOSITIONS, default="internal-web@1")
    args = parser.parse_args()

    try:
        errors = validate(args.repository, args.composition)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Profile check could not read or interpret its inputs: {error}", file=sys.stderr)
        return 2
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"Repository matches {args.composition}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
