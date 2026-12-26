import { test, expect, Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { randomUUID } from "node:crypto";
const password = randomUUID();
const capture = async (page: Page, name: string) => {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: "../docs/screens/" + name + ".png",
    animations: "disabled",
    fullPage: true,
  });
  expect(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
  ).toBeTruthy();
};
const btn = (p: Page, name: string) =>
  p.getByRole("button", { name, exact: true });
async function register(p: Page, mobile = false) {
  await p.goto("/");
  await expect(btn(p, "Sign in")).toBeVisible();
  await capture(
    p,
    mobile
      ? "mobile-landing"
      : p.viewportSize()?.width === 920
        ? "tablet-landing"
        : "landing",
  );
  await btn(p, "New here? Create an account").click();
  const email = randomUUID() + "@example.org";
  await p.getByLabel("Email").fill(email);
  await p.getByLabel("Password").fill(password);
  await p.getByLabel("Allergies").fill("peanut");
  await btn(p, "Create account").click();
  await expect(p.getByLabel("Message Genie")).toBeVisible();
  await expect(btn(p, "Browse menus ↗")).toBeVisible();
  await capture(
    p,
    mobile
      ? "mobile-workspace"
      : p.viewportSize()?.width === 920
        ? "tablet-workspace"
        : "workspace",
  );
  return email;
}
async function requireOpenDishes(p: Page) {
  const available = await p.evaluate(async () => {
    const response = await fetch("/api/search_restaurants", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ limit: 40 }),
    });
    if (!response.ok)
      throw new Error(`Open-menu check failed (${response.status})`);
    const payload: unknown = await response.json();
    const isRecord = (value: unknown): value is Record<string, unknown> =>
      value !== null && typeof value === "object" && !Array.isArray(value);
    const data =
      isRecord(payload) && "data" in payload ? payload.data : payload;
    if (!isRecord(data) || !Array.isArray(data.items))
      throw new Error("Open-menu check returned an invalid response");
    return data.items.length > 0;
  });
  test.skip(!available, "No open dishes are available for this profile.");
}
async function ask(p: Page, text: string) {
  const input = p.getByLabel("Message Genie");
  await input.fill(text);
  const result = p.waitForResponse(
    (r) => r.url().includes("/api/threads/") && r.request().method() === "POST",
    { timeout: 30000 },
  );
  await input.press("Enter");
  const response = await result;
  expect(response.status()).toBe(200);
  const stream = await response.text();
  expect(stream).not.toContain("confirmation_id");
  expect(stream).toContain("event: complete");
  await expect(p.locator(".feed")).toHaveAttribute("aria-busy", "false");
  return stream;
}
test("food discovery, approval, restoration and cancellation", async ({
  page: p,
}) => {
  const email = await register(p);
  const violations = await new AxeBuilder({ page: p })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  console.log(
    "Accessibility",
    JSON.stringify(
      violations.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
    ),
  );
  expect
    .soft(
      violations.violations.filter(
        (v) => v.impact === "serious" || v.impact === "critical",
      ),
    )
    .toHaveLength(0);
  await btn(p, "Preferences").click();
  await p.getByLabel("Usual budget").fill("600");
  await btn(p, "Save preferences").click();
  await expect(p.getByRole("dialog")).not.toBeVisible();
  await btn(p, "Sign out").click();
  await p.getByLabel("Email").fill(email);
  await p.getByLabel("Password").fill(password);
  await btn(p, "Sign in").click();
  await expect(p.getByLabel("Message Genie")).toBeVisible();
  await p.reload();
  await expect(p.getByLabel("Message Genie")).toBeVisible();
  await requireOpenDishes(p);
  const discovery = await ask(
    p,
    "Spicy vegetarian food under ₹300, no peanuts, within 30 minutes",
  );
  expect(discovery).toContain("event: recommendations");
  await capture(p, "recommendations");
  await p.locator(".dish .add").first().click();
  await expect(btn(p, "Confirm order")).toBeVisible();
  await ask(p, "Okay, but make it two");
  await expect(p.locator(".answer").last()).toContainText("limit");

  p.once("dialog", (d) => d.accept());
  await btn(p, "Reset temporary limits").click();
  await expect(btn(p, "Reset temporary limits")).not.toBeVisible();
  await ask(p, "make it two");
  await expect(btn(p, "Confirm order")).toBeVisible();
  await ask(p, "actually, just one");
  await expect(btn(p, "Confirm order")).toBeVisible();
  await capture(p, "checkout");
  await btn(p, "Confirm order").click();
  await expect(p.locator(".answer").last()).toContainText("PLACED");
  await expect(p.getByText("Live simulated status")).toBeVisible();
  await ask(p, "Where is my food?");
  await ask(p, "Cancel that order");
  await expect(p.locator(".answer").last()).toContainText("CANCELLED");
  await btn(p, "Orders").click();
  await expect(p.locator(".preview").first()).toContainText("CANCELLED");
});
test("mobile menu, version guard, second approval and order", async ({
  page: p,
}) => {
  await p.setViewportSize({ width: 390, height: 844 });
  await register(p, true);
  await btn(p, "Navigation").click();
  await btn(p, "Explore").click();
  await requireOpenDishes(p);
  await p.getByLabel("Dish", { exact: true }).fill("Dosa");
  await btn(p, "Search").click();
  await p.locator(".dish .add").first().click();
  await expect(btn(p, "Confirm order")).toBeVisible();
  await capture(p, "mobile-preview");
  await p.evaluate(() =>
    fetch("/api/constraints", {
      method: "PUT",
      body: "{}",
      headers: { "Content-Type": "application/json" },
    }),
  );
  expect(await ask(p, "yes")).toContain("CART_CHANGED");
  await ask(p, "clear cart");
  await ask(p, "add D0001 x6");
  await btn(p, "Confirm & review high value").click();
  await p
    .getByRole("button", { name: /Approve & place/ })
    .scrollIntoViewIfNeeded();
  await capture(p, "mobile-approval");
  await p.getByLabel("Re-enter password", { exact: false }).fill(password);
  await p.getByRole("button", { name: /Approve & place/ }).click();
  await expect(p.locator(".answer").last()).toContainText("PLACED");
  await capture(p, "mobile-tracking");
});
test("real provider trace and empty results at tablet width", async ({
  page: p,
}) => {
  test.skip(process.env.GENIE_NO_MODEL === "1", "Requires a configured model");
  await p.setViewportSize({ width: 920, height: 850 });
  await register(p);
  await requireOpenDishes(p);
  const r = await ask(p, "Show me South Indian food under 300");
  expect(r).toContain('"status": "tool_call"');
  expect(r).toContain("event: recommendations");
  expect(r).not.toContain("event: error");
  await p.locator(".trace").last().click();
  await capture(p, "tablet");
  await ask(p, "Find food under ₹1");
  await expect(p.locator(".answer").last()).toContainText("No matching dishes");
});

