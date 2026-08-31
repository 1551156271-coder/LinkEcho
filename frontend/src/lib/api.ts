export type Candidate = { id: number; workTitle: string; author: string; excerpt: string; sourceUrl: string; sourceLine: number | null; reason: string };
export type PolishResult = { polishedText: string; changeNotes: string[]; sources: Pick<Candidate, "id" | "workTitle" | "author" | "sourceUrl">[] };
export type RewriteMode = "light" | "deep" | "rewrite";
const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
async function request<T>(path: string, body: object): Promise<T> {
  const response = await fetch(`${apiBase}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!response.ok) {
    let detail = "请求未完成，请检查后端服务与配置。";
    try {
      const payload = await response.json() as { detail?: unknown };
      if (typeof payload.detail === "string" && payload.detail.trim()) detail = payload.detail;
    } catch {
      // Keep the stable fallback for non-JSON proxy errors.
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}
export async function retrieve(text: string): Promise<Candidate[]> { return (await request<{ candidates: Candidate[] }>("/api/retrieve", { text })).candidates; }
export function polish(text: string, passageIds: number[], mode: RewriteMode): Promise<PolishResult> { return request<PolishResult>("/api/polish", { text, passageIds, mode }); }
