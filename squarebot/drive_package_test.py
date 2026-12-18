import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from .drive_package import assemble

class PackageTest(unittest.TestCase):
    def test_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            files = {"post.txt": "Test article".encode(), "cover.png": b"\x89PNG\r\n\x1a\nfixture"}
            for name, raw in files.items():
                (folder / name).write_bytes(raw)
            meta = {"id": folder.name, "status": "ready", "created_at": "2026-12-18T08:00:00Z",
                    "sha256": {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()},
                    "bridge": {"schema": 2, "created_at": "2026-12-18T08:00:00Z"}}
            (folder / "metadata.json").write_text(json.dumps(meta))
            self.assertEqual(assemble(folder)["text"], "Test article")
            (folder / "post.txt").write_text("modified")
            with self.assertRaises(ValueError):
                assemble(folder)
