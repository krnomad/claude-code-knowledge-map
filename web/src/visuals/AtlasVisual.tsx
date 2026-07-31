import { useEffect, useRef, useState } from "react";

import { embeddableAssetUrl } from "../data";
import type { AtlasVisualEntry } from "../types";


interface AtlasVisualProps {
  visual: AtlasVisualEntry;
  onOpenSource: (documentId: string, anchor: string) => void;
}


export function AtlasVisual({ visual, onOpenSource }: AtlasVisualProps) {
  const [expanded, setExpanded] = useState(false);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const svgUrl = embeddableAssetUrl(visual.svg_path);
  const pngUrl = embeddableAssetUrl(visual.png_path);

  useEffect(() => {
    if (!expanded) {
      return;
    }
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setExpanded(false);
      }
    };
    document.body.classList.add("lightbox-open");
    window.addEventListener("keydown", handleKey);
    return () => {
      document.body.classList.remove("lightbox-open");
      window.removeEventListener("keydown", handleKey);
      triggerRef.current?.focus();
    };
  }, [expanded]);

  return (
    <figure className="atlas-visual">
      <button
        ref={triggerRef}
        type="button"
        className="atlas-visual-trigger"
        onClick={() => setExpanded(true)}
        aria-label={`${visual.title} 확대`}
      >
        <img src={pngUrl} alt={visual.alt_text} />
        <span>확대해서 보기 ↗</span>
      </button>
      <figcaption>
        <strong>{visual.title}</strong>
        <span>{visual.caption}</span>
        <small>문서 기반 재구성</small>
      </figcaption>

      {expanded && (
        <div className="visual-lightbox" role="dialog" aria-modal="true" aria-label={visual.title}>
          <div className="visual-lightbox-toolbar">
            <div>
              <span>TECHNICAL ATLAS</span>
              <strong>{visual.title}</strong>
            </div>
            <div className="visual-lightbox-actions">
              <a href={svgUrl} target="_blank" rel="noreferrer">SVG 임베드 열기</a>
              <a href={pngUrl} target="_blank" rel="noreferrer">PNG 임베드 열기</a>
              <button type="button" onClick={() => setExpanded(false)} aria-label="확대 보기 닫기">
                ×
              </button>
            </div>
          </div>
          <div className="visual-lightbox-canvas">
            <img src={svgUrl} alt={visual.alt_text} />
          </div>
          <div className="visual-lightbox-footer">
            <span>{visual.caption}</span>
            <strong>문서 기반 재구성</strong>
            {visual.source_refs[0] && (
              <button
                type="button"
                onClick={() => {
                  const source = visual.source_refs[0];
                  setExpanded(false);
                  onOpenSource(source.document_id, source.anchor);
                }}
              >
                근거 섹션으로 이동 →
              </button>
            )}
          </div>
        </div>
      )}
    </figure>
  );
}
