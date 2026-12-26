CREATE TABLE users (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), email text UNIQUE, password_hash text,
 created_at timestamptz NOT NULL DEFAULT now(),
 CHECK ((email IS NULL) = (password_hash IS NULL))
);
CREATE TABLE sessions (
 digest text PRIMARY KEY, uid uuid NOT NULL REFERENCES users, expires timestamptz NOT NULL
);
CREATE TABLE profiles (
 uid uuid PRIMARY KEY REFERENCES users, city text NOT NULL,
 diet text NOT NULL CHECK (diet IN ('veg','jain','eggetarian','nonveg')),
 budget numeric(12,2) NOT NULL CHECK(budget>=0)
);
CREATE TABLE user_allergens(uid uuid REFERENCES users, allergen text, PRIMARY KEY(uid,allergen));
CREATE TABLE addresses (
 uid uuid PRIMARY KEY REFERENCES users, label text NOT NULL,
 lat double precision NOT NULL CHECK(abs(lat)<=90), lon double precision NOT NULL CHECK(abs(lon)<=180)
);
CREATE TABLE restaurants (
 id text PRIMARY KEY, name text NOT NULL, city text NOT NULL, cuisines text[] NOT NULL,
 rating numeric NOT NULL CHECK(rating BETWEEN 0 AND 5),
 lat double precision CHECK(abs(lat)<=90), lon double precision CHECK(abs(lon)<=180),
 opens time NOT NULL, closes time NOT NULL, available boolean NOT NULL, source jsonb NOT NULL
);
CREATE INDEX restaurant_city ON restaurants(city);
CREATE TABLE dishes (
 id text PRIMARY KEY, rid text NOT NULL REFERENCES restaurants, name text NOT NULL,
 price numeric(12,2) NOT NULL CHECK(price>0), diet text NOT NULL, jain boolean NOT NULL,
 spice text NOT NULL, prep int NOT NULL CHECK(prep>=0), available boolean NOT NULL,
 allergens_known boolean NOT NULL, source jsonb NOT NULL
);
CREATE INDEX menu ON dishes(rid);
CREATE TABLE dish_allergens(did text REFERENCES dishes, allergen text, PRIMARY KEY(did,allergen));
CREATE TABLE carts (
 uid uuid PRIMARY KEY REFERENCES users, version bigint NOT NULL DEFAULT 0,
 constraints jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE cart_items(uid uuid REFERENCES carts, did text REFERENCES dishes, qty int NOT NULL CHECK(qty BETWEEN 1 AND 99), PRIMARY KEY(uid,did));
CREATE TABLE confirmations (
 digest text PRIMARY KEY, uid uuid NOT NULL REFERENCES carts, version bigint NOT NULL,
 snapshot jsonb NOT NULL, expires timestamptz NOT NULL, approved timestamptz, used timestamptz,
 UNIQUE(uid,digest)
);
CREATE TABLE orders (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), uid uuid NOT NULL REFERENCES users,
 digest text UNIQUE NOT NULL, FOREIGN KEY(uid,digest) REFERENCES confirmations(uid,digest),
 total numeric(12,2) NOT NULL CHECK(total>0), eta int NOT NULL CHECK(eta>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX history ON orders(uid,created_at DESC);
CREATE TABLE order_items (
 oid uuid REFERENCES orders, did text REFERENCES dishes, name text NOT NULL,
 price numeric(12,2) NOT NULL CHECK(price>0), qty int NOT NULL CHECK(qty BETWEEN 1 AND 99), PRIMARY KEY(oid,did)
);
CREATE TABLE order_events(oid uuid REFERENCES orders, state text, at timestamptz NOT NULL, PRIMARY KEY(oid,state));
CREATE TABLE conversations(id uuid PRIMARY KEY DEFAULT gen_random_uuid(), uid uuid NOT NULL REFERENCES users);
CREATE TABLE messages(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, conversation uuid NOT NULL REFERENCES conversations, role text NOT NULL, body text NOT NULL, created_at timestamptz DEFAULT now());
CREATE TABLE executions(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, uid uuid NOT NULL REFERENCES users, operation text NOT NULL, created_at timestamptz DEFAULT now());
