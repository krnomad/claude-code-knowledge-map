import type { ConceptMapPayload } from "./types";

export function conceptMapUrl(baseUrl: string): string {
  const normalizedBase = baseUrl.endsWith("/") ? baseUrl : `${baseUrl}/`;
  return `${normalizedBase}data/concept-map.json`;
}

export async function loadConceptMap(): Promise<ConceptMapPayload> {
  const response = await fetch(conceptMapUrl(import.meta.env.BASE_URL));
  if (!response.ok) {
    throw new Error(`개념 지도 데이터를 불러오지 못했습니다: ${response.status}`);
  }
  return response.json() as Promise<ConceptMapPayload>;
}
