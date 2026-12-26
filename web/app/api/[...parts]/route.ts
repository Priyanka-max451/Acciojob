import { NextRequest, NextResponse } from "next/server";
const approved =
  /^(signup|login|logout|profile|address|constraints|search_restaurants|get_menu|order_history|cancel_order|track_order|view_cart|threads(\/[a-f0-9-]{36}(\/status\/[a-f0-9-]{36})?)?)$/;
async function route(req: NextRequest) {
  const path = req.nextUrl.pathname.slice(5),
    origin = req.headers.get("origin");
  const external =
    process.env.WEB_ORIGIN ||
    req.nextUrl.protocol + "//" + req.headers.get("host");
  if (!approved.test(path) || (req.method !== "GET" && origin !== external))
    return new Response(null, { status: 403 });
  const token = req.cookies.get("twiggy")?.value;
  if (!token && path === "profile" && req.method === "GET")
    return NextResponse.json(
      { ok: false, code: "UNAUTHORIZED", data: {} },
      { status: 401, headers: { "Cache-Control": "no-store" } },
    );
  if (Number(req.headers.get("content-length")) > 65536)
    return new Response(null, { status: 413 });
  let body: string | undefined;
  if (req.body && req.method !== "GET") {
    const reader = req.body.getReader();
    const decoder = new TextDecoder();
    let size = 0;
    body = "";
    for (;;) {
      const chunk = await reader.read();
      if (chunk.done) break;
      size += chunk.value.byteLength;
      if (size > 65536) {
        await reader.cancel();
        return new Response(null, { status: 413 });
      }
      body += decoder.decode(chunk.value, { stream: true });
    }
    body += decoder.decode();
  }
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
      ...(req.method !== "GET" ? { body } : {}),
      redirect: "error",
      cache: "no-store",
      signal: req.signal,
    },
  ).catch(() => new Response(null, { status: req.signal.aborted ? 499 : 502 }));
  if (response.ok && (path === "signup" || path === "login")) {
    const data = await response.json();
    const out = NextResponse.json(
      { ok: true },
      { headers: { "Cache-Control": "no-store" } },
    );
    out.cookies.set("twiggy", data.token, {
      httpOnly: true,
      secure: external.startsWith("https://"),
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
