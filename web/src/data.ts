import type {
  AtlasManifest,
  ConceptMapPayload,
  ReaderCatalog,
  ReaderDocument
} from "./types";

export function assetUrl(path: string, baseUrl = import.meta.env.BASE_URL): string {
  const normalizedBase = baseUrl.endsWith("/") ? baseUrl : `${baseUrl}/`;
  return `${normalizedBase}${path.replace(/^\/+/, "")}`;
}

export function embeddableAssetUrl(
  path: string,
  baseUrl = import.meta.env.BASE_URL,
  origin = globalThis.location.origin
): string {
  return new URL(assetUrl(path, baseUrl), `${origin.replace(/\/$/, "")}/`).href;
}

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

export async function loadReaderCatalog(): Promise<ReaderCatalog> {
  const response = await fetch(assetUrl("data/docs/index.json"));
  if (!response.ok) {
    throw new Error(`문서 목록을 불러오지 못했습니다: ${response.status}`);
  }
  return response.json() as Promise<ReaderCatalog>;
}

export async function loadReaderDocument(documentId: string): Promise<ReaderDocument> {
  const response = await fetch(assetUrl(`data/docs/${documentId}.json`));
  if (!response.ok) {
    throw new Error(`로컬 문서를 불러오지 못했습니다: ${response.status}`);
  }
  return response.json() as Promise<ReaderDocument>;
}

export async function loadAtlasManifest(): Promise<AtlasManifest> {
  const response = await fetch(assetUrl("visuals/manifest.json"));
  if (!response.ok) {
    throw new Error(`설명 이미지를 불러오지 못했습니다: ${response.status}`);
  }
  return response.json() as Promise<AtlasManifest>;
}
