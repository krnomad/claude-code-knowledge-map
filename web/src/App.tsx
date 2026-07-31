import { useEffect, useMemo, useState } from "react";

import { ConceptMap } from "./components/ConceptMap";
import { DetailPanel } from "./components/DetailPanel";
import {
  loadAtlasManifest,
  loadConceptMap,
  loadReaderCatalog,
  loadReaderDocument
} from "./data";
import { filterConcepts } from "./lib/filterConcepts";
import { DocumentReader } from "./reader/DocumentReader";
import type {
  AtlasManifest,
  ConceptMapPayload,
  ReaderCatalog,
  ReaderDocument
} from "./types";


interface AppProps {
  initialData?: ConceptMapPayload;
  initialAtlasManifest?: AtlasManifest;
}

interface ReaderTarget {
  documentId: string;
  section: string | null;
  fromConcept: string | null;
}


function conceptFromHash(): string | null {
  const match = window.location.hash.match(/^#concept=([a-z-]+)$/);
  return match?.[1] ?? null;
}

function readerFromHash(): ReaderTarget | null {
  const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
  const documentId = params.get("doc");
  if (!documentId) {
    return null;
  }
  return {
    documentId,
    section: params.get("section"),
    fromConcept: params.get("from")
  };
}

function readerHash(target: ReaderTarget): string {
  const params = new URLSearchParams({ doc: target.documentId });
  if (target.section) {
    params.set("section", target.section);
  }
  if (target.fromConcept) {
    params.set("from", target.fromConcept);
  }
  return `#${params.toString()}`;
}


export function App({ initialData, initialAtlasManifest }: AppProps) {
  const [data, setData] = useState<ConceptMapPayload | null>(initialData ?? null);
  const [atlasManifest, setAtlasManifest] = useState<AtlasManifest | null>(
    initialAtlasManifest ?? null
  );
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(conceptFromHash);
  const [readerTarget, setReaderTarget] = useState<ReaderTarget | null>(readerFromHash);
  const [readerCatalog, setReaderCatalog] = useState<ReaderCatalog | null>(null);
  const [readerDocument, setReaderDocument] = useState<ReaderDocument | null>(null);
  const [readerError, setReaderError] = useState<string | null>(null);
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!initialData) {
      loadConceptMap()
        .then(setData)
        .catch((reason: unknown) => {
          setError(reason instanceof Error ? reason.message : "데이터를 불러오지 못했습니다.");
        });
    }
    if (!initialAtlasManifest) {
      loadAtlasManifest().then(setAtlasManifest).catch(() => undefined);
    }
  }, [initialAtlasManifest, initialData]);

  useEffect(() => {
    const handleHistory = () => {
      const target = readerFromHash();
      setReaderTarget(target);
      setSelectedId(target ? null : conceptFromHash());
    };
    window.addEventListener("popstate", handleHistory);
    window.addEventListener("hashchange", handleHistory);
    return () => {
      window.removeEventListener("popstate", handleHistory);
      window.removeEventListener("hashchange", handleHistory);
    };
  }, []);

  useEffect(() => {
    if (!readerTarget) {
      setReaderDocument(null);
      setReaderError(null);
      return;
    }
    let active = true;
    setReaderDocument(null);
    setReaderError(null);
    Promise.all([
      readerCatalog ? Promise.resolve(readerCatalog) : loadReaderCatalog(),
      loadReaderDocument(readerTarget.documentId)
    ])
      .then(([catalog, document]) => {
        if (!active) {
          return;
        }
        setReaderCatalog(catalog);
        setReaderDocument(document);
      })
      .catch((reason: unknown) => {
        if (active) {
          setReaderError(
            reason instanceof Error ? reason.message : "로컬 문서를 불러오지 못했습니다."
          );
        }
      });
    return () => {
      active = false;
    };
  }, [readerTarget]);

  const selected = useMemo(
    () => data?.clusters.find((cluster) => cluster.id === selectedId) ?? null,
    [data, selectedId]
  );
  const matchingIds = useMemo(
    () => new Set(data ? filterConcepts(data.clusters, query).map((cluster) => cluster.id) : []),
    [data, query]
  );

  const selectConcept = (id: string) => {
    setSelectedId(id);
    setReaderTarget(null);
    window.history.pushState({}, "", `#concept=${id}`);
  };

  const clearConcept = () => {
    setSelectedId(null);
    setReaderTarget(null);
    window.history.pushState({}, "", window.location.pathname);
  };

  const openDocument = (
    documentId: string,
    section: string | null,
    fromConcept: string | null = readerTarget?.fromConcept ?? selectedId
  ) => {
    const target = { documentId, section, fromConcept };
    setReaderTarget(target);
    setSelectedId(null);
    window.history.pushState({}, "", readerHash(target));
  };

  const returnToMap = (conceptId: string | null) => {
    setReaderTarget(null);
    setReaderDocument(null);
    setSelectedId(conceptId);
    window.history.pushState(
      {},
      "",
      conceptId ? `#concept=${conceptId}` : window.location.pathname
    );
  };

  useEffect(() => {
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key !== "Escape" || readerTarget) {
        return;
      }
      if (query) {
        setQuery("");
      } else if (selectedId) {
        clearConcept();
      }
    };
    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [query, readerTarget, selectedId]);

  if (readerTarget) {
    if (readerError) {
      return (
        <main className="load-state">
          <h1>로컬 문서를 열 수 없습니다</h1>
          <p>{readerError}</p>
          <button type="button" onClick={() => returnToMap(readerTarget.fromConcept)}>
            전체 지도
          </button>
        </main>
      );
    }
    if (!readerCatalog || !readerDocument) {
      return <main className="load-state"><p>로컬 문서를 펼치는 중…</p></main>;
    }
    return (
      <DocumentReader
        catalog={readerCatalog}
        document={readerDocument}
        section={readerTarget.section}
        fromConcept={readerTarget.fromConcept}
        visual={atlasManifest?.visuals.find(
          (visual) => visual.id === readerDocument.visual_id
        )}
        onOpenDocument={(documentId, section) => openDocument(
          documentId,
          section,
          readerTarget.fromConcept
        )}
        onBack={returnToMap}
      />
    );
  }

  if (error) {
    return <main className="load-state"><h1>지도를 열 수 없습니다</h1><p>{error}</p></main>;
  }

  if (!data) {
    return <main className="load-state"><p>지식 지도를 펼치는 중…</p></main>;
  }

  return (
    <main className={`app-shell ${selected ? "has-selection" : ""}`}>
      <header className="topbar">
        <a className="wordmark" href="/" onClick={(event) => {
          event.preventDefault();
          clearConcept();
        }}>
          <span>CLAUDE / CODE</span>
          <strong>KNOWLEDGE MAP</strong>
        </a>
        <div className="topbar-actions">
          <button
            type="button"
            className="library-button"
            aria-label="문서 보관함 열기"
            onClick={() => openDocument(data.documents[0]?.id ?? "how-claude-code-works", null)}
          >
            문서 보관함 <span>11</span>
          </button>
          <div className="source-status">
            <span className="status-dot" />
            <span>LOCAL DOCS</span>
            <strong>{data.source_count.toString().padStart(2, "0")}</strong>
          </div>
        </div>
      </header>

      <div className="workspace">
        <ConceptMap
          clusters={data.clusters}
          selectedId={selectedId}
          query={query}
          matchingIds={matchingIds}
          onQueryChange={setQuery}
          onSelect={selectConcept}
        />
        {selected && (
          <DetailPanel
            cluster={selected}
            clusters={data.clusters}
            visual={atlasManifest?.visuals.find(
              (visual) => visual.id === `cluster-${selected.id}`
            )}
            onClose={clearConcept}
            onSelect={selectConcept}
            onOpenSource={(documentId, anchor) => openDocument(
              documentId,
              anchor,
              selected.id
            )}
          />
        )}
      </div>

      <footer className="app-footer">
        <span>한국어 공식 문서 로컬 미러</span>
        <span>{new Date(data.generated_at).toLocaleDateString("ko-KR")}</span>
      </footer>
    </main>
  );
}
