"""Local conftest for tests/ — adds app/ to sys.path at collection time."""
import sys
from pathlib import Path

# Add app/ to sys.path so tool modules resolve as top-level names
_app_path = str(Path(__file__).parent.parent / "app")
if _app_path not in sys.path:
    sys.path.insert(0, _app_path)
