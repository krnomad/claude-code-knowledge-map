import { useEffect, useMemo, useState } from "react";

import { ConceptMap } from "./components/ConceptMap";
import { DetailPanel } from "./components/DetailPanel";
import { loadConceptMap } from "./data";
import { filterConcepts } from "./lib/filterConcepts";
import type { ConceptMapPayload } from "./types";


interface AppProps {
  initialData?: ConceptMapPayload;
}


function conceptFromHash(): string | null {
  const match = window.location.hash.match(/^#concept=([a-z-]+)$/);
  return match?.[1] ?? null;
}


export function App({ initialData }: AppProps) {
  const [data, setData] = useState<ConceptMapPayload | null>(initialData ?? null);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(conceptFromHash);
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (initialData) {
      return;
    }
    loadConceptMap()
      .then(setData)
      .catch((reason: unknown) => {
        setError(reason instanceof Error ? reason.message : "데이터를 불러오지 못했습니다.");
      });
  }, [initialData]);

  useEffect(() => {
    const handleHistory = () => setSelectedId(conceptFromHash());
    window.addEventListener("popstate", handleHistory);
    return () => window.removeEventListener("popstate", handleHistory);
  }, []);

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
    window.history.pushState({}, "", `#concept=${id}`);
  };

  const clearConcept = () => {
    setSelectedId(null);
    window.history.pushState({}, "", window.location.pathname);
  };

  useEffect(() => {
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key !== "Escape") {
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
  }, [query, selectedId]);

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
        <div className="source-status">
          <span className="status-dot" />
          <span>OFFICIAL DOCS</span>
          <strong>{data.source_count.toString().padStart(2, "0")}</strong>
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
            onClose={clearConcept}
            onSelect={selectConcept}
          />
        )}
      </div>

      <footer className="app-footer">
        <span>한국어 공식 문서 기준</span>
        <span>{new Date(data.generated_at).toLocaleDateString("ko-KR")}</span>
      </footer>
    </main>
  );
}
