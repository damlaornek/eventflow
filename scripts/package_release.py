"""Package source and reports, excluding credentials, local data and environments."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
output = root.parent / "EventFlow_Uye3_Teslim.zip"
folders = ("app", "tests", "docs", "scripts", "migrations", ".github")
files = ("README.md", "config.py", "run.py", "seed.py", "requirements.txt",
         "requirements-dev.txt", "requirements-prod.txt", "Procfile", ".env.example", ".gitignore")
paths = [root / name for name in files]
for folder in folders:
    paths.extend(p for p in (root / folder).rglob("*") if p.is_file()
                 and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo"))
with ZipFile(output, "w", ZIP_DEFLATED) as archive:
    for path in sorted(paths):
        archive.write(path, path.relative_to(root).as_posix())
with ZipFile(output) as archive:
    assert archive.testzip() is None
    assert not any(name == ".env" or name.startswith((".venv/", ".git/", "instance/"))
                   for name in archive.namelist())
    print(f"Verified {len(archive.namelist())} source/report files: {output.name}")
