import { useEffect, useState } from "react";
import {
  ShoppingBag,
  Plus,
  Minus,
  Trash2,
  Clock,
  Star,
  CheckCircle,
  ArrowRight,
} from "lucide-react";
import { Dish, Cart, Order, api, money } from "./client";
import { diets } from "./account";
export type Send = (message: string, password?: string) => void;
export function DishCard({
  dish: d,
  send,
  menu,
  count = 1,
}: {
  dish: Dish;
  send: Send;
  menu?: (id: string) => void;
  count?: number;
}) {
  return (
    <article className="dish">
      <div className="spread">
        <small className="green">
          {d.jain_friendly ? "Jain · " : ""}
          {d.veg_type}
        </small>
        <span className="rating">
          <Star size={13} fill="currentColor" />
          {d.dish_rating}
        </span>
      </div>
      <h3>{d.name}</h3>
      {menu ? (
        <button className="link" onClick={() => menu(d.restaurant_id)}>
          {d.restaurant_name} ↗
        </button>
      ) : (
        <small>{d.restaurant_name}</small>
      )}
      <div className="pair info">
        <span>
          <Clock size={14} /> {d.eta} min
        </span>
        <span>Spice {d.spice_level}/5</span>
      </div>
      <details>
        <summary>Diet & allergens</summary>
        <p>
          {d.cuisine} · {d.is_open ? "Open" : "Closed"} · {d.open_hours} IST
        </p>
        <p>Restaurant ★ {d.rating}</p>Listed allergens ·{" "}
        {d.allergens.join(", ") || "none"}
        <p>Cross-contact possible.</p>
      </details>
      <div className="spread">
        <strong>{money(d.price)}</strong>
        <button
          className="add"
          disabled={!d.is_open || !d.available}
          onClick={() => send("Add " + d.dish_id + " x" + count)}
        >
          <Plus size={15} />
          Add{count > 1 ? " × " + count : ""}
        </button>
      </div>
    </article>
  );
}

