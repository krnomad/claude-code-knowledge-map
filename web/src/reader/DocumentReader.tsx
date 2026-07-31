import { isValidElement, useEffect, useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { embeddableAssetUrl } from "../data";
import type {
  AtlasVisualEntry,
  ReaderCatalog,
  ReaderDocument,
  ReaderTocItem
} from "../types";
import { AtlasVisual } from "../visuals/AtlasVisual";


interface DocumentReaderProps {
  catalog: ReaderCatalog;
  document: ReaderDocument;
  section: string | null;
  fromConcept: string | null;
  visual?: AtlasVisualEntry;
  onOpenDocument: (documentId: string, section: string | null) => void;
  onBack: (conceptId: string | null) => void;
}


function nodeText(node: React.ReactNode): string {
  if (typeof node === "string" || typeof node === "number") {
    return String(node);
  }
  if (Array.isArray(node)) {
    return node.map(nodeText).join("");
  }
  if (isValidElement<{ children?: React.ReactNode }>(node)) {
    return nodeText(node.props.children);
  }
  return "";
}


function headingLabel(value: string): string {
  return value.replace(/`([^`]+)`/g, "$1").replace(/\s+/g, " ").trim();
}


function headingId(children: React.ReactNode, toc: readonly ReaderTocItem[]): string | undefined {
  const label = headingLabel(nodeText(children));
  return toc.find((item) => headingLabel(item.heading) === label)?.id;
}


export function DocumentReader({
  catalog,
  document,
  section,
  fromConcept,
  visual,
  onOpenDocument,
  onBack
}: DocumentReaderProps) {
  const [catalogOpen, setCatalogOpen] = useState(true);
  const [tocOpen, setTocOpen] = useState(true);
  const [mobileCatalogOpen, setMobileCatalogOpen] = useState(false);
  const [mobileTocOpen, setMobileTocOpen] = useState(false);
  const documentById = useMemo(
    () => new Map(catalog.documents.map((item) => [item.id, item])),
    [catalog.documents]
  );

  useEffect(() => {
    if (!section) {
      const article = globalThis.document.querySelector<HTMLElement>(".reader-article");
      if (article && typeof article.scrollTo === "function") {
        article.scrollTo({ top: 0 });
      }
      return;
    }
    requestAnimationFrame(() => {
      const target = globalThis.document.getElementById(section);
      if (target && typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ block: "start" });
      }
    });
  }, [document.id, section]);

  const openSection = (anchor: string) => {
    onOpenDocument(document.id, anchor);
    requestAnimationFrame(() => {
      const target = globalThis.document.getElementById(anchor);
      if (target && typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ block: "start" });
      }
    });
  };

  const shellClass = [
    "reader-shell",
    catalogOpen ? "" : "catalog-collapsed",
    tocOpen ? "" : "toc-collapsed",
    !catalogOpen && !tocOpen ? "focus-mode" : ""
  ].filter(Boolean).join(" ");

  return (
    <main className={shellClass} data-testid="reader-shell">
      <header className="reader-topbar">
        <button type="button" className="reader-back" onClick={() => onBack(fromConcept)}>
          <span aria-hidden="true">←</span> 전체 지도
        </button>
        <div className="reader-current">
          <span>LOCAL DOCUMENT</span>
          <strong>{document.title}</strong>
        </div>
        <div className="reader-mirror-status">
          <span className="status-dot" />
          <span>로컬 미러</span>
          <strong>{catalog.mirror.commit.slice(0, 7)}</strong>
        </div>
        <div className="reader-mobile-actions">
          <button type="button" onClick={() => setMobileCatalogOpen(true)}>문서</button>
          <button type="button" onClick={() => setMobileTocOpen(true)}>목차</button>
        </div>
      </header>

      <div className="reader-workspace">
        <aside
          className={`reader-catalog ${mobileCatalogOpen ? "mobile-open" : ""}`}
          aria-label="문서 보관함"
        >
          <div className="reader-sidebar-head">
            <span>DOCUMENT LIBRARY</span>
            <button type="button" onClick={() => setCatalogOpen(false)} aria-label="문서 목록 접기">
              ←
            </button>
            <button
              type="button"
              className="mobile-drawer-close"
              onClick={() => setMobileCatalogOpen(false)}
              aria-label="문서 목록 닫기"
            >
              ×
            </button>
          </div>
          <nav aria-label="문서 목록">
            {catalog.groups.map((group) => (
              <section key={group.id}>
                <h2>{group.title}<span>{String(group.count).padStart(2, "0")}</span></h2>
                {group.document_ids.map((documentId) => {
                  const item = documentById.get(documentId);
                  if (!item) {
                    return null;
                  }
                  return (
                    <button
                      type="button"
                      className={item.id === document.id ? "is-current" : ""}
                      key={item.id}
                      onClick={() => {
                        setMobileCatalogOpen(false);
                        onOpenDocument(item.id, null);
                      }}
                    >
                      {item.title}
                    </button>
                  );
                })}
              </section>
            ))}
          </nav>
        </aside>

        {!catalogOpen && (
          <button
            type="button"
            className="reader-sidebar-restore restore-catalog"
            onClick={() => setCatalogOpen(true)}
            aria-label="문서 목록 펼치기"
          >
            문서 →
          </button>
        )}

        <article className="reader-article">
          <div className="reader-article-meta">
            <span>{document.category === "core-concepts" ? "핵심 개념" : "Claude Code 사용하기"}</span>
            <span>OFFLINE · 11 DOCS</span>
          </div>
          {visual && (
            <AtlasVisual
              visual={visual}
              onOpenSource={(documentId, anchor) => onOpenDocument(documentId, anchor)}
            />
          )}
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h2: ({ children }) => <h2 id={headingId(children, document.toc)}>{children}</h2>,
              h3: ({ children }) => <h3 id={headingId(children, document.toc)}>{children}</h3>,
              h4: ({ children }) => <h4 id={headingId(children, document.toc)}>{children}</h4>,
              a: ({ href, children }) => {
                if (href?.startsWith("#doc=")) {
                  const params = new URLSearchParams(href.slice(1));
                  const documentId = params.get("doc");
                  const targetSection = params.get("section");
                  return (
                    <a
                      href={href}
                      onClick={(event) => {
                        event.preventDefault();
                        if (documentId) {
                          onOpenDocument(documentId, targetSection);
                        }
                      }}
                    >
                      {children}
                    </a>
                  );
                }
                if (href?.startsWith("#")) {
                  const targetSection = decodeURIComponent(href.slice(1));
                  return (
                    <a
                      href={href}
                      onClick={(event) => {
                        event.preventDefault();
                        openSection(targetSection);
                      }}
                    >
                      {children}
                    </a>
                  );
                }
                return <a href={href} target="_blank" rel="noreferrer">{children}</a>;
              },
              img: ({ src, alt }) => src ? (
                <img
                  src={embeddableAssetUrl(src)}
                  alt={alt ?? ""}
                  loading="lazy"
                />
              ) : null
            }}
          >
            {document.markdown}
          </ReactMarkdown>
          <div className="reader-document-end">
            <span>END OF LOCAL DOCUMENT</span>
            <button type="button" onClick={() => onBack(fromConcept)}>전체 지도로 돌아가기 →</button>
          </div>
        </article>

        <aside
          className={`reader-toc ${mobileTocOpen ? "mobile-open" : ""}`}
          aria-label="목차 패널"
        >
          <div className="reader-sidebar-head">
            <span>ON THIS PAGE</span>
            <button type="button" onClick={() => setTocOpen(false)} aria-label="목차 접기">→</button>
            <button
              type="button"
              className="mobile-drawer-close"
              onClick={() => setMobileTocOpen(false)}
              aria-label="목차 닫기"
            >
              ×
            </button>
          </div>
          <nav aria-label="문서 목차">
            {document.toc.map((item) => (
              <a
                key={item.source_id}
                className={`toc-level-${item.level}`}
                href={`#${item.id}`}
                onClick={(event) => {
                  event.preventDefault();
                  setMobileTocOpen(false);
                  openSection(item.id);
                }}
              >
                {item.heading}
              </a>
            ))}
          </nav>
          <a className="official-link" href={document.official_url} target="_blank" rel="noreferrer">
            공식 원문 ↗
          </a>
        </aside>

        {!tocOpen && (
          <button
            type="button"
            className="reader-sidebar-restore restore-toc"
            onClick={() => setTocOpen(true)}
            aria-label="목차 펼치기"
          >
            ← 목차
          </button>
        )}
      </div>
    </main>
  );
}
