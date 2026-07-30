import type { ConceptCluster } from "../types";

function normalize(value: string | undefined): string {
  return (value ?? "").trim().toLocaleLowerCase("ko-KR");
}

export function filterConcepts(
  clusters: ConceptCluster[],
  query: string
): ConceptCluster[] {
  const normalizedQuery = normalize(query);
  if (!normalizedQuery) {
    return clusters;
  }

  return clusters.filter((cluster) => {
    const searchable = [
      cluster.title,
      cluster.definition,
      cluster.why_it_matters,
      ...cluster.keywords,
      ...cluster.sources.flatMap((source) => [source.title, source.section_heading])
    ];
    return searchable.some((value) => normalize(value).includes(normalizedQuery));
  });
}
