export type Candidate = { id: number; workTitle: string; author: string; excerpt: string; sourceUrl: string; sourceLine: number | null; reason: string };
export type PolishResult = { polishedText: string; changeNotes: string[]; sources: Pick<Candidate, "id" | "workTitle" | "author" | "sourceUrl">[] };
const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
async function request<T>(path: string, body: object): Promise<T> {
  const response = await fetch(`${apiBase}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!response.ok) throw new Error("请求未完成，请检查后端服务与配置。");
  return response.json() as Promise<T>;
}
export async function retrieve(text: string): Promise<Candidate[]> { return (await request<{ candidates: Candidate[] }>("/api/retrieve", { text })).candidates; }
export function polish(text: string, passageIds: number[]): Promise<PolishResult> { return request<PolishResult>("/api/polish", { text, passageIds }); }
