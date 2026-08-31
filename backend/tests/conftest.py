from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = PROJECT_ROOT / "backend"

# Keep the project packages ahead of similarly named packages from sibling
# checkouts, while also making repository-root scripts importable.
for path in (str(PROJECT_ROOT), str(BACKEND_ROOT)):
    if path in sys.path:
        sys.path.remove(path)
sys.path[:0] = [str(BACKEND_ROOT), str(PROJECT_ROOT)]
