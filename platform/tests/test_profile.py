import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
TEMPLATE = PLATFORM.parent / "templates" / "internal-web"
INPUTS = (
    ".python-version",
    ".node-version",
    "Dockerfile",
    ".github/workflows/ci.yml",
    "pyproject.toml",
    "uv.lock",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/src/style.css",
)


class ProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for relative in INPUTS:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(TEMPLATE / relative, target)

    def check(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(PLATFORM / "check_profile.py"), str(self.root)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_passes_starter(self) -> None:
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_runtime_or_base_image_drift(self) -> None:
        (self.root / ".python-version").write_text("3.14.0\n", encoding="utf-8")
        path = self.root / "Dockerfile"
        path.write_text(
            path.read_text(encoding="utf-8").replace(" AS runtime", " AS unexpected"),
            encoding="utf-8",
        )
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(".python-version", result.stderr)
        self.assertIn("image digests", result.stderr)

    def test_rejects_unapproved_dependency_and_major_upgrade(self) -> None:
        path = self.root / "frontend" / "package.json"
        package = json.loads(path.read_text(encoding="utf-8"))
        package["dependencies"].update({"express": "5.0.0", "react": "20.0.0"})
        path.write_text(json.dumps(package), encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("express is not approved", result.stderr)
        self.assertIn("react must pin exact profile version 19.2.9", result.stderr)

    def test_rejects_exact_dependency_pin_drift(self) -> None:
        path = self.root / "frontend" / "package.json"
        package = json.loads(path.read_text(encoding="utf-8"))
        package["dependencies"]["react"] = "19.2.8"
        path.write_text(json.dumps(package), encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("react must pin exact profile version 19.2.9", result.stderr)

    def test_rejects_npm_lock_version_drift(self) -> None:
        path = self.root / "frontend" / "package-lock.json"
        lock = json.loads(path.read_text(encoding="utf-8"))
        lock["packages"]["node_modules/react"]["version"] = "19.2.8"
        path.write_text(json.dumps(lock), encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("react must lock profile version 19.2.9", result.stderr)

    def test_rejects_python_lock_version_drift(self) -> None:
        path = self.root / "uv.lock"
        lock = path.read_text(encoding="utf-8")
        lock = lock.replace(
            'name = "fastapi"\nversion = "0.165.1"',
            'name = "fastapi"\nversion = "0.165.2"',
            1,
        )
        path.write_text(lock, encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("fastapi must lock profile version 0.165.1", result.stderr)

    def test_rejects_missing_required_design_feature(self) -> None:
        path = self.root / "frontend" / "src" / "style.css"
        stylesheet = path.read_text(encoding="utf-8").replace(":focus-visible", ":focus")
        path.write_text(stylesheet, encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("visible-keyboard-focus", result.stderr)

    def test_rejects_ci_toolchain_version_drift(self) -> None:
        path = self.root / ".github" / "workflows" / "ci.yml"
        workflow = path.read_text(encoding="utf-8").replace(
            'version: "0.11.17"', 'version: "0.11.18"'
        )
        path.write_text(workflow, encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("setup-uv version must match", result.stderr)

    def test_rejects_an_unapproved_lockfile_source(self) -> None:
        path = self.root / "frontend" / "package-lock.json"
        lock = json.loads(path.read_text(encoding="utf-8"))
        lock["packages"]["node_modules/react"]["resolved"] = "https://example.test/react.tgz"
        path.write_text(json.dumps(lock), encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("unapproved package source for node_modules/react", result.stderr)

    def test_reports_missing_manifest_as_error(self) -> None:
        (self.root / "pyproject.toml").unlink()
        result = self.check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("pyproject.toml", result.stderr)
