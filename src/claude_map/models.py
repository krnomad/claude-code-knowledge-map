import hashlib
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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
            url for document in self.documents for url in (document.url, document.markdown_url)
        )

    def is_allowed(self, url: str) -> bool:
        return url in frozenset(self.target_urls())


class CodeBlock(BaseModel):
    language: str | None = None
    code: str


class Table(BaseModel):
    headers: list[str]
    rows: list[list[str]]


class ImageRef(BaseModel):
    alt: str
    url: str


class Section(BaseModel):
    id: str
    source_anchor: str | None
    heading: str
    level: int
    heading_path: list[str]
    markdown: str
    plain_text: str
    code_blocks: list[CodeBlock]
    tables: list[Table]
    images: list[ImageRef]


class NormalizedDocument(BaseModel):
    id: str
    category: Literal["core-concepts", "using-claude-code"]
    title: str
    canonical_url: str
    markdown_url: str
    fetched_at: str
    html_sha256: str
    markdown_sha256: str
    markdown: str
    sections: list[Section]
    internal_links: list[str]
    outbound_links: list[str]


class CapturedResponse(BaseModel):
    url: str
    status: int
    content_type: str
    body: str
    fetched_at: str
    sha256: str

    @classmethod
    def from_body(
        cls,
        *,
        url: str,
        status: int,
        content_type: str,
        body: str,
        fetched_at: str,
    ) -> "CapturedResponse":
        return cls(
            url=url,
            status=status,
            content_type=content_type,
            body=body,
            fetched_at=fetched_at,
            sha256=hashlib.sha256(body.encode("utf-8")).hexdigest(),
        )


class CrawlReport(BaseModel):
    generated_at: str
    expected_documents: int
    expected_responses: int
    successful_html: int
    successful_markdown: int
    failed_urls: list[str]
    unexpected_urls: list[str]
    valid: bool


class SourceRef(BaseModel):
    document_id: str
    section_id: str


class ConceptCluster(BaseModel):
    id: str
    title: str
    eyebrow: str
    definition: str
    why_it_matters: str
    core_questions: list[str] = Field(min_length=3, max_length=3)
    keywords: list[str] = Field(min_length=5, max_length=10)
    explanation: str
    example: str
    related_concept_ids: list[str] = Field(min_length=2, max_length=4)
    source_refs: list[SourceRef] = Field(min_length=3)


class ConceptMapModel(BaseModel):
    title: str
    description: str
    clusters: list[ConceptCluster] = Field(min_length=5, max_length=5)


class ValidationIssue(BaseModel):
    code: str
    message: str


class ResolvedSource(BaseModel):
    document_id: str
    section_id: str
    title: str
    section_heading: str
    url: str


class FrontendCluster(BaseModel):
    id: str
    title: str
    eyebrow: str
    definition: str
    why_it_matters: str
    core_questions: list[str]
    keywords: list[str]
    explanation: str
    example: str
    related_concept_ids: list[str]
    sources: list[ResolvedSource]


class DocumentSummary(BaseModel):
    id: str
    title: str
    category: Literal["core-concepts", "using-claude-code"]
    url: str


class ConceptMapPayload(BaseModel):
    generated_at: str
    source_count: int
    title: str
    description: str
    clusters: list[FrontendCluster]
    documents: list[DocumentSummary]
