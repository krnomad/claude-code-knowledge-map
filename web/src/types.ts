export interface ResolvedSource {
  document_id: string;
  section_id: string;
  title: string;
  section_heading: string;
  url: string;
}

export interface ConceptCluster {
  id: string;
  title: string;
  eyebrow: string;
  definition: string;
  why_it_matters: string;
  core_questions: string[];
  keywords: string[];
  explanation: string;
  example: string;
  related_concept_ids: string[];
  sources: ResolvedSource[];
}

export interface DocumentSummary {
  id: string;
  title: string;
  category: "core-concepts" | "using-claude-code";
  url: string;
}

export interface ConceptMapPayload {
  generated_at: string;
  source_count: number;
  title: string;
  description: string;
  clusters: ConceptCluster[];
  documents: DocumentSummary[];
}

export interface ReaderDocumentSummary {
  id: string;
  title: string;
  category: "core-concepts" | "using-claude-code";
  official_url: string;
  data_path: string;
  visual_id: string;
}

export interface ReaderCatalog {
  count: number;
  mirror: {
    repository: string;
    commit: string;
    updated_at: string;
    status: string;
  };
  groups: readonly {
    id: string;
    title: string;
    count: number;
    document_ids: readonly string[];
  }[];
  documents: readonly ReaderDocumentSummary[];
}

export interface ReaderTocItem {
  id: string;
  source_id: string;
  heading: string;
  level: number;
}

export interface ReaderDocument {
  id: string;
  title: string;
  category: "core-concepts" | "using-claude-code";
  official_url: string;
  mirror_commit: string;
  mirror_updated_at: string;
  markdown_sha256: string;
  visual_id: string;
  toc: readonly ReaderTocItem[];
  sections: readonly {
    id: string;
    anchor: string;
    heading: string;
    level: number;
    sha256: string;
  }[];
  markdown: string;
}

export interface AtlasSourceRef {
  document_id: string;
  section_id: string;
  anchor: string;
  sha256: string;
}

export interface AtlasVisualEntry {
  id: string;
  title: string;
  kind: "document" | "cluster";
  description: string;
  alt_text: string;
  caption: string;
  status: string;
  svg_path: string;
  png_path: string;
  source_refs: readonly AtlasSourceRef[];
}

export interface AtlasManifest {
  count: number;
  document_count: number;
  cluster_count: number;
  stale_count: number;
  visuals: AtlasVisualEntry[];
}
