import os
import tempfile

# Isolated throwaway SQLite DB for every test run (must be set before backend imports).
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
os.environ.setdefault("STT_ENABLED", "false")  # keep tests offline; Whisper is checked manually
