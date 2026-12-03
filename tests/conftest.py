"""Make the `shoreline` package importable when pytest runs from the repository root."""
import sys
from pathlib import Path


# __file__ is filled in by Python: it is the path of THIS file, tests/conftest.py.
# Going up one folder gives the tests/ folder, and one more gives the repository root.
THIS_FILE = Path(__file__).resolve()
TESTS_FOLDER = THIS_FILE.parent
REPO_ROOT = TESTS_FOLDER.parent
SRC_FOLDER = REPO_ROOT / "src"

# Put <repository>/src on the import path, so "from shoreline import ..." works.
sys.path.insert(0, str(SRC_FOLDER))
