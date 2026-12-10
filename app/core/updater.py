"""Kiểm tra & cập nhật OTA từ GitHub Releases chính thức (TLS 1.2 + kiểm định SHA-256)."""

import hashlib
import json
import os
import tempfile
import urllib.request
from typing import Optional

from . import REPO_SLUG, VERSION


def _ver_tuple(s: str) -> tuple:
    return tuple(int(x) for x in s.lstrip("vV").split(".") if x.isdigit())


def check_latest_release(current: str = VERSION) -> dict:
    url = f"https://api.github.com/repos/{REPO_SLUG}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": f"VXNQR-Smart-Cleaner-Pro/{current}"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as e:
        return {"ok": False, "current": current, "error": str(e)}

    tag = str(data.get("tag_name") or "")
    avail = _ver_tuple(tag) > _ver_tuple(current)
    assets = data.get("assets") or []
    exe_asset = next((a for a in assets if str(a.get("name", "")).lower().endswith(".exe")), None)
    bat_asset = next((a for a in assets if str(a.get("name", "")).lower().endswith(".bat")), None)
    chosen = exe_asset or bat_asset
    return {
        "ok": True,
        "current": current,
        "latest": tag.lstrip("vV"),
        "tag": tag,
        "update_available": avail,
        "release_url": data.get("html_url") or f"https://github.com/{REPO_SLUG}/releases/latest",
        "asset_name": chosen.get("name") if chosen else "",
        "asset_url": chosen.get("browser_download_url") if chosen else "",
        "asset_size": chosen.get("size") if chosen else 0,
        "digest": (chosen.get("digest") or "") if chosen else "",
    }


def download_release_asset(info: dict) -> Optional[str]:
    if not info.get("asset_url"):
        return None
    dest = os.path.join(tempfile.gettempdir(), info["asset_name"] or "VXNQR-Update.exe")
    req = urllib.request.Request(info["asset_url"], headers={"User-Agent": f"VXNQR-Smart-Cleaner-Pro/{VERSION}"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            out.write(chunk)
    dig = str(info.get("digest") or "")
    if dig.startswith("sha256:"):
        with open(dest, "rb") as fh:
            got = hashlib.file_digest(fh, "sha256").hexdigest().lower()
        if got != dig[7:].lower():
            os.remove(dest)
            raise ValueError("Mã kiểm định SHA-256 không khớp với bản phát hành trên GitHub.")
    return dest
