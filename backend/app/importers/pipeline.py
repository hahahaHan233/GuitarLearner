from __future__ import annotations

from .ascii import import_ascii
from .chordpro import import_chordpro
from .detect import FORMAT_INFO, detect_format, supported_extensions, supported_formats
from .guitarpro import import_guitarpro
from .json_doc import import_json
from .musicxml import import_musicxml
from .result import ImportError, ImportResult

_HANDLERS = {
    "ascii": import_ascii,
    "json": import_json,
    "guitar-pro": import_guitarpro,
    "musicxml": import_musicxml,
    "chordpro": import_chordpro,
}


def import_bytes(data: bytes, filename: str = "", **overrides) -> ImportResult:
    if data is None or len(data) == 0 or (isinstance(data, bytes) and not data.strip()):
        raise ImportError("文件是空的。")
    fmt = detect_format(filename, data)
    handler = _HANDLERS.get(fmt)
    if handler is None:
        raise ImportError(f"没有为 {fmt} 注册导入器。")
    result = handler(data, filename, **overrides)
    result.format = fmt
    if not result.format_label:
        result.format_label = FORMAT_INFO[fmt][0]
    result.source_filename = filename or result.source_filename
    return result


__all__ = [
    "ImportError",
    "ImportResult",
    "import_bytes",
    "supported_extensions",
    "supported_formats",
]
