
"""Create a clean Day 1 submission ZIP."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DIST_DIR = PROJECT_ROOT / "dist"
ZIP_PATH = DIST_DIR / "Phishing-Link-Checker-Day1.zip"

REQUIRED_FILES = [
    "README.md",
    "requirements.txt",
    "requirements-lock.txt",
    ".env.example",
    "app/main.py",
    "models/phishing_model.joblib",
    "phishing_checker.db",
    "datasets/processed/urls.csv",
    "reports/model_evaluation.json",
    "reports/confusion_matrix.csv",
]

EXCLUDED_DIRS = {
    "venv",
    ".venv-check",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".git",
    "node_modules",
    "dist",
}

EXCLUDED_FILES = {
    ".env",
}

EXCLUDED_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".log",
    ".wal",
    ".shm",
}


def main():
    """Validate project artifacts and create the ZIP."""

    missing = [
        filename
        for filename in REQUIRED_FILES
        if not (PROJECT_ROOT / filename).is_file()
    ]

    if missing:
        print("PACKAGING STOPPED.")
        print("Required files are missing:")

        for filename in missing:
            print("-", filename)

        return 1

    DIST_DIR.mkdir(parents=True, exist_ok=True)

    included_files = []

    with ZipFile(
        ZIP_PATH,
        "w",
        compression=ZIP_DEFLATED,
        compresslevel=6,
    ) as archive:

        for path in PROJECT_ROOT.rglob("*"):

            if not path.is_file():
                continue

            relative = path.relative_to(PROJECT_ROOT)

            if any(
                part in EXCLUDED_DIRS
                for part in relative.parts
            ):
                continue

            if path.name in EXCLUDED_FILES:
                continue

            if path.suffix.lower() in EXCLUDED_SUFFIXES:
                continue

            if path == ZIP_PATH:
                continue

            archive.write(
                path,
                relative.as_posix(),
            )

            included_files.append(relative.as_posix())

    # Verify ZIP integrity.
    with ZipFile(ZIP_PATH, "r") as archive:
        bad_file = archive.testzip()

        if bad_file:
            print("ZIP integrity verification failed:", bad_file)
            return 1

        names = set(archive.namelist())

        if any(
            name == ".env" or name.startswith(".env/")
            for name in names
        ):
            print("Private environment file detected.")
            return 1

    size_mb = ZIP_PATH.stat().st_size / (1024 * 1024)

    print("\n===== DAY 1 PACKAGING SUCCESSFUL =====")
    print("Project files included:", len(included_files))
    print(f"ZIP size: {size_mb:.2f} MB")
    print("ZIP location:", ZIP_PATH)
    print("ZIP integrity: PASSED")
    print("Private .env excluded: YES")

    print("\nSubmission artifacts:")
    for filename in REQUIRED_FILES:
        print("[OK]", filename)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
