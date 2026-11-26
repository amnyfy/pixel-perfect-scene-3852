export function routeMeta(title: string, description: string) {
  return [
    { title: `${title} | InterviewAI` },
    { name: "description", content: description },
    { property: "og:title", content: `${title} | InterviewAI` },
    { property: "og:description", content: description },
    { property: "og:type", content: "website" },
    { name: "twitter:card", content: "summary_large_image" },
  ];
}