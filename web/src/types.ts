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

