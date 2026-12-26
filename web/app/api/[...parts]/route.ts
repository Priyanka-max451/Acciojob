import { NextRequest, NextResponse } from "next/server";
const approved =
  /^(signup|login|logout|profile|address|constraints|search_restaurants|get_menu|order_history|cancel_order|track_order|view_cart|threads(\/[a-f0-9-]{36}(\/status\/[a-f0-9-]{36})?)?)$/;
async function route(req: NextRequest) {
  const path = req.nextUrl.pathname.slice(5),
    origin = req.headers.get("origin");
  if (
    !approved.test(path) ||
    (req.method !== "GET" &&
      (!origin || new URL(origin).host !== req.headers.get("host")))
  )
    return new Response(null, { status: 403 });
  const token = req.cookies.get("twiggy")?.value;
  if (Number(req.headers.get("content-length")) > 65536)
    return new Response(null, { status: 413 });
  const body = req.method === "GET" ? undefined : await req.text();
  if (body && body.length > 65536) return new Response(null, { status: 413 });
  const response = await fetch(
    (process.env.COMMERCE_ORIGIN || "http://127.0.0.1:8000") + "/api/" + path,
    {
      method: req.method,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { authorization: "Bearer " + token } : {}),
        ...(req.headers.has("last-event-id")
          ? { "last-event-id": req.headers.get("last-event-id")! }
          : {}),
      },
      body,
      redirect: "error",
      cache: "no-store",
      signal: req.signal,
    },
  ).catch(() => new Response(null, { status: req.signal.aborted ? 499 : 502 }));
  if (response.ok && (path === "signup" || path === "login")) {
    const data = await response.json();
    const out = NextResponse.json({ ok: true });
    out.cookies.set("twiggy", data.token, {
      httpOnly: true,
      secure: req.nextUrl.protocol === "https:",
      sameSite: "strict",
      path: "/",
      maxAge: 86400,
    });
    return out;
  }
  const out = new NextResponse(response.body, {
    status: response.status,
    headers: {
      "Content-Type":
        response.headers.get("content-type") || "application/json",
      "Cache-Control": "no-store",
      "X-Accel-Buffering": "no",
    },
  });
  if (path === "logout" || (response.status === 401 && path === "profile"))
    out.cookies.delete("twiggy");
  return out;
}
export { route as GET, route as POST, route as PUT, route as DELETE };
