import type { AtlasVisualEntry, ConceptCluster } from "../types";
import { AtlasVisual } from "../visuals/AtlasVisual";
import { SourceList } from "./SourceList";


interface DetailPanelProps {
  cluster: ConceptCluster;
  clusters: ConceptCluster[];
  visual?: AtlasVisualEntry;
  onClose: () => void;
  onSelect: (id: string) => void;
  onOpenSource: (documentId: string, anchor: string) => void;
}


export function DetailPanel({
  cluster,
  clusters,
  visual,
  onClose,
  onSelect,
  onOpenSource
}: DetailPanelProps) {
  const related = cluster.related_concept_ids
    .map((id) => clusters.find((item) => item.id === id))
    .filter((item): item is ConceptCluster => Boolean(item));

  return (
    <aside className={`detail-panel tone-${cluster.id}`} aria-label="선택한 개념 상세">
      <div className="detail-toolbar">
        <span>{cluster.eyebrow}</span>
        <button type="button" className="back-button" onClick={onClose}>
          <span aria-hidden="true">←</span> 전체 지도
        </button>
      </div>

      <header className="detail-header">
        <h2>{cluster.title}</h2>
        <p>{cluster.definition}</p>
      </header>

      <div className="detail-scroll">
        <div className="detail-overview">
          <SourceList
            sources={cluster.sources}
            conceptId={cluster.id}
            onOpenSource={onOpenSource}
          />
          {visual && <AtlasVisual visual={visual} onOpenSource={onOpenSource} />}
        </div>

        <div className="detail-body-grid">
          <section className="detail-section">
            <div className="section-kicker">WHY IT MATTERS</div>
            <h3>왜 알아야 할까</h3>
            <p>{cluster.why_it_matters}</p>
          </section>

          <section className="detail-section">
            <div className="section-kicker">QUESTIONS</div>
            <h3>핵심 질문</h3>
            <ol className="question-list">
              {cluster.core_questions.map((question, index) => (
                <li key={question}>
                  <span>{String(index + 1).padStart(2, "0")}</span>
                  {question}
                </li>
              ))}
            </ol>
          </section>

          <section className="detail-section">
            <div className="section-kicker">MENTAL MODEL</div>
            <h3>쉽게 이해하기</h3>
            <p>{cluster.explanation}</p>
            <blockquote>
              <span>예시</span>
              {cluster.example}
            </blockquote>
          </section>

          <section className="detail-section">
            <div className="section-kicker">KEYWORDS</div>
            <h3>기억할 키워드</h3>
            <ul className="keyword-list" aria-label={`${cluster.title} 키워드`}>
              {cluster.keywords.map((keyword) => (
                <li key={keyword}>{keyword}</li>
              ))}
            </ul>
          </section>

          {related.length > 0 && (
            <section className="detail-section related-section">
              <div className="section-kicker">CONNECTIONS</div>
              <h3>이어지는 개념</h3>
              <div className="related-list">
                {related.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => onSelect(item.id)}
                    aria-label={`관련 개념 ${item.title}`}
                  >
                    <span>{item.eyebrow.slice(0, 2)}</span>
                    {item.title}
                    <span aria-hidden="true">→</span>
                  </button>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>
    </aside>
  );
}