export function Basket({
  cart: c,
  send,
  reset,
}: {
  cart: Cart;
  send: Send;
  reset: () => void;
}) {
  const l = c.constraints;
  return (
    <div className="basket">
      <div className="spread">
        <h2>Your cart</h2>
        <ShoppingBag size={20} />
      </div>
      {c.items.length ? (
        <>
          <strong>{c.items[0].restaurant_name}</strong>
          {c.items.map((d) => (
            <div key={d.dish_id} className="line">
              <div className="spread">
                <b>{d.name}</b>
                {money(d.quantity * d.price)}
              </div>
              <div className="spread">
                <div className="step">
                  <button
                    aria-label={"Decrease " + d.name}
                    onClick={() =>
                      send("Set " + d.dish_id + " x" + (d.quantity - 1))
                    }
                  >
                    <Minus size={15} />
                  </button>
                  {d.quantity}
                  <button
                    aria-label={"Increase " + d.name}
                    onClick={() =>
                      send("Set " + d.dish_id + " x" + (d.quantity + 1))
                    }
                  >
                    <Plus size={15} />
                  </button>
                </div>
                <button
                  aria-label={"Remove " + d.name}
                  onClick={() => send("Set " + d.dish_id + " x0")}
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
          <p className="spread">
            Subtotal <span>{money(c.total)}</span>
          </p>
          <p className="spread">
            Charges <span>{money(c.fees)}</span>
          </p>
          <h3 className="spread">
            Total <span>{money(c.total)}</span>
          </h3>
          <p className="inline">
            <Clock size={15} />
            {c.eta} min ·{" "}
            {c.items[0].estimated_location
              ? "City estimate"
              : "Address estimate"}
          </p>
          {c.above_default && (
            <p className="warning">Above your usual budget</p>
          )}
          {c.issues.length > 0 ? (
            <p className="warning">
              {c.issues.join(", ")}{" "}
              <button className="link" onClick={() => send("Clear cart")}>
                Clear cart
              </button>
            </p>
          ) : (
            <p className="green inline">
              <CheckCircle size={16} />
              Meets your profile restrictions
            </p>
          )}
          <button
            className="primary"
            onClick={() => send("Review cart")}
            disabled={!!c.issues.length}
          >
            Review order <ArrowRight size={17} />
          </button>
        </>
      ) : (
        <div className="empty">
          <ShoppingBag size={38} strokeWidth={1.4} />
          <h3>Nothing in here yet</h3>
          <p>Choose a dish in chat or browse the menu to start an order.</p>
          {c.issues.length > 0 && (
            <button onClick={() => send("Clear cart")}>
              Clear unavailable items
            </button>
          )}
        </div>
      )}
      {Object.keys(l).length > 0 && (
        <div className="limits">
          <strong>Order limits</strong>
          <p>
            {[
              l.diet,
              l.max_total != null && money(l.max_total) + " max",
              l.max_eta && l.max_eta + " min",
              l.allergens?.length ? "Avoid " + l.allergens.join(", ") : "",
              l.min_spice || l.max_spice !== 5
                ? "Spice " + (l.min_spice ?? 0) + "–" + (l.max_spice ?? 5)
                : "",
            ]
              .filter(Boolean)
              .join(" · ") || "Profile only"}
          </p>
          <button className="link" onClick={reset}>
            Reset temporary limits
          </button>
        </div>
      )}
      <small>Simulated delivery · No payment taken</small>
    </div>
  );
}

export function Preview({
  cart,
  high,
  send,
  active,
}: {
  cart: Cart;
  high: boolean;
  send: Send;
  active: boolean;
}) {
  return (
    <article className="preview">
      <h3>{high ? "Extra approval required" : "Order review"}</h3>
      <p>{cart.items[0]?.restaurant_name}</p>
      {cart.items.map((d) => (
        <div key={d.dish_id} className="line">
          <div className="spread">
            <b>
              {d.quantity} × {d.name}
            </b>
            <strong>{money(d.quantity * d.price)}</strong>
          </div>
          <small>
            {d.veg_type} {d.jain_friendly ? "· Jain" : ""} · Listed allergens{" "}
            {d.allergens.join(", ") || "none"}
          </small>
        </div>
      ))}
      <div className="spread">
        <b>Total {money(cart.total)}</b>
        <span>
          {cart.eta} min · {money(cart.fees)} fees
        </span>
      </div>
      <small>Cross-contact is possible. Simulated fulfilment.</small>
      {active &&
        (high ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send(
                "Approve high value",
                String(new FormData(e.currentTarget).get("password")),
              );
              e.currentTarget.reset();
            }}
          >
            <label>
              Re-enter password for this order over ₹2,000
              <input
                type="password"
                name="password"
                required
                autoComplete="current-password"
              />
            </label>
            <button className="primary">
              Approve & place · {money(cart.total)}
            </button>
          </form>
        ) : (
          <button className="primary" onClick={() => send("Yes, place it")}>
            {cart.high_value ? "Confirm & review high value" : "Confirm order"}
          </button>
        ))}
      {active && (
        <button className="switch" onClick={() => send("No")}>
          No, keep my cart
        </button>
      )}
    </article>
  );
}

