from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
PROJECT = Path.cwd()

FILES = (
    "src/argo/knowledge/importer.py",
    "src/argo/knowledge/service.py",
    "src/argo/tests/knowledge/test_importer.py",
    "src/argo/tests/knowledge/test_service.py",
)

for relative in FILES:
    source = ROOT / relative
    destination = PROJECT / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    print(f"created: {relative}")
