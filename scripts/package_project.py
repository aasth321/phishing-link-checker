"""
Create a clean ZIP of the project for sharing or submission.

Run from the project folder:
    python -m scripts.package_project

The ZIP is written to dist/phishing-link-protector.zip and leaves out
virtual environments, node_modules, caches, databases and the .env file
(which contains your secret admin key).
"""

import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / "dist" / "phishing-link-protector.zip"

EXCLUDED_FOLDERS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", "dist", ".idea",
}
EXCLUDED_FILES = {".env", ".DS_Store", "Thumbs.db"}
EXCLUDED_SUFFIXES = {".db", ".sqlite3", ".pyc", ".log", ".tmp"}


def should_include(path: Path) -> bool:
    relative = path.relative_to(PROJECT_ROOT)
    if any(part in EXCLUDED_FOLDERS for part in relative.parts):
        return False
    return path.name not in EXCLUDED_FILES and path.suffix not in EXCLUDED_SUFFIXES


def main() -> None:
    OUTPUT.parent.mkdir(exist_ok=True)
    files = sorted(p for p in PROJECT_ROOT.rglob("*") if p.is_file() and should_include(p))

    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, Path("phishing-link-protector") / path.relative_to(PROJECT_ROOT))

    size_mb = OUTPUT.stat().st_size / 1_000_000
    print(f"Created {OUTPUT} ({len(files)} files, {size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
