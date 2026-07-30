from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class DocumentSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    category: Literal["core-concepts", "using-claude-code"]
    url: str

    @field_validator("url")
    @classmethod
    def validate_canonical_url(cls, value: str) -> str:
        normalized = value.rstrip("/")
        parsed = urlparse(normalized)
        if parsed.scheme != "https":
            raise ValueError("document URL must use https")
        if parsed.netloc != "code.claude.com":
            raise ValueError("document URL host must be code.claude.com")
        if not parsed.path.startswith("/docs/ko/"):
            raise ValueError("document URL must be under /docs/ko/")
        if parsed.query or parsed.fragment:
            raise ValueError("document URL cannot include query or fragment")
        if parsed.path.endswith(".md"):
            raise ValueError("canonical document URL cannot end in .md")
        return normalized

    @property
    def markdown_url(self) -> str:
        return f"{self.url}.md"


class Manifest(BaseModel):
    model_config = ConfigDict(frozen=True)

    documents: tuple[DocumentSpec, ...]

    @model_validator(mode="after")
    def validate_boundary(self) -> "Manifest":
        if len(self.documents) != 11:
            raise ValueError("manifest must contain exactly 11 documents")

        ids = [document.id for document in self.documents]
        urls = [document.url for document in self.documents]
        if len(ids) != len(set(ids)):
            raise ValueError("manifest contains duplicate document IDs")
        if len(urls) != len(set(urls)):
            raise ValueError("manifest contains duplicate document URLs")
        return self

    def target_urls(self) -> tuple[str, ...]:
        return tuple(
            url
            for document in self.documents
            for url in (document.url, document.markdown_url)
        )

    def is_allowed(self, url: str) -> bool:
        return url in frozenset(self.target_urls())

