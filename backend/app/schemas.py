"""Pydantic request and response schemas."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator, model_validator

from .document import SheetDocument, document_from_unknown, document_is_empty


def _iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


_FIELD_ZH = {
    "title": "曲名",
    "artist": "艺人",
    "key": "调性",
    "play": "演奏调",
    "tuning": "调弦",
    "content": "谱面文本",
    "capo": "变调夹",
}


def _strip_nonempty(value: object, field_name: str) -> object:
    if isinstance(value, str):
        value = value.strip()
        if not value:
            label = _FIELD_ZH.get(field_name, field_name)
            raise ValueError(f"{label}不能为空")
    return value


class TabBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    artist: str = Field(..., min_length=1, max_length=200)
    key: str = Field(..., min_length=1, max_length=40)
    play: str = Field(default="", max_length=40)
    capo: int = Field(default=0, ge=0, le=12)
    tuning: str = Field(default="E A D G B E", min_length=1, max_length=80)
    tags: list[str] = Field(default_factory=list)
    content: str = Field(default="")
    document: SheetDocument | None = None

    @field_validator("title", "artist", "key", "tuning", mode="before")
    @classmethod
    def strip_required(cls, value: object, info) -> object:
        return _strip_nonempty(value, info.field_name)

    @field_validator("play", "content", mode="before")
    @classmethod
    def strip_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("tags", mode="before")
    @classmethod
    def normalize_tags(cls, value: object) -> list[str]:
        if value is None or value == "":
            return []
        if isinstance(value, str):
            parts = [part.strip() for part in value.split(",")]
            return [part for part in parts if part]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("tags 必须是列表或用逗号分隔的字符串")

    @field_validator("document", mode="before")
    @classmethod
    def parse_document(cls, value: Any) -> SheetDocument | None:
        if value is None or value == "" or value == {}:
            return None
        return document_from_unknown(value)


class TabCreate(TabBase):
    @model_validator(mode="after")
    def require_content_or_document(self) -> TabCreate:
        has_content = bool(self.content and self.content.strip())
        has_document = self.document is not None and not document_is_empty(self.document)
        if not has_content and not has_document:
            raise ValueError("需要提供谱面文本或结构化曲谱")
        return self


class TabUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    artist: str | None = Field(default=None, min_length=1, max_length=200)
    key: str | None = Field(default=None, min_length=1, max_length=40)
    play: str | None = Field(default=None, max_length=40)
    capo: int | None = Field(default=None, ge=0, le=12)
    tuning: str | None = Field(default=None, min_length=1, max_length=80)
    tags: list[str] | None = None
    content: str | None = None
    document: SheetDocument | None = None

    @field_validator("title", "artist", "key", "tuning", mode="before")
    @classmethod
    def strip_optional(cls, value: object, info) -> object:
        if value is None:
            return value
        return _strip_nonempty(value, info.field_name)

    @field_validator("play", "content", mode="before")
    @classmethod
    def strip_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("tags", mode="before")
    @classmethod
    def normalize_tags(cls, value: object) -> list[str] | None:
        if value is None:
            return None
        return TabBase.normalize_tags(value)

    @field_validator("document", mode="before")
    @classmethod
    def parse_document(cls, value: Any) -> SheetDocument | None:
        if value is None:
            return None
        if value == "" or value == {}:
            return None
        return document_from_unknown(value)


class TabOut(TabBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    note_count: int = 0
    document: SheetDocument = Field(default_factory=SheetDocument)

    @field_serializer("created_at", "updated_at")
    def _serialize_tab_times(self, value: datetime) -> str:
        return _iso_utc(value)


class NoteCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)

    @field_validator("content", mode="before")
    @classmethod
    def strip_content(cls, value: object) -> object:
        return _strip_nonempty(value, "content")


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tab_id: int
    content: str
    created_at: datetime

    @field_serializer("created_at")
    def _serialize_note_time(self, value: datetime) -> str:
        return _iso_utc(value)


class HealthOut(BaseModel):
    status: str
    service: str


class ParseIn(BaseModel):
    title: str = ""
    artist: str = ""
    key: str = ""
    play: str = ""
    capo: int = Field(default=0, ge=0, le=12)
    tuning: str = "E A D G B E"
    content: str = Field(..., min_length=1)
    credit: str = ""

    @field_validator("content", mode="before")
    @classmethod
    def strip_parse_content(cls, value: object) -> object:
        return _strip_nonempty(value, "content")


class ParseOut(BaseModel):
    content: str
    document: SheetDocument


class ImportOut(BaseModel):
    format: str
    format_label: str
    filename: str = ""
    warnings: list[str] = Field(default_factory=list)
    dropped: list[str] = Field(default_factory=list)
    tracks: list[str] = Field(default_factory=list)
    track_name: str | None = None
    content: str = ""
    document: SheetDocument
    tab: TabOut | None = None


class ImportFormatsOut(BaseModel):
    formats: list[dict[str, object]]
    extensions: list[str]
    deferred: list[dict[str, str]] = Field(default_factory=list)



class TheoryItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    category: str
    summary: str = ""
    body: str = ""
    svg: str = ""
    key_name: str = ""
    sort_order: int = 0
    tags: list[str] = Field(default_factory=list)



class TheoryItemSummary(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    summary: str = ""
    key_name: str = ""
    sort_order: int = 0
    tags: list[str] = Field(default_factory=list)
    has_svg: bool = True


class TheoryGroupOut(BaseModel):
    category: str
    title: str
    lede: str = ""
    items: list[TheoryItemSummary] = Field(default_factory=list)


class TheoryIndexOut(BaseModel):
    groups: list[TheoryGroupOut] = Field(default_factory=list)
    total: int = 0
