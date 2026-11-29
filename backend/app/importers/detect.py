"""Detect an import format from a filename and file bytes."""

from __future__ import annotations

import json
import zipfile
from io import BytesIO

from .result import ImportError

# id -> (label, extensions)
FORMAT_INFO: dict[str, tuple[str, tuple[str, ...]]] = {
    "ascii": ("ASCII 六线谱", (".txt", ".md")),
    "json": ("Guitar Leaner JSON", (".json",)),
    "guitar-pro": ("Guitar Pro", (".gp3", ".gp4", ".gp5", ".gpx")),
    "musicxml": ("MusicXML", (".musicxml", ".xml", ".mxl")),
    "chordpro": ("ChordPro", (".cho", ".chopro", ".crd", ".pro")),
}

UNSUPPORTED: dict[str, str] = {
    ".gp": "暂不支持 Guitar Pro 7/8（.gp）文件。请先导出为 Guitar Pro 5（.gp5）或 MusicXML 再导入。",
    ".pdf": "暂不支持导入 PDF。请导出为 MusicXML、Guitar Pro 3–5、ChordPro 或 ASCII 六线谱。",
    ".png": "暂不支持导入图片。",
    ".jpg": "暂不支持导入图片。",
    ".jpeg": "暂不支持导入图片。",
}


def extension_of(filename: str) -> str:
    name = (filename or "").rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    if "." not in name:
        return ""
    return "." + name.rsplit(".", 1)[-1].lower()


def _is_zip(data: bytes) -> bool:
    return data[:2] == b"PK"


def _zip_names(data: bytes) -> list[str]:
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            return archive.namelist()
    except zipfile.BadZipFile:
        return []


def _looks_like_gp7(data: bytes) -> bool:
    if not _is_zip(data):
        return False
    names = _zip_names(data)
    joined = " ".join(names).lower()
    return "score.gpif" in joined or "content/score.gpif" in joined or any(
        name.lower().endswith(".gpif") for name in names
    )


def _looks_like_mxl(data: bytes) -> bool:
    if not _is_zip(data):
        return False
    names = [name.lower() for name in _zip_names(data)]
    return any(name.endswith("container.xml") or name.endswith(".musicxml") or name.endswith(".xml") for name in names)


def _looks_like_musicxml_text(text: str) -> bool:
    head = text[:4000].lower()
    return "<score-partwise" in head or "<score-timewise" in head or "http://www.musicxml.org" in head


def _looks_like_chordpro(text: str) -> bool:
    if not text.strip():
        return False
    lowered = text.lower()
    if "{title:" in lowered or "{t:" in lowered or "{start_of_" in lowered or "{soc}" in lowered:
        return True
    # Bracketed chords on lyric lines: [C] or [Am7]
    import re

    return bool(re.search(r"\[[A-G][#b]?(?:m|maj|min|sus|dim|aug|add|M)?[0-9]{0,2}(?:/[A-G][#b]?)?\]", text))


def _looks_like_ascii_tab(text: str) -> bool:
    import re

    pattern = re.compile(r"^\s*([eEBGDA]|[1-6])\s*[|:]", re.MULTILINE)
    return len(pattern.findall(text)) >= 4


def _looks_like_json_document(text: str) -> bool:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return False
    if not isinstance(payload, dict):
        return False
    if "systems" in payload or "diagrams" in payload or "lyric_sections" in payload:
        return True
    if "document" in payload and isinstance(payload["document"], dict):
        return True
    return False


def detect_format(filename: str, data: bytes) -> str:
    """Return a format id, or raise ImportError."""
    if not data or not data.strip():
        raise ImportError("文件是空的。")

    ext = extension_of(filename)

    if ext in UNSUPPORTED:
        # .gp might be a misnamed older file; sniff before rejecting.
        if ext == ".gp" and _looks_like_gp7(data):
            raise ImportError(UNSUPPORTED[ext])
        if ext == ".gp" and not _is_zip(data):
            # Older GP files sometimes use .gp; try the Guitar Pro 3–5 path.
            return "guitar-pro"
        raise ImportError(UNSUPPORTED[ext])

    if _looks_like_gp7(data):
        raise ImportError(UNSUPPORTED[".gp"])

    if ext in {".gp3", ".gp4", ".gp5", ".gpx"}:
        return "guitar-pro"
    if ext == ".mxl" or (ext in {".musicxml", ".xml"} and (_is_zip(data) or True)):
        if ext == ".mxl" or _looks_like_mxl(data):
            return "musicxml"
        if ext in {".musicxml", ".xml"}:
            text = _decode(data)
            if _looks_like_musicxml_text(text):
                return "musicxml"
            if ext == ".xml":
                raise ImportError("这个 XML 文件不是 MusicXML。")
    if ext in {".cho", ".chopro", ".crd", ".pro"}:
        return "chordpro"
    if ext == ".json":
        return "json"
    if ext in {".txt", ".md"}:
        text = _decode(data)
        if _looks_like_json_document(text):
            return "json"
        if _looks_like_chordpro(text) and not _looks_like_ascii_tab(text):
            return "chordpro"
        return "ascii"

    # Sniff when the extension is missing or generic.
    if _looks_like_mxl(data):
        return "musicxml"
    text = _decode(data, required=False)
    if text:
        if _looks_like_musicxml_text(text):
            return "musicxml"
        if _looks_like_json_document(text):
            return "json"
        if _looks_like_ascii_tab(text):
            return "ascii"
        if _looks_like_chordpro(text):
            return "chordpro"

    # Binary Guitar Pro 3–5 files often start with "FICHIER GUITAR PRO" or "FICHIER GUITAR"
    head = data[:64]
    if head.startswith(b"FICHIER GUITAR") or b"GUITAR PRO" in head.upper():
        return "guitar-pro"

    if ext:
        supported = ", ".join(sorted({ext_ for _, exts in FORMAT_INFO.values() for ext_ in exts}))
        raise ImportError(f"不支持这种文件类型（{ext}）。Guitar Leaner 可以导入：{supported}。")
    raise ImportError(
        "无法识别文件类型。请使用 Guitar Pro 3–5（.gp3、.gp4、.gp5、.gpx）、"
        "MusicXML（.musicxml、.xml、.mxl）、ChordPro（.cho、.chopro、.crd、.pro）、"
        "ASCII 六线谱（.txt、.md），或本应用的 JSON 曲谱。"
    )


def _decode(data: bytes, required: bool = True) -> str:
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "latin-1"):
        try:
            text = data.decode(encoding)
            if encoding == "latin-1" and not required:
                # Latin-1 never fails; only accept it when the result looks textual.
                if "\x00" in text[:200]:
                    return ""
            return text
        except UnicodeDecodeError:
            continue
    if required:
        raise ImportError("无法按文本读取这个文件。")
    return ""


def supported_extensions() -> list[str]:
    exts = [ext for _, group in FORMAT_INFO.values() for ext in group]
    return sorted(set(exts))


def supported_formats() -> list[dict[str, object]]:
    return [
        {"id": key, "label": label, "extensions": list(exts)}
        for key, (label, exts) in FORMAT_INFO.items()
    ]
