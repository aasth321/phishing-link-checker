
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = ROOT / "Day-2"
ZIP_PATH = OUTPUT_DIR / "Phishing-Link-Checker-Day2.zip"

EXCLUDED_DIRS = {
    ".git",
    "venv",
    ".venv",
    ".venv-check",
    ".venv-final",
    "__pycache__",
    "node_modules",
    "dist",
    "Day-2",
}

EXCLUDED_FILES = {
    ".env",
    "phishing_checker.db",
}

def should_include(path):
    relative = path.relative_to(ROOT)

    if any(part in EXCLUDED_DIRS for part in relative.parts):
        return False

    if path.name in EXCLUDED_FILES:
        return False

    if path.suffix in {".pyc", ".pyo"}:
        return False

    if "datasets/raw" in relative.as_posix():
        return False

    return path.is_file()

def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    with zipfile.ZipFile(
        ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:

        for path in ROOT.rglob("*"):
            if should_include(path):
                archive.write(
                    path,
                    path.relative_to(ROOT)
                )

    print("Day 2 ZIP created successfully!")
    print(f"Location: {ZIP_PATH}")
    print(f"Size: {ZIP_PATH.stat().st_size / 1024:.2f} KB")

if __name__ == "__main__":
    main()
