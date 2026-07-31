import type { ResolvedSource } from "../types";


interface SourceListProps {
  sources: ResolvedSource[];
  conceptId: string;
  onOpenSource: (documentId: string, anchor: string) => void;
}


function sourceAnchor(url: string): string | null {
  const hash = new URL(url).hash.slice(1);
  return hash || null;
}


export function SourceList({ sources, conceptId, onOpenSource }: SourceListProps) {
  if (sources.length === 0) {
    return null;
  }

  const documents = Array.from(
    sources.reduce((groups, source) => {
      const current = groups.get(source.document_id);
      if (current) {
        if (!current.sections.includes(source.section_heading)) {
          current.sections.push(source.section_heading);
        }
        return groups;
      }

      groups.set(source.document_id, {
        ...source,
        anchor: sourceAnchor(source.url) ?? "",
        sections: [source.section_heading]
      });
      return groups;
    }, new Map<string, ResolvedSource & { anchor: string; sections: string[] }>()).values()
  );

  return (
    <section className="detail-section source-section" aria-labelledby="source-heading">
      <div className="section-kicker">NEXT READING</div>
      <h3 id="source-heading">문서로 이어서 읽기</h3>
      <p className="source-intro">
        이 개념을 설명하는 공식 문서를 보관함에서 바로 이어 읽을 수 있습니다.
      </p>
      <ol className="source-list">
        {documents.map((source, index) => (
          <li key={source.document_id}>
            <div className="source-copy">
              <span className="source-index">{String(index + 1).padStart(2, "0")}</span>
              <span>
                <strong>{source.title}</strong>
                <small>{source.sections.join(" · ")}</small>
              </span>
            </div>
            <div className="source-actions">
              <a
                className="source-local-link"
                href={
                  `#doc=${source.document_id}`
                  + `${source.anchor ? `&section=${source.anchor}` : ""}`
                  + `&from=${conceptId}`
                }
                aria-label={`${source.title} 본문 열기`}
                onClick={(event) => {
                  event.preventDefault();
                  onOpenSource(source.document_id, source.anchor);
                }}
              >
                본문 열기 <span aria-hidden="true">→</span>
              </a>
              <a
                className="source-official-link"
                href={source.url}
                target="_blank"
                rel="noreferrer"
              >
                공식 원문 <span aria-hidden="true">↗</span>
              </a>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
