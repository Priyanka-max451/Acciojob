"use client";
export default function ErrorView({ reset }: { reset: () => void }) {
  return (
    <main className="p-10">
      <h1>Something went wrong.</h1>
      <button className="primary" onClick={reset}>
        Reload workspace
      </button>
    </main>
  );
}
