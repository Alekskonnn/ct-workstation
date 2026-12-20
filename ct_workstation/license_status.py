"""Read local TotalSegmentator license status without exposing the key."""
import json
import os
from pathlib import Path


def local_license_home():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "CTWorkstation" / "TotalSegmentator"


def has_saved_license(home=None):
    """Report whether a nonempty key is stored; do not assert its validity."""
    config = Path(home) / "config.json" if home is not None else local_license_home() / "config.json"
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return False
    return isinstance(data, dict) and isinstance(data.get("license_number"), str) and bool(data["license_number"].strip())
