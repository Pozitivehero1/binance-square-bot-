import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, MagicMock

from .drive_queue import DOC, LIMIT, retrieve


class DriveQueueTest(unittest.TestCase):
    def setUp(self):
        target = tempfile.TemporaryDirectory()
        self.addCleanup(target.cleanup)
        self.path = Path(target.name) / "draft.json"
        self.session = Mock()

    def configure(self, rows, content=b'{"schema":2}'):
        listing = Mock()
        listing.json.return_value = {"files": rows}
        response = MagicMock()
        response.__enter__.return_value = response
        response.iter_content.return_value = [content]
        self.session.get.side_effect = [listing, response]
        return response

    def item(self, mime="application/json"):
        return {"id": "testfile", "name": "square-ready-20261203T110000Z-0123456789abcdef",
                "mimeType": mime}

    def test_reads_only_finalized_files_and_downloads_blob(self):
        self.configure([dict(self.item(), name="preview-square-probe.json"), self.item()])
        self.assertTrue(retrieve("folder", "ephemeral", self.path, session=self.session))
        self.assertEqual(self.path.read_bytes(), b'{"schema":2}')
        self.assertIn("'folder' in parents", self.session.get.call_args_list[0].kwargs["params"]["q"])
        self.assertEqual(self.session.get.call_args.kwargs["params"], {"alt": "media"})

    def test_exports_native_docs(self):
        self.configure([self.item(DOC)], b'\xef\xbb\xbf{"schema":2}\r\n')
        self.assertTrue(retrieve("folder", "ephemeral", self.path, session=self.session))
        self.assertEqual(self.path.read_bytes(), b'{"schema":2}')
        self.assertTrue(self.session.get.call_args.args[0].endswith("/export"))

    def test_missing_draft_does_not_reuse_stale_file(self):
        self.path.write_text("stale")
        self.configure([])
        self.assertFalse(retrieve("folder", "ephemeral", self.path, session=self.session))
        self.assertFalse(self.path.exists())

    def test_oversized_download_does_not_leave_a_draft(self):
        self.configure([self.item()], b"x" * (LIMIT + 1))
        with self.assertRaisesRegex(ValueError, "size limit"):
            retrieve("folder", "ephemeral", self.path, session=self.session)
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
