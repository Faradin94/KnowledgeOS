export type User = {
  id: string;
  name: string;
  email: string;
  role: string;
  workspace: string;
  demo: boolean;
  mode: string;
};
export type Doc = {
  id: string;
  name: string;
  category: string;
  version: number;
  restricted: boolean;
  created: number;
  size: number;
  count: number;
};
export type Passage = {
  id: string;
  name: string;
  version: number;
  ref: string;
  text: string;
  score: number;
};
export type View = Doc & {
  versions: number[];
  parts: { ref: string; text: string }[];
};
export type Turn = {
  question: string;
  thread: string;
  answer: string;
  sources: Passage[];
  passages: Passage[];
  mode: string;
  ms: number;
};
export type Stats = {
  queries: number;
  indexed: number;
  chunks: number;
  failed: number;
  abstained: number;
  ms: number | null;
  retrieval: number | null;
  tokens: number | null;
  cost: number | null;
  valid: number | null;
  comparisons: Record<string, number | string>[];
  evaluation: Record<string, number | string>[];
};
export async function request(path: string, body?: unknown, method?: string) {
  const form = body instanceof FormData;
  const response = await fetch("/api/" + path, {
    method: method ?? (body ? "POST" : "GET"),
    headers: {
      "X-KnowledgeOS": "1",
      ...(!form && body ? { "Content-Type": "application/json" } : {}),
    },
    body: form ? body : body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const message = await response.json().catch(() => ({}));
    if (response.status === 401 && path !== "me" && path !== "login")
      window.dispatchEvent(new Event("expired"));
    throw Error(
      typeof message.detail === "string"
        ? message.detail
        : "Check the submitted information and try again.",
    );
  }
  return response;
}
export async function api<T>(
  path: string,
  body?: unknown,
  method?: string,
): Promise<T> {
  return (await request(path, body, method)).json();
}
export async function ask(
  question: string,
  thread: string,
  strategy: string,
  show: (s: string) => void,
): Promise<Turn> {
  const res = await request("ask", { question, thread, strategy });
  const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const rows = buffer.split("\n");
    buffer = rows.pop()!;
    for (const row of rows) {
      const event = JSON.parse(row);
      if (event.error) throw Error(event.error);
      if (event.turn) return event.turn;
      show(event.status);
    }
  }
  throw Error("The connection closed. Check your history before retrying.");
}