test("unavailable group meal requires an explicit substitution", async ({
  page: p,
}) => {
  await register(p);
  await btn(p, "Preferences").click();
  await p.locator('select[name="city"]').selectOption("Pune");
  await p.getByLabel("Allergies").fill("");
  let releaseCart!: () => void;
  const held = new Promise<void>((resolve) => {
    releaseCart = resolve;
  });
  await p.route("**/api/view_cart", async (route) => {
    await held;
    await route.continue();
  });
  const refreshed = p.waitForRequest("**/api/view_cart");
  await btn(p, "Save preferences").click();
  await refreshed;
  try {
    await expect(p.getByRole("dialog")).toBeVisible();
    await expect(
      p.getByRole("button", { name: "Please wait…" }),
    ).toBeDisabled();
  } finally {
    releaseCart();
  }
  await expect(p.getByRole("dialog")).not.toBeVisible();
  await requireOpenDishes(p);
  const events = await ask(p, "Order ten paneer biryanis for the office");
  expect(events).toContain("event: alternative");
  expect(events).not.toContain("event: preview");
  expect(events).not.toContain("event: order_placed");
  await expect(p.locator(".answer").last()).toContainText(
    "Your items are unchanged",
  );
  await capture(p, "alternative");
  await p.locator(".answer .add").last().click();
  await expect(p.locator(".answer").last()).toContainText("10 ×");
  await expect(p.locator(".answer").last()).toContainText("Place this order?");
  await ask(p, "no");
  expect(await ask(p, "yes")).toContain("NO_APPROVAL");
});

