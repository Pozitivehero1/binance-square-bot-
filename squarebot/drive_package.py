"""Validate a finalized three-file package before handing it to the existing bridge."""
import base64
import hashlib
import json
from pathlib import Path

def assemble(folder: Path) -> dict:
    meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    if meta.get("status") != "ready":
        raise ValueError("Package is not finalized")
    if meta.get("id") != folder.name:
        raise ValueError("Package ID mismatch")
    files = {}
    for name, limit in (("post.txt", 100_000), ("cover.png", 650_000)):
        path = folder / name
        if path.stat().st_size > limit:
            raise ValueError("Package file exceeds limit")
        raw = path.read_bytes()
        if not raw or hashlib.sha256(raw).hexdigest() != meta.get("sha256", {}).get(name):
            raise ValueError("Package checksum mismatch: " + name)
        files[name] = raw
    if not files["cover.png"].startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Expected PNG cover")
    draft = dict(meta["bridge"])
    if draft.get("schema") != 2 or draft.get("created_at") != meta.get("created_at"):
        raise ValueError("Invalid bridge metadata")
    draft.pop("cover_symbol", None)
    draft["text"] = files["post.txt"].decode("utf-8").strip()
    if not draft["text"]:
        raise ValueError("Empty post")
    draft["image_base64"] = base64.b64encode(files["cover.png"]).decode("ascii")
    if len(json.dumps(draft, ensure_ascii=False).encode("utf-8")) > 950_000:
        raise ValueError("Bridge package exceeds limit")
    return draft
