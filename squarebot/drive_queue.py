"""Read an immutable draft from a private Google Drive intake folder."""
from __future__ import annotations

import argparse
import logging
import os
import re
from pathlib import Path

import requests

API = "https://www.googleapis.com/drive/v3/files"
DOC = "application/vnd.google-apps.document"
ITEM_NAME = re.compile(r"square-ready-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}(?:\.json)?")
DRIVE_ID = re.compile(r"[A-Za-z0-9_-]+")
LIMIT = 950_000
LOG = logging.getLogger(__name__)


def retrieve(folder: str, token: str, output: Path, *, session=None) -> bool:
    if not DRIVE_ID.fullmatch(folder) or not token:
        raise ValueError("Configure the Drive folder ID and read-only access token")
    output.unlink(missing_ok=True)
    owns_session = session is None
    if owns_session:
        session = requests.Session()
    auth = {"Authorization": f"Bearer {token}"}
    try:
        # Prefer the newest finalized packet. Ignore other documents in the folder.
        listing = session.get(API, headers=auth, params={
            "q": f"'{folder}' in parents and trashed = false and name contains 'square-ready-'",
            "fields": "files(id,name,mimeType)",
            "pageSize": 100,
            "orderBy": "name desc",
        }, timeout=20)
        listing.raise_for_status()
        items = listing.json().get("files", [])
        for item in items:
            mime = item.get("mimeType")
            if mime not in {DOC, "application/json", "application/octet-stream", "text/plain"}:
                continue
            if not ITEM_NAME.fullmatch(item.get("name", "")):
                continue
            if not DRIVE_ID.fullmatch(item.get("id", "")):
                raise ValueError("Drive returned an invalid file ID")
            document = mime == DOC
            url = f"{API}/{item['id']}" + ("/export" if document else "")
            params = {"mimeType": "text/plain"} if document else {"alt": "media"}
            with session.get(url, headers=auth, params=params, timeout=20, stream=True) as response:
                response.raise_for_status()
                packet = bytearray()
                for part in response.iter_content(chunk_size=65_536):
                    packet.extend(part)
                    if len(packet) > LIMIT:
                        raise ValueError("Drive draft exceeds the size limit")
            if document:
                packet = packet.decode("utf-8-sig").strip().encode()
            if not packet:
                raise ValueError("Drive draft is empty")
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(packet)
            LOG.info("Retrieved finalized draft from Drive")
            return True
        LOG.info("No finalized draft in Drive")
        return False
    finally:
        if owns_session:
            session.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    retrieve(os.environ.get("SQUARE_DRIVE_FOLDER_ID", ""),
             os.environ.get("SQUARE_DRIVE_TOKEN", ""), args.output)


if __name__ == "__main__":
    main()