test("Hinglish limits, quantity and heat", async ({ page: p }) => {
  await register(p);
  await requireOpenDishes(p);
  const response = await ask(
    p,
    "300 ke andar kuch spicy veg mangwa do, peanut nahi hona chahiye.",
  );
  expect(response).toContain("event: recommendations");
  await expect(p.locator(".limits")).toContainText("₹300 max");
  await expect(p.locator(".limits")).toContainText("Avoid peanut");
  p.once("dialog", (d) => d.accept());
  await btn(p, "Reset temporary limits").click();
  await expect(btn(p, "Reset temporary limits")).not.toBeVisible();
  await ask(p, "add D0001");
  await ask(p, "Do kar do.");
  await expect(p.locator(".answer").last()).toContainText("₹686");
  await ask(p, "Thoda kam spicy chahiye.");
  await expect(p.locator(".answer").last()).toContainText("2 ×");
  await capture(p, "hinglish");
});

test("320px keyboard navigation, network failure and session privacy", async ({
  page: p,
}) => {
  await p.setViewportSize({ width: 320, height: 720 });
  await p.goto("/");
  await btn(p, "Sign in").waitFor();
  await p.getByLabel("Email").fill(randomUUID() + "@example.org");
  await p.getByLabel("Password").fill(password);
  await p.route(
    "**/api/login",
    (route) => route.fulfill({ status: 502, body: "" }),
    { times: 1 },
  );
  await btn(p, "Sign in").click();
  await expect(p.locator("form").getByRole("alert")).toContainText(
    "unable to connect",
  );
  await expect(btn(p, "Sign in")).toBeEnabled();
  await p.reload();
  await btn(p, "New here? Create an account").click();
  await p.getByLabel("Email").fill(randomUUID() + "@example.org");
  await p.getByLabel("Password").fill(password);
  const pending = p.waitForResponse((r) => r.url().endsWith("/api/signup"));
  await btn(p, "Create account").click();
  expect(await (await pending).json()).toEqual({ ok: true });
  await expect(p.getByLabel("Message Genie")).toBeVisible();
  expect(await p.evaluate(() => document.cookie)).not.toContain("twiggy");
  const nav = btn(p, "Navigation");
  await nav.focus();
  await p.keyboard.press("Enter");
  const modal = p.getByRole("dialog");
  await expect(modal).toBeVisible();
  expect(
    await modal.evaluate((el) => el.contains(document.activeElement)),
  ).toBeTruthy();
  await p.keyboard.press("Escape");
  await expect(nav).toBeFocused();
  await expect(btn(p, "Browse menus ↗")).toBeVisible();
  await capture(p, "narrow");
  await requireOpenDishes(p);
  await ask(p, "add D0001");
  await p.getByRole("button", { name: /View cart/ }).click();
  await expect(modal).toBeVisible();
  await capture(p, "narrow-cart");
  await modal.getByRole("button", { name: /Increase Mysore/ }).click();
  await expect(p.locator(".answer").last()).toContainText("₹686");
  console.log(
    "Navigation metrics",
    await p.evaluate(() => {
      const n = performance.getEntriesByType(
        "navigation",
      )[0] as PerformanceNavigationTiming;
      return {
        domMs: Math.round(n.domContentLoadedEventEnd),
        transferred: performance
          .getEntriesByType("resource")
          .reduce(
            (total, r) => total + (r as PerformanceResourceTiming).transferSize,
            0,
          ),
      };
    }),
  );
});
