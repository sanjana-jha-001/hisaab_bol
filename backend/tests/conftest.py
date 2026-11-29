"""Test setup: point the app at a temporary SQLite file, never the real database.
This must run before any app module is imported."""
import os
import tempfile

_tmp_dir = tempfile.mkdtemp(prefix="hisaab_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_tmp_dir, 'test.db')}"
