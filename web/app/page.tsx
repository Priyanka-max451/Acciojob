"use client";
import { useState, useEffect, useRef, useCallback } from "react";
import {
  Plus,
  Menu,
  MapPin,
  ShoppingBag,
  ArrowUp,
  Compass,
  MessageCircle,
  Clock,
  SlidersHorizontal,
  LogOut,
  X,
  Sparkles,
  ChevronRight,
  Square,
} from "lucide-react";
import {
  Profile,
  Cart,
  Dish,
  Chunk,
  api,
  stream,
  Thread,
  Order,
  History,
  Message,
  money,
} from "./client";
import { Account, Brand, Landing } from "./account";
import { Basket, Tracking, DishCard, Browse, Preview, Send } from "./food";

function LiveOrder({
  thread,
  order,
  send,
}: {
  thread: string;
  order: Order;
  send: Send;
}) {
  const [now, update] = useState(order);
  const [label, status] = useState("Connecting to order updates…");
  useEffect(() => {
    const source = new EventSource(
      "/api/threads/" + thread + "/status/" + order.order_id,
    );
    source.onopen = () => status("Live simulated status");
    source.onerror = () =>
      status(
        source.readyState === EventSource.CLOSED
          ? "Refresh to restore tracking"
          : "Reconnecting…",
      );
    source.addEventListener("status_changed", (event) => {
      const next: Order = JSON.parse(event.data);
      if (next.order_id !== order.order_id) return;
      update(next);
      if (["CANCELLED", "DELIVERED"].includes(next.status)) {
        status("Final simulated status");
        source.close();
      }
    });
    return () => source.close();
  }, [thread, order.order_id]);
  return (
    <div aria-live="polite">
      <small>{label}</small>
      <Tracking order={now} send={send} />
    </div>
  );
}

function Reply({
  thread,
  message,
  active,
  send,
  cart,
}: {
  thread: string;
  message: Message;
  active: boolean;
  send: Send;
  cart: Cart;
}) {
  if (message.role === "user") return <p className="bubble">{message.body}</p>;
  const events = message.payload?.events || [];
  const calls = events.filter((e) => "name" in e);
  const results = calls.filter((e) => e.type === "tool_result");
  const provider = events.find((e) => e.type === "provider");
  return (
    <div className="answer">
      <b className="inline green">
        <Sparkles size={17} />
        Genie
      </b>
      {calls.length > 0 && (
        <details className="trace">
          <summary>
            {results.length} {results.length === 1 ? "tool call" : "tool calls"}{" "}
            {calls.length % 2 ? " · working…" : ""}
          </summary>
          {calls.map((e, i) =>
            (e.type === "tool_start" && calls[i + 1]?.name !== e.name) ||
            e.type === "tool_result" ? (
              <p key={i}>
                {e.name} · {e.code || "pending"}{" "}
                {e.ms != null ? e.ms + " ms" : ""}
                <br />
                {[
                  ...Object.entries(e.inputs),
                  ...Object.entries(e.summary || {}),
                ]
                  .map(([k, v]) => k + " " + v)
                  .join(" · ")}
              </p>
            ) : null,
          )}
          {provider?.type === "provider" && (
            <p>
              {provider.model || "No provider"} · {provider.status} ·{" "}
              {provider.tokens ?? "Unknown"} tokens · {provider.ms ?? "Unknown"}{" "}
              ms
            </p>
          )}
        </details>
      )}
      {provider?.type === "provider" && provider.status !== "tool_call" && (
        <small>
          Model unavailable or invalid response · using keyword search
        </small>
      )}
      <p>{message.body}</p>
      {events.map((e, i) =>
        e.type === "recommendations" || e.type === "alternative" ? (
          <div className="gridfood" key={i}>
            {e.items.map((d) => (
              <DishCard key={d.dish_id} dish={d} send={send} count={e.count} />
            ))}
          </div>
        ) : e.type === "preview" || e.type === "high_value_required" ? (
          <Preview
            key={i}
            cart={e.cart}
            high={e.type === "high_value_required"}
            send={send}
            active={active && e.cart.version === cart.version}
          />
        ) : e.type === "status_changed" ? (
          active && !["CANCELLED", "DELIVERED"].includes(e.order.status) ? (
            <LiveOrder
              key={e.order.order_id}
              thread={thread}
              order={e.order}
              send={send}
            />
          ) : (
            <Tracking key={i} order={e.order} send={send} />
          )
        ) : e.type === "error" ? (
          <small className="warning" key={i}>
            {e.code}
          </small>
        ) : null,
      )}
    </div>
  );
}

