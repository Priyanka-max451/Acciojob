import { useState } from "react";
import { ArrowRight, Leaf, MapPin, Sparkles } from "lucide-react";
import { api, Profile } from "./client";

export function Brand() {
  return (
    <div className="brand">
      <svg width="39" height="39" viewBox="0 0 44 44" fill="none" aria-hidden>
        <rect x="1" y="1" width="42" height="42" rx="15" fill="#174c3b" />
        <path d="M9 22h26c-2 16-24 16-26 0" fill="#fff2d2" />
        <path
          d="M22 22c0-7 4-11 10-11-1 6-4 9-10 9m-2 1c-6-1-8-4-9-10 6 0 9 4 9 10"
          fill="#fbb052"
        />
        <path
          d="M24 6l1.5 3L29 10l-3.5 1.5L24 15l-1.5-3.5L19 10l3.5-1z"
          fill="#fff"
        />
      </svg>
      Twiggy<span>Genie</span>
    </div>
  );
}

export const cities = [
  "Bengaluru",
  "Chennai",
  "Delhi",
  "Hyderabad",
  "Mumbai",
  "Pune",
];
export const diets = ["veg", "jain", "eggetarian", "nonveg"];
export function Account({
  profile,
  done,
}: {
  profile?: Profile;
  done: (p: Profile) => void | Promise<void>;
}) {
  const [mode, setMode] = useState(profile ? "profile" : "login"),
    [error, fail] = useState(""),
    [busy, set] = useState(false),
    [located, locate] = useState(!!profile?.address);
  const signup = mode === "signup";
  return (
    <form
      className="account"
      onSubmit={async (e) => {
        e.preventDefault();
        const f = new FormData(e.currentTarget),
          v = (k: string) => String(f.get(k) || "").trim();
        const prefs = {
          city: v("city"),
          diet: v("diet"),
          budget: Number(v("budget")),
          allergens: v("allergens")
            .split(",")
            .map((x) => x.trim())
            .filter(Boolean),
        };
        set(true);
        fail("");
        try {
          if (profile) await api("profile", prefs, "PUT");
          else
            await api(mode, {
              email: v("email"),
              password: f.get("password"),
              ...(signup ? { profile: prefs } : {}),
            });
          if (located)
            await api(
              "address",
              {
                label: v("label"),
                lat: Number(v("lat")),
                lng: Number(v("lng")),
              },
              "PUT",
            );
          else if (profile?.address) await api("address", undefined, "DELETE");
          await done(await api<Profile>("profile"));
        } catch (e) {
          fail(e instanceof Error ? e.message : "Could not save your details");
        } finally {
          set(false);
        }
      }}
    >
      {!profile && (
        <>
          <h2>{signup ? "Create your account" : "Welcome back"}</h2>
          <label>
            Email
            <input
              required
              type="email"
              name="email"
              autoComplete="email"
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <input
              required
              type="password"
              name="password"
              minLength={12}
              maxLength={128}
              autoComplete={signup ? "new-password" : "current-password"}
              placeholder="At least 12 characters"
            />
          </label>
        </>
      )}
      {mode !== "login" && (
        <>
          <div className="pair">
            <label>
              City
              <select name="city" defaultValue={profile?.city}>
                {cities.map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <label>
              Diet
              <select name="diet" defaultValue={profile?.diet}>
                {diets.map((x) => (
                  <option value={x} key={x}>
                    {x === "veg"
                      ? "Vegetarian"
                      : x === "nonveg"
                        ? "Non-veg"
                        : x}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label>
            Usual budget (₹) · preference
            <input
              type="number"
              name="budget"
              required
              min={0}
              max={99999999}
              defaultValue={profile?.budget ?? 400}
            />
          </label>
          <label>
            Allergies · always excluded
            <input
              name="allergens"
              placeholder="peanut, dairy"
              defaultValue={profile?.allergens.join(", ")}
            />
          </label>
          <small>
            Separate with commas. Unknown allergens block matches. Cross-contact
            cannot be ruled out.
          </small>
          <label className="check">
            <input
              type="checkbox"
              checked={located}
              onChange={(e) => locate(e.target.checked)}
            />
            Use a specific delivery address
          </label>
          {located ? (
            <>
              <label>
                Address
                <input
                  name="label"
                  required
                  defaultValue={profile?.address?.label}
                />
              </label>
              <div className="pair">
                {["lat", "lng"].map((k) => (
                  <label key={k}>
                    {k === "lat" ? "Latitude" : "Longitude"}
                    <input
                      name={k}
                      required
                      type="number"
                      step="any"
                      min={k === "lat" ? -90 : -180}
                      max={k === "lat" ? 90 : 180}
                      defaultValue={
                        k === "lat"
                          ? profile?.address?.lat
                          : profile?.address?.lng
                      }
                    />
                  </label>
                ))}
              </div>
            </>
          ) : (
            <small>Delivery estimates use the city’s restaurant centre.</small>
          )}
        </>
      )}
      {error && (
        <p className="warning" role="alert">
          {error}
        </p>
      )}
      <button disabled={busy} className="primary">
        {busy
          ? "Please wait…"
          : profile
            ? "Save preferences"
            : signup
              ? "Create account"
              : "Sign in"}
        <ArrowRight size={18} />
      </button>
      {!profile && (
        <button
          type="button"
          className="switch"
          onClick={() => {
            setMode(signup ? "login" : "signup");
            locate(false);
            fail("");
          }}
        >
          {signup ? "Already a member? Sign in" : "New here? Create an account"}
        </button>
      )}
    </form>
  );
}
export function Landing({ done }: { done: (p: Profile) => void }) {
  return (
    <main className="landing">
      <div className="intro">
        <Brand />
        <div className="greeting">
          <p className="eyebrow">
            <Sparkles size={16} /> Your personal food assistant
          </p>
          <h1>
            Good food,
            <br />
            <em>just ask.</em>
          </h1>
          <p>
            Tell Genie what you’re craving. Find dishes that fit your taste,
            time and budget.
          </p>
        </div>
        <Account done={done} />
        <small className="tagline">
          <MapPin size={15} /> Six cities <span>·</span> <Leaf size={15} />{" "}
          Diet-aware suggestions
        </small>
      </div>
      <div className="photo">
        <img
          alt="Illustrative spread of curries and Indian breads"
          src="/plate0.jpg"
        />
        <div className="caption">
          <Sparkles size={24} />
          <p>“Something spicy, vegetarian and under ₹300, please.”</p>
          <small>Try asking Genie</small>
        </div>
        <small className="credit">Illustrative photography</small>
      </div>
    </main>
  );
}
