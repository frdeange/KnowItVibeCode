import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
COMPOSITIONS = {
    "internal-web@1": "internal-web",
    "static-web@1": "static-web",
    "internal-web-sql@1": "internal-web-sql",
}
STATIC_SHARED = {
    ".dockerignore",
    ".github/CODEOWNERS",
    ".github/pull_request_template.md",
    ".gitignore",
    ".node-version",
}
STATIC_EXCLUDED = {
    "frontend/src/health.ts",
    "frontend/src/health.test.tsx",
    "frontend/vite.config.ts",
}


def tracked_files(repository: Path, template: str) -> dict[str, Path]:
    directory = f"templates/{template}"
    result = subprocess.run(
        ["git", "-C", str(repository), "ls-files", "-z", "--", directory],
        capture_output=True,
        check=True,
    )
    return {
        path.removeprefix(f"{directory}/"): repository / path
        for path in result.stdout.decode("utf-8").split("\0")
        if path
    }


def assemble(composition: str, destination: Path, repository: Path = REPOSITORY) -> None:
    template = COMPOSITIONS[composition]
    files = tracked_files(repository, "internal-web")
    if not files:
        raise ValueError("The base starter has no tracked files.")
    if template == "static-web":
        files = {
            key: path
            for key, path in files.items()
            if key in STATIC_SHARED
            or (key.startswith("frontend/") and key not in STATIC_EXCLUDED)
        }
    if template != "internal-web":
        overlay = tracked_files(repository, template)
        if not overlay:
            raise ValueError(f"{template} has no tracked files.")
        files.update(overlay)

    for path in files.values():
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Starter input must be a regular file: {path}")
    destination.mkdir()
    for relative, source in files.items():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def main() -> int:
    parser = argparse.ArgumentParser(description="Materialize a starter for local review.")
    parser.add_argument("composition", choices=COMPOSITIONS)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        assemble(args.composition, args.destination)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Could not assemble the starter: {error}", file=sys.stderr)
        return 1
    print(f"Assembled {args.composition} at {args.destination}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