function Workspace({
  profile,
  change,
  exit,
}: {
  profile: Profile;
  change: (p: Profile) => void;
  exit: () => void;
}) {
  const [section, go] = useState("Chat"),
    [drawer, show] = useState(""),
    [threads, list] = useState<Thread[]>([]),
    [id, select] = useState(""),
    [rev, revision] = useState(0),
    [messages, display] = useState<Message[]>([]),
    [busy, lock] = useState(false),
    [cart, setCart] = useState<Cart>(),
    [orders, setOrders] = useState<Order[]>([]),
    [error, warn] = useState(""),
    [suggestions, suggest] = useState<string[]>([]),
    [draft, type] = useState("");
  const dialog = useRef<HTMLDialogElement>(null),
    feed = useRef<HTMLDivElement>(null),
    run = useRef<AbortController | null>(null),
    active = useRef(""),
    pending = useRef(false);
  function problem(e: unknown) {
    if (e instanceof Error && e.name !== "AbortError") warn(e.message);
  }
  const refresh = useCallback(async () => {
    const [c, t] = await Promise.all([
      api<Cart>("view_cart", {}),
      api<Thread[]>("threads"),
    ]);
    setCart((old) => (!old || old.version <= c.version ? c : old));
    list(t);
  }, []);
  const load = useCallback(
    async (cid: string) => {
      active.current = cid;
      select(cid);
      if (!cid) {
        display([]);
        revision(0);
        return;
      }
      const h = await api<History>("threads/" + cid);
      if (active.current !== cid) return;
      display(h.messages);
      revision(h.revision);
      if (h.busy) {
        lock(true);
        setTimeout(() => {
          if (active.current === cid) load(cid).catch(problem);
        }, 1400);
      } else {
        await refresh();
        lock(false);
      }
    },
    [refresh],
  );
  useEffect(() => {
    let live = true;
    refresh()
      .then(async () => {
        const t = await api<Thread[]>("threads");
        if (live && t.length) await load(t[0].id);
      })
      .catch(problem);
    api<{ items: Dish[] }>("search_restaurants", { limit: 40 })
      .then((r) =>
        suggest([...new Set(r.items.map((d) => d.cuisine))].slice(0, 3)),
      )
      .catch(problem);
    const timer = setInterval(() => {
      if (!document.hidden && !pending.current) refresh().catch(problem);
    }, 15000);
    return () => {
      live = false;
      active.current = "";
      run.current?.abort();
      clearInterval(timer);
    };
  }, [load, refresh]);
  const ordersNow = useCallback(
    () =>
      api<{ orders: Order[] }>("order_history", { limit: 40 })
        .then((r) => setOrders(r.orders))
        .catch(problem),
    [],
  );
  useEffect(() => {
    if (section === "Orders") {
      ordersNow();
      const t = setInterval(ordersNow, 10000);
      return () => clearInterval(t);
    }
  }, [section, ordersNow]);
  useEffect(() => {
    if (drawer) dialog.current?.showModal();
    else dialog.current?.close();
  }, [drawer]);
  useEffect(() => {
    if (section === "Chat" && feed.current)
      feed.current.scrollTop = feed.current.scrollHeight;
  }, [messages, section, busy]);
  function route(tab: string) {
    go(tab);
    show("");
    warn("");
    feed.current?.scrollTo(0, 0);
  }
  async function send(message: string, password?: string) {
    if (busy || pending.current || !cart || !message.trim()) return;
    route("Chat");
    type("");
    lock(true);
    pending.current = true;
    let cid = id;
    const ctrl = new AbortController();
    run.current = ctrl;
    try {
      if (!cid) {
        cid = (await api<{ id: string }>("threads", {})).id;
        select(cid);
        active.current = cid;
      }
      const base = [...messages, { role: "user", body: message }],
        events: Chunk[] = [];
      let answer = "";
      display(base);
      await stream(
        cid,
        { message, password, revision: rev, cart_version: cart.version },
        ctrl.signal,
        (e) => {
          events.push(e);
          if (e.type === "text_delta") answer += e.text;
          if (e.type === "cart_updated") setCart(e.cart);
          if (e.type === "complete") revision(e.revision);
          display([
            ...base,
            {
              role: "assistant",
              body: answer,
              payload: { events: [...events] },
            },
          ]);
        },
      );
    } catch (e) {
      problem(e);
    } finally {
      if (cid && active.current === cid)
        await load(cid).catch((e) => {
          lock(false);
          problem(e);
        });
      else lock(false);
      pending.current = false;
    }
  }
  function newChat(cid = "") {
    route("Chat");
    type("");
    load(cid).catch(problem);
  }
  const nav = (
    <nav>
      <Brand />
      <button className="primary" onClick={() => newChat()} disabled={busy}>
        <Plus size={18} />
        New chat
      </button>
      {[
        ["Chat", MessageCircle],
        ["Explore", Compass],
        ["Orders", Clock],
      ].map(([label, Icon]) => (
        <button
          key={String(label)}
          className={section === label ? "current" : ""}
          onClick={() => route(String(label))}
        >
          <Icon size={19} />
          {String(label)}
        </button>
      ))}
      <h4>Recent chats</h4>
      <div className="threads">
        {threads.map((t) => (
          <button
            key={t.id}
            disabled={busy}
            className={id === t.id ? "selected" : ""}
            onClick={() => newChat(t.id)}
          >
            {t.title}
          </button>
        ))}
        {!threads.length && <small>Start a chat to save it here.</small>}
      </div>
      <button onClick={() => show("Preferences")}>
        <SlidersHorizontal size={18} />
        Preferences
      </button>
      <button
        onClick={async () => {
          try {
            await api("logout", {});
            exit();
          } catch (e) {
            problem(e);
          }
        }}
      >
        <LogOut size={18} />
        Sign out
      </button>
    </nav>
  );
  const basket = cart ? (
    <Basket
      cart={cart}
      send={send}
      reset={async () => {
        if (
          confirm(
            "Remove this order’s temporary limits? Your profile restrictions stay active.",
          )
        ) {
          try {
            await api("constraints", {}, "PUT");
            await refresh();
          } catch (e) {
            problem(e);
          }
        }
      }}
    />
  ) : (
    <div className="skeleton" />
  );
  return (
    <main className="workspace">
      <aside className="rail">{nav}</aside>
      <div className="centre">
        <header>
          <button
            className="mobile"
            aria-label="Navigation"
            onClick={() => show("Navigation")}
          >
            <Menu />
          </button>
          <b>{section === "Chat" ? "Genie" : section}</b>
          <button className="location" onClick={() => show("Preferences")}>
            <MapPin size={17} />
            {profile.city} · {profile.diet}
          </button>
          <button
            className="mobile"
            aria-label="Cart"
            onClick={() => show("Cart")}
          >
            <ShoppingBag size={20} />
            {cart?.items.length || 0}
          </button>
        </header>
        {error && (
          <div className="warning spread" role="alert">
            {error}
            <button aria-label="Dismiss" onClick={() => warn("")}>
              <X size={17} />
            </button>
          </div>
        )}
        <div ref={feed} className="feed" aria-busy={busy}>
          <div className="content">
            {!cart ? (
              <div className="skeleton" />
            ) : section === "Explore" ? (
              <Browse cart={cart} send={send} />
            ) : section === "Orders" ? (
              <>
                <h2>Orders</h2>
                <p>Simulated delivery · Updates every 10 seconds</p>
                {!orders.length && <p>No orders yet.</p>}
                {orders.map((o) => (
                  <Tracking
                    key={o.order_id}
                    order={o}
                    actions
                    send={send}
                    refresh={ordersNow}
                  />
                ))}
              </>
            ) : !messages.length ? (
              <div className="welcome">
                <p className="eyebrow">
                  <Sparkles size={17} /> Meet Genie
                </p>
                <h1>
                  What are you
                  <br />
                  <em>craving today?</em>
                </h1>
                <p>Try a cuisine, share a budget or tell me what to avoid.</p>
                <div className="tiles">
                  {suggestions.map((c) => (
                    <button
                      key={c}
                      onClick={() => send("Show me " + c + " food")}
                    >
                      <img
                        src={
                          "/plate" +
                          (c === "Desserts"
                            ? 5
                            : c === "Chinese"
                              ? 4
                              : c === "Healthy"
                                ? 1
                                : c === "Street Food"
                                  ? 3
                                  : 0) +
                          ".jpg"
                        }
                        alt=""
                      />
                      <span>
                        {c}
                        <ChevronRight size={16} />
                      </span>
                    </button>
                  ))}
                </div>
                {suggestions.length > 0 && (
                  <small>
                    Illustrative images · Suggestions from open menus
                  </small>
                )}
                <div className="chips">
                  <button onClick={() => send("Something spicy under ₹300")}>
                    Spicy under ₹300
                  </button>
                  <button onClick={() => send("Food within 30 minutes")}>
                    Ready in 30 min
                  </button>
                  <button onClick={() => route("Explore")}>
                    Browse menus ↗
                  </button>
                </div>
              </div>
            ) : (
              <div aria-live="polite">
                {messages.map((m, i) => (
                  <Reply
                    thread={id}
                    key={i}
                    message={m}
                    cart={cart}
                    send={send}
                    active={i === messages.length - 1 && !busy}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
        {section === "Chat" && (
          <footer>
            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault();
                send(draft);
              }}
            >
              <textarea
                aria-label="Message Genie"
                disabled={!cart || busy}
                placeholder="Ask Genie about food…"
                rows={1}
                value={draft}
                maxLength={1200}
                onChange={(e) => type(e.target.value)}
                onKeyDown={(e) => {
                  if (
                    e.key === "Enter" &&
                    !e.shiftKey &&
                    !e.nativeEvent.isComposing
                  ) {
                    e.preventDefault();
                    send(draft);
                  }
                }}
              />
              {busy ? (
                <button
                  type="button"
                  aria-label="Stop streaming"
                  onClick={() => {
                    run.current?.abort();
                    warn(
                      "Stopped listening. Accepted actions may finish. Restoring state…",
                    );
                  }}
                >
                  <Square size={16} />
                </button>
              ) : (
                <button disabled={!draft.trim() || !cart} aria-label="Send">
                  <ArrowUp size={22} />
                </button>
              )}
            </form>
            <small>Allergen lists can’t guarantee against cross-contact.</small>
          </footer>
        )}
        {cart && cart.items.length > 0 && (
          <button className="mobile summary" onClick={() => show("Cart")}>
            View cart · {money(cart.total)}
          </button>
        )}
      </div>
      <aside className="side">{basket}</aside>
      <dialog
        ref={dialog}
        onCancel={() => show("")}
        aria-label={drawer || "Options"}
      >
        <div className="spread">
          <h2>{drawer}</h2>
          <button aria-label="Close" onClick={() => show("")}>
            <X />
          </button>
        </div>
        {drawer === "Navigation" ? (
          nav
        ) : drawer === "Cart" ? (
          basket
        ) : drawer === "Preferences" ? (
          <Account
            profile={profile}
            done={async (p) => {
              // Saving preferences invalidates the old cart and pending quote.
              await refresh();
              change(p);
              show("");
            }}
          />
        ) : null}
      </dialog>
    </main>
  );
}
export default function Page() {
  const [profile, set] = useState<Profile | null>(),
    [offline, fail] = useState(false);
  useEffect(() => {
    api<Profile>("profile")
      .then(set)
      .catch((e) => {
        if (e.message !== "unauthorized") fail(true);
        set(null);
      });
    const expire = () => set(null);
    window.addEventListener("expired", expire);
    return () => window.removeEventListener("expired", expire);
  }, []);
  if (offline)
    return (
      <main className="p-12">
        <h2>Can’t reach Twiggy.</h2>
        <button className="primary" onClick={() => location.reload()}>
          Reconnect
        </button>
      </main>
    );
  return profile === undefined ? (
    <div className="skeleton" />
  ) : profile ? (
    <Workspace profile={profile} change={set} exit={() => set(null)} />
  ) : (
    <Landing done={set} />
  );
}