export function Tracking({
  order,
  send,
  actions = false,
  refresh,
}: {
  order: Order;
  send: Send;
  actions?: boolean;
  refresh?: () => void;
}) {
  const [error, set] = useState(""),
    [confirm, ask] = useState(false);
  return (
    <article className="preview">
      <div className="spread">
        <strong>{order.status.replaceAll("_", " ")}</strong>
        <b>{money(order.total)}</b>
      </div>
      <small>
        Simulated · {new Date(order.created_at).toLocaleString()} · #
        {order.order_id.slice(0, 6)}
      </small>
      {order.items.map((d) => (
        <p key={d.dish_id}>
          {d.quantity} × {d.name} · {money(d.price * d.quantity)}
        </p>
      ))}
      <ol>
        {order.events.map((e) => (
          <li key={e.state}>
            {e.state.replaceAll("_", " ")} ·{" "}
            {new Date(e.at).toLocaleTimeString()}
          </li>
        ))}
      </ol>
      {!["DELIVERED", "CANCELLED"].includes(order.status) && (
        <p>
          Estimated arrival{" "}
          {new Date(
            Date.parse(order.created_at) + 60000 * order.eta,
          ).toLocaleTimeString()}
        </p>
      )}
      {actions && (
        <div className="spread">
          <button
            className="add"
            onClick={() => send("Reorder " + order.order_id)}
          >
            Reorder
          </button>
          {["ACCEPTED", "PLACED"].includes(order.status) && (
            <button
              className="link"
              onClick={async () => {
                if (!confirm) return ask(true);
                try {
                  await api("cancel_order", { order_id: order.order_id });
                  refresh?.();
                } catch {
                  set("Cancellation unavailable. Check the latest status.");
                }
              }}
            >
              {confirm ? "Confirm cancellation" : "Cancel order"}
            </button>
          )}
        </div>
      )}
      {error && <p role="alert">{error}</p>}
    </article>
  );
}

export function Browse({ send, cart }: { send: Send; cart: Cart }) {
  const [filters, change] = useState<Record<string, string | number>>({}),
    [offset, page] = useState(0),
    [data, set] = useState<{ items: Dish[]; matches: number }>(),
    [error, fail] = useState(false);
  useEffect(() => {
    let ctrl = new AbortController();
    set(undefined);
    fail(false);
    api<{ items: Dish[]; matches: number }>(
      filters.restaurant_id ? "get_menu" : "search_restaurants",
      { ...filters, offset, limit: 12 },
      undefined,
      ctrl.signal,
    )
      .then(set)
      .catch(() => {
        if (!ctrl.signal.aborted) fail(true);
      });
    return () => ctrl.abort();
  }, [filters, offset, cart.version]);
  function apply(f: Record<string, string | number>) {
    page(0);
    change(f);
  }
  return (
    <>
      <h2>{filters.restaurant_id ? "Restaurant menu" : "Explore dishes"}</h2>
      {filters.restaurant_id ? (
        <button className="link" onClick={() => apply({})}>
          ← All restaurants
        </button>
      ) : (
        <form
          className="filters"
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            const args: Record<string, string | number> = {};
            f.forEach((v, k) => {
              if (v) args[k] = k === "max_price" ? Number(v) : String(v);
            });
            apply(args);
          }}
        >
          <input name="dish_name" aria-label="Dish" placeholder="Dish" />
          <input
            name="restaurant_name"
            aria-label="Restaurant"
            placeholder="Restaurant"
          />
          <input name="cuisine" aria-label="Cuisine" placeholder="Cuisine" />
          <input
            type="number"
            name="max_price"
            aria-label="Max price"
            placeholder="Max ₹"
            min={0}
          />
          <select name="diet" aria-label="Diet">
            <option value="">My diet</option>
            {diets.map((d) => (
              <option key={d}>{d}</option>
            ))}
          </select>
          <button className="primary">Search</button>
        </form>
      )}
      {error ? (
        <p role="alert">Unable to retrieve the menu.</p>
      ) : !data ? (
        <div className="skeleton" />
      ) : !data.matches ? (
        <p>
          No available matches. Try another search or check your current order
          limits.
        </p>
      ) : (
        <>
          <p>
            {data.matches} matching dishes · Select a restaurant name for its
            menu.
          </p>
          <div className="gridfood">
            {data.items.map((d) => (
              <DishCard
                key={d.dish_id}
                dish={d}
                send={send}
                menu={
                  filters.restaurant_id
                    ? undefined
                    : (id) => apply({ restaurant_id: id })
                }
              />
            ))}
          </div>
          <div className="spread">
            <button disabled={!offset} onClick={() => page(offset - 12)}>
              Previous
            </button>
            <button
              disabled={offset + 12 >= data.matches}
              onClick={() => page(offset + 12)}
            >
              Next
            </button>
          </div>
        </>
      )}
    </>
  );
}
