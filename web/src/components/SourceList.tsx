import type { ResolvedSource } from "../types";


interface SourceListProps {
  sources: ResolvedSource[];
  conceptId: string;
}


function sourceAnchor(url: string): string | null {
  const hash = new URL(url).hash.slice(1);
  return hash || null;
}


export function SourceList({ sources, conceptId }: SourceListProps) {
  if (sources.length === 0) {
    return null;
  }

  return (
    <section className="detail-section source-section" aria-labelledby="source-heading">
      <div className="section-kicker">OFFICIAL SOURCES</div>
      <h3 id="source-heading">공식 근거</h3>
      <ol className="source-list">
        {sources.map((source, index) => (
          <li key={`${source.document_id}-${source.section_id}`}>
            <div className="source-copy">
              <span className="source-index">{String(index + 1).padStart(2, "0")}</span>
              <span>
                <strong>{source.title}</strong>
                <small>{source.section_heading}</small>
              </span>
            </div>
            <div className="source-actions">
              <a
                className="source-local-link"
                href={
                  `#doc=${source.document_id}`
                  + `${sourceAnchor(source.url) ? `&section=${sourceAnchor(source.url)}` : ""}`
                  + `&from=${conceptId}`
                }
              >
                이 사이트에서 읽기
              </a>
              <a
                className="source-official-link"
                href={source.url}
                target="_blank"
                rel="noreferrer"
              >
                공식 원문 ↗
              </a>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
