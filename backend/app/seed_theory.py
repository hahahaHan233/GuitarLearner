"""Seed official music-theory articles (SVG diagrams stored in the table)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from .models import TheoryItem, utcnow
from .serialize import tags_to_str

ASSETS = Path(__file__).resolve().parent.parent / "theory_assets"

# Category order used by the 乐理 home page.
THEORY_GROUPS: list[dict[str, str]] = [
    {
        "category": "major-scales",
        "title": "12 个大调：吉他指板音阶顺序图",
        "lede": "每张图在标准调弦的 0–12 品指板上，标出该大调各音级的所有位置。亮色格按 1→2→3→4→5→6→7→1 的音阶顺序排列，不限定某一种指法。",
    },
    {
        "category": "solfege",
        "title": "音名与唱名",
        "lede": "在同一张指板上对照音名与固定唱名，方便把看到的品格和听到的唱名对上。",
    },
    {
        "category": "scale-path",
        "title": "音阶走向",
        "lede": "以 F 大调为例，画出低把位两条八度的音阶路线，看清音高如何在弦与品位之间移动。",
    },
    {
        "category": "scales-up-down",
        "title": "大调上行与下行",
        "lede": "12 个大调各占一行：上行从主音唱到高八度主音，再按相反次序下行返回。",
    },
    {
        "category": "note-line",
        "title": "音名与半音",
        "lede": "用一条数轴标出一组八度里的 12 个半音格，以及全音、半音和等音的位置。",
    },
]

_MAJOR_KEYS = [
    ("c", "C", "C 大调"),
    ("db", "D♭", "D♭ 大调"),
    ("d", "D", "D 大调"),
    ("eb", "E♭", "E♭ 大调"),
    ("e", "E", "E 大调"),
    ("f", "F", "F 大调"),
    ("fsharp", "F♯", "F♯ 大调"),
    ("g", "G", "G 大调"),
    ("ab", "A♭", "A♭ 大调"),
    ("a", "A", "A 大调"),
    ("bb", "B♭", "B♭ 大调"),
    ("b", "B", "B 大调"),
]


def _catalog() -> list[dict]:
    majors = []
    for index, (slug_key, key_name, short) in enumerate(_MAJOR_KEYS, start=1):
        extra = "（等音调：G♭）" if key_name == "F♯" else ""
        majors.append(
            {
                "slug": f"major-{slug_key}",
                "title": f"{short}指板音阶顺序图",
                "category": "major-scales",
                "summary": f"{short}在标准调弦 0–12 品上的全部音级位置。亮色格按音阶顺序 1→2→3→4→5→6→7→1 排列，不限定固定指法。{extra}",
                "body": (
                    "这张图把该大调里每一个音级都标在指板上：空弦到第 12 品，六根弦全部画出。"
                    "格子里同时给出音名和级数，沿 1→2→3→4→5→6→7→1 的顺序阅读即可走到下一个音。"
                    "它是位置总览，不是某一种把位指法的规定走法。"
                ),
                "file": f"major-{slug_key[0].upper() + slug_key[1:] if slug_key != 'fsharp' else 'Fsharp'}-fretboard.svg"
                if slug_key not in {"db", "eb", "ab", "bb", "fsharp"}
                else {
                    "db": "major-Db-fretboard.svg",
                    "eb": "major-Eb-fretboard.svg",
                    "ab": "major-Ab-fretboard.svg",
                    "bb": "major-Bb-fretboard.svg",
                    "fsharp": "major-Fsharp-fretboard.svg",
                }[slug_key],
                "key_name": key_name,
                "sort_order": index,
                "tags": ["大调", "指板", key_name],
            }
        )

    others = [
        {
            "slug": "solfege-fretboard",
            "title": "吉他指板：音名与唱名分布",
            "category": "solfege",
            "summary": "标准调弦、0–12 品。每一格上行是音名，下行是固定唱名（do, re, mi…）。",
            "body": (
                "同一品格同时标出音名和固定唱名，用来把看到的指板位置和唱名习惯对上。"
                "图中覆盖空弦到第 12 品，调弦为 E A D G B E。"
            ),
            "file": "guitar-solfege-fretboard.svg",
            "key_name": "",
            "sort_order": 20,
            "tags": ["唱名", "音名", "指板"],
        },
        {
            "slug": "f-major-scale-path",
            "title": "F 大调在吉他指板上的音阶走向",
            "category": "scale-path",
            "summary": "标准调弦下，F 大调在低把位走出两条八度的路线。箭头按音高从低音弦走向高音弦。",
            "body": (
                "这是一条示范路线，不是唯一指法。沿箭头可以从低音 F 走到高八度，再看清换弦与换品是怎样接上的。"
            ),
            "file": "f-major-fretboard-scale-path.svg",
            "key_name": "F",
            "sort_order": 30,
            "tags": ["F 大调", "音阶走向", "指板"],
        },
        {
            "slug": "major-scales-up-down",
            "title": "大调音阶走向：12 个调的上行与下行",
            "category": "scales-up-down",
            "summary": "每一行是一种大调。上行从主音唱到高八度主音，下行再按相反次序返回。半音关系为：全全半全全全半。",
            "body": (
                "把 12 个大调的上行、下行写在同一张图上，便于对照各调音名，并记住大调音阶里半音出现的位置。"
            ),
            "file": "major-scales-up-down.svg",
            "key_name": "",
            "sort_order": 40,
            "tags": ["大调", "上行", "下行"],
        },
        {
            "slug": "note-semitone-line",
            "title": "音名数轴：半音与全音",
            "category": "note-line",
            "summary": "十二平均律的一组八度：相邻半音格前进一格就是 1 个半音。C♯ 与 D♭ 等音同位，其他升降音亦然。",
            "body": (
                "从 C 到高八度 C 共 12 个半音格。全音跨两格，半音跨一格。"
                "等音（如 C♯ / D♭）落在同一位置，只是记谱名字不同。"
            ),
            "file": "note-name-semitone-number-line.svg",
            "key_name": "",
            "sort_order": 50,
            "tags": ["半音", "全音", "音名"],
        },
    ]
    return majors + others


def _prepare_svg(raw: str) -> str:
    # Prefer the fonts already loaded by the Guitar Leaner UI, without changing the drawing.
    # Use single quotes inside the SVG attribute so the XML stays well-formed.
    return raw.replace(
        "Microsoft YaHei, Noto Sans CJK SC, sans-serif",
        "'Noto Sans SC', 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif",
    )


def _read_asset(name: str) -> str:
    path = ASSETS / name
    if not path.is_file():
        raise FileNotFoundError(f"缺少乐理图文件：{path}")
    return _prepare_svg(path.read_text(encoding="utf-8"))


def official_theory_records() -> list[dict]:
    records = []
    for item in _catalog():
        records.append(
            {
                "slug": item["slug"],
                "title": item["title"],
                "category": item["category"],
                "summary": item["summary"],
                "body": item["body"],
                "svg": _read_asset(item["file"]),
                "key_name": item["key_name"],
                "sort_order": item["sort_order"],
                "tags": item["tags"],
            }
        )
    return records


def ensure_theory_seeds(db: Session) -> int:
    """Insert any missing official theory articles; refresh SVG if a row was left empty."""
    added = 0
    now = utcnow()
    existing = {row.slug: row for row in db.scalars(select(TheoryItem)).all()}
    for record in official_theory_records():
        row = existing.get(record["slug"])
        if row is None:
            db.add(
                TheoryItem(
                    slug=record["slug"],
                    title=record["title"],
                    category=record["category"],
                    summary=record["summary"],
                    body=record["body"],
                    svg=record["svg"],
                    key_name=record["key_name"],
                    sort_order=record["sort_order"],
                    tags=tags_to_str(record["tags"]),
                    created_at=now,
                    updated_at=now,
                )
            )
            added += 1
            continue
        # Official diagrams stay aligned with the vendored assets.
        row.title = record["title"]
        row.category = record["category"]
        row.summary = record["summary"]
        row.body = record["body"]
        row.svg = record["svg"]
        row.key_name = record["key_name"]
        row.sort_order = record["sort_order"]
        row.tags = tags_to_str(record["tags"])
        row.updated_at = now
    db.commit()
    return added


def write_standalone_theory_db(dest: Path, db: Session | None = None) -> Path:
    """Write a downloadable SQLite file that contains only the theory_items table."""
    from .database import Base

    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()

    engine = create_engine(f"sqlite:///{dest}", future=True)
    Base.metadata.create_all(engine, tables=[TheoryItem.__table__])
    maker = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    out = maker()
    try:
        if db is None:
            records = official_theory_records()
            now = utcnow()
            for record in records:
                out.add(
                    TheoryItem(
                        slug=record["slug"],
                        title=record["title"],
                        category=record["category"],
                        summary=record["summary"],
                        body=record["body"],
                        svg=record["svg"],
                        key_name=record["key_name"],
                        sort_order=record["sort_order"],
                        tags=tags_to_str(record["tags"]),
                        created_at=now,
                        updated_at=now,
                    )
                )
        else:
            for row in db.scalars(select(TheoryItem).order_by(TheoryItem.sort_order, TheoryItem.id)).all():
                out.add(
                    TheoryItem(
                        slug=row.slug,
                        title=row.title,
                        category=row.category,
                        summary=row.summary,
                        body=row.body,
                        svg=row.svg,
                        key_name=row.key_name,
                        sort_order=row.sort_order,
                        tags=row.tags,
                        created_at=row.created_at,
                        updated_at=row.updated_at,
                    )
                )
        out.commit()
    finally:
        out.close()
        engine.dispose()
    return dest
