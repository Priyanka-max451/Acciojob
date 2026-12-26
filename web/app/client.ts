export type Address = { label: string; lat: number; lng: number };
export type Profile = {
  city: string;
  diet: string;
  budget: number;
  allergens: string[];
  address?: Address;
};
export type Dish = {
  dish_id: string;
  name: string;
  price: number;
  restaurant_name: string;
  restaurant_id: string;
  rating: number;
  dish_rating: number;
  eta: number;
  veg_type: string;
  allergens: string[];
  jain_friendly: boolean;
  spice_level: number;
  cuisine: string;
  quantity: number;
  is_open: boolean;
  available: boolean;
  estimated_location: boolean;
  open_hours: string;
};
export type Cart = {
  items: Dish[];
  version: number;
  total: number | null;
  fees: number;
  eta: number;
  high_value: boolean;
  above_default: boolean;
  issues: string[];
  constraints: {
    max_total?: number;
    max_eta?: number;
    allergens?: string[];
    min_spice?: number;
    max_spice?: number;
    diet?: string;
  };
  expires?: string;
};
export type Order = {
  order_id: string;
  created_at: string;
  status: string;
  eta: number;
  total: number;
  items: Pick<Dish, "dish_id" | "name" | "quantity" | "price">[];
  events: { state: string; at: string }[];
};
export type Thread = { id: string; title: string; revision: number };
export type Trace = {
  name: string;
  inputs: Record<string, string | number>;
  summary?: Record<string, string | number>;
  code?: string;
  ms?: number;
};
export type Chunk =
  | ({ type: "tool_result" | "tool_start" } & Trace)
  | { type: "cart_updated" | "preview" | "high_value_required"; cart: Cart }
  | { type: "recommendations" | "alternative"; items: Dish[]; count?: number }
  | { type: "text_delta"; text: string }
  | { type: "status_changed"; order: Order }
  | {
      type: "provider";
      model: string;
      status: string;
      tokens?: number;
      ms?: number;
    }
  | { type: "error"; code: string }
  | { type: "message_start" | "complete"; revision: number }
  | { type: "confirmation_required" | "order_placed" };
export type Message = {
  role: string;
  body: string;
  payload?: { events?: Chunk[] };
};
export type History = { busy: boolean; revision: number; messages: Message[] };
export const money = (n: number | null) =>
  n === null ? "Unavailable" : "₹" + n.toLocaleString("en-IN");
export async function request(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
  signal?: AbortSignal,
) {
  const r = await fetch("/api/" + path, {
    method,
    ...(body && method !== "GET" ? { body: JSON.stringify(body) } : {}),
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    signal,
  });
  if (!r.ok) {
    let code = (await r.json().catch(() => ({}))).code || "Unable to connect";
    if (code === "UNAUTHORIZED" && path !== "profile")
      window.dispatchEvent(new Event("expired"));
    throw new Error(code.replaceAll("_", " ").toLowerCase());
  }
  return r;
}
export async function api<T>(
  path: string,
  body?: unknown,
  method?: string,
  signal?: AbortSignal,
): Promise<T> {
  const r = await request(path, body, method, signal);
  const json = await r.json();
  return json.data ?? json;
}
export async function stream(
  id: string,
  body: unknown,
  signal: AbortSignal,
  emit: (c: Chunk) => void,
) {
  const r = await request("threads/" + id, body, "POST", signal);
  const reader = r.body!.pipeThrough(new TextDecoderStream()).getReader();
  const seen = new Set<string>();
  let buf = "",
    done = false;
  while (true) {
    const part = await reader.read();
    if (part.done) break;
    buf += part.value;
    const frames = buf.split("\n\n");
    buf = frames.pop()!;
    for (const frame of frames) {
      const [key, , line] = frame.split("\n");
      if (!line || seen.has(key)) continue;
      seen.add(key);
      const chunk = JSON.parse(line.slice(6)) as Chunk;
      emit(chunk);
      if (chunk.type === "complete") done = true;
    }
  }
  if (!done) throw new Error("Stream interrupted. Restoring conversation…");
}
