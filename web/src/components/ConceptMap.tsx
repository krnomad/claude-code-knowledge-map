import type { ConceptCluster } from "../types";


interface ConceptMapProps {
  clusters: ConceptCluster[];
  selectedId: string | null;
  query: string;
  matchingIds: Set<string>;
  onQueryChange: (query: string) => void;
  onSelect: (id: string) => void;
}


const relationPairs = [
  ["agent-system", "context-memory"],
  ["agent-system", "safety-control"],
  ["agent-system", "practical-use"],
  ["agent-system", "extension"],
  ["context-memory", "extension"],
  ["safety-control", "practical-use"]
];


export function ConceptMap({
  clusters,
  selectedId,
  query,
  matchingIds,
  onQueryChange,
  onSelect
}: ConceptMapProps) {
  const hasQuery = query.trim().length > 0;

  return (
    <section className="atlas" aria-labelledby="atlas-heading">
      <div className="atlas-copy">
        <div className="section-kicker">THE BIG PICTURE</div>
        <h1 id="atlas-heading">Claude Code를<br />하나의 지도로</h1>
        <p>
          11개 공식 문서를 다섯 개의 큰 개념으로 묶었습니다.
          궁금한 영역을 선택해 전체에서 세부로 들어가세요.
        </p>
        <search className="concept-search">
          <label htmlFor="concept-query">키워드로 큰 개념 찾기</label>
          <div className="search-field">
            <span aria-hidden="true">⌕</span>
            <input
              id="concept-query"
              type="search"
              value={query}
              onChange={(event) => onQueryChange(event.target.value)}
              placeholder="CLAUDE.md, 권한, MCP…"
            />
            {query && (
              <button
                type="button"
                onClick={() => onQueryChange("")}
                aria-label="검색어 지우기"
              >
                ×
              </button>
            )}
          </div>
          <output aria-live="polite">
            {hasQuery
              ? `${matchingIds.size}개 큰 개념에서 찾음`
              : `${clusters.length}개 큰 개념을 한눈에`}
          </output>
        </search>
      </div>

      <div className="map-plane">
        <svg
          className="connection-layer"
          viewBox="0 0 1000 760"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <path className="orbit orbit-one" d="M130,380 C170,110 810,70 880,350" />
          <path className="orbit orbit-two" d="M120,410 C180,690 800,710 900,390" />
          <path className="core-ray ray-context-memory" d="M500,380 L235,180" />
          <path className="core-ray ray-extension" d="M500,380 L775,160" />
          <path className="core-ray ray-safety-control" d="M500,380 L185,585" />
          <path className="core-ray ray-practical-use" d="M500,380 L810,575" />
          <path className="core-ray ray-agent-system" d="M500,380 L500,670" />
          {relationPairs.map(([from, to]) => (
            <path
              key={`${from}-${to}`}
              className={`relation relation-${from} relation-${to} ${
                selectedId === from || selectedId === to ? "is-active" : ""
              }`}
              d={relationPath(from, to)}
            />
          ))}
        </svg>

        <div className="system-core" aria-hidden="true">
          <span>CLAUDE</span>
          <strong>CODE</strong>
          <small>AGENTIC SYSTEM</small>
        </div>

        <div className="node-layer">
          {clusters.map((cluster, index) => (
            <button
              key={cluster.id}
              type="button"
              className={`concept-node node-${cluster.id} ${
                selectedId === cluster.id ? "is-selected" : ""
              } ${hasQuery && !matchingIds.has(cluster.id) ? "is-muted" : ""}`}
              style={{ "--node-index": index } as React.CSSProperties}
              onClick={() => onSelect(cluster.id)}
              aria-pressed={selectedId === cluster.id}
              aria-label={`${cluster.title} — ${cluster.definition}`}
              data-match={(!hasQuery || matchingIds.has(cluster.id)).toString()}
            >
              <span className="node-index">{cluster.eyebrow.slice(0, 2)}</span>
              <span className="node-copy">
                <small>{cluster.eyebrow.split("·")[1]}</small>
                <strong>{cluster.title}</strong>
                <em>{cluster.keywords.slice(0, 3).join(" · ")}</em>
                <span className="node-document-count">
                  관련 문서 {new Set(cluster.sources.map((source) => source.document_id)).size}
                </span>
              </span>
              <span className="node-arrow" aria-hidden="true">↗</span>
            </button>
          ))}
        </div>

        <div className="map-legend" aria-hidden="true">
          <span>OVERVIEW</span>
          <i />
          <span>SELECT A TERRITORY</span>
        </div>
      </div>
    </section>
  );
}


function relationPath(from: string, to: string): string {
  const points: Record<string, [number, number]> = {
    "context-memory": [235, 180],
    extension: [775, 160],
    "safety-control": [185, 585],
    "practical-use": [810, 575],
    "agent-system": [500, 670]
  };
  const start = points[from] ?? [500, 380];
  const end = points[to] ?? [500, 380];
  const midpointX = (start[0] + end[0]) / 2;
  const midpointY = (start[1] + end[1]) / 2 - 45;
  return `M${start[0]},${start[1]} Q${midpointX},${midpointY} ${end[0]},${end[1]}`;
}
