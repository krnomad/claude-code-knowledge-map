import type { ResolvedSource } from "../types";


interface SourceListProps {
  sources: ResolvedSource[];
}


export function SourceList({ sources }: SourceListProps) {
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
            <a href={source.url} target="_blank" rel="noreferrer">
              <span className="source-index">{String(index + 1).padStart(2, "0")}</span>
              <span>
                <strong>{source.title}</strong>
                <small>{source.section_heading}</small>
              </span>
              <span aria-hidden="true" className="external-mark">↗</span>
            </a>
          </li>
        ))}
      </ol>
    </section>
  );
}

