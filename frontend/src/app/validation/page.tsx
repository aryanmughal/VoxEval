"use client"; // Research validation laboratory: blinded human review, judge agreement, leaderboard and noise tests
import AppHeader from '@/components/layout/AppHeader';
import { useState } from "react";

const API = "/backend-api/api/v1/validation"; // Same-origin proxy to the FastAPI validation router

type QueueItem = {
  item_id: string;
  question: string;
  reference: string | null;
  language: string | null;
  answer: string;
  ratings: Record<string, number>;
  complete: boolean;
};

type Queue = { review_set_id: string; reviewer: string; dimensions: string[]; items: QueueItem[] };

type Scores = Record<string, Record<string, number>>;

async function call<T = unknown>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}/${path}`, init);
  const text = await response.text();
  let data: unknown = text;
  try {
    data = text ? JSON.parse(text) : null; // Structured errors are JSON; anything else is reported by status
  } catch {
    data = text;
  }
  if (!response.ok) {
    throw new Error(typeof data === "object" && data !== null ? JSON.stringify(data) : `HTTP ${response.status}`);
  }
  return data as T;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export default function ValidationPage() {
  const [runId, setRunId] = useState("");
  const [result, setResult] = useState<unknown>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const [reviewersText, setReviewersText] = useState("r1, r2, r3");
  const [raters, setRaters] = useState(2);
  const [maxItems, setMaxItems] = useState(100);
  const [reviewSetId, setReviewSetId] = useState("");
  const [reviewer, setReviewer] = useState("r1");
  const [queue, setQueue] = useState<Queue | null>(null);
  const [scores, setScores] = useState<Scores>({});

  const [file, setFile] = useState<File | null>(null);
  const [reference, setReference] = useState("");
  const [language, setLanguage] = useState("auto");

  async function run<T>(action: () => Promise<T>) {
    setBusy(true); // Prevent duplicate submissions
    setError("");
    setResult(null);
    try {
      setResult(await action());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : String(caught));
    } finally {
      setBusy(false);
    }
  }

  function setScore(itemId: string, dimension: string, value: string) {
    setScores((previous) => {
      const next = { ...previous, [itemId]: { ...previous[itemId] } };
      if (value === "") delete next[itemId][dimension];
      else next[itemId][dimension] = Number(value);
      return next;
    });
  }

  const reviewPath = `review-sets/${encodeURIComponent(reviewSetId.trim())}`;

  return (
    <><AppHeader page="/validation" /><main className="vox-lab mx-auto max-w-5xl space-y-6 p-6 pb-28">
      <h1>Research validation</h1>
      <p>
        Blinded human review, judge agreement, leaderboards and controlled speech noise. Reviewers see answers without
        model names or judge scores until every assignment is complete.
      </p>

      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Completed benchmark run</h2>
        <label className="block">
          Benchmark run ID
          <input className="block w-full border p-2" value={runId} onChange={(e) => setRunId(e.target.value)} />
        </label>
        <div className="flex flex-wrap gap-3">
          <button disabled={busy || !runId.trim()} onClick={() => void run(() => call(`runs/${encodeURIComponent(runId.trim())}/statistics`))}>
            Confidence intervals
          </button>
          <button disabled={busy || !runId.trim()} onClick={() => void run(() => call(`runs/${encodeURIComponent(runId.trim())}/judges`))}>
            Judge agreement
          </button>
          <button disabled={busy} onClick={() => void run(() => call("leaderboard"))}>
            Model leaderboard
          </button>
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Blinded human review</h2>
        <p>
          Create a review set from a completed run. Each answer is assigned to the chosen number of reviewers in a balanced,
          seeded order. Scores use 0 (fails) to 4 (fully meets).
        </p>
        <label className="block">
          Reviewer pseudonyms (comma separated)
          <input className="block w-full border p-2" value={reviewersText} onChange={(e) => setReviewersText(e.target.value)} />
        </label>
        <div className="flex flex-wrap gap-4">
          <label>
            Raters per answer
            <input type="number" min={1} max={5} className="ml-2 w-20 border p-1" value={raters} onChange={(e) => setRaters(Number(e.target.value))} />
          </label>
          <label>
            Maximum answers
            <input type="number" min={1} max={2000} className="ml-2 w-24 border p-1" value={maxItems} onChange={(e) => setMaxItems(Number(e.target.value))} />
          </label>
        </div>
        <button
          disabled={busy || !runId.trim()}
          onClick={() =>
            void run(async () => {
              const created = await call<{ id: string }>(
                "review-sets",
                json({
                  run_id: runId.trim(),
                  reviewers: reviewersText.split(",").map((name) => name.trim()).filter(Boolean),
                  raters_per_item: raters,
                  max_items: maxItems,
                }),
              );
              setReviewSetId(created.id);
              return created;
            })
          }
        >
          Create review set
        </button>

        <div className="flex flex-wrap items-end gap-3">
          <label>
            Review set ID
            <input className="ml-2 w-96 border p-1" value={reviewSetId} onChange={(e) => setReviewSetId(e.target.value)} />
          </label>
          <label>
            Reviewer
            <input className="ml-2 border p-1" value={reviewer} onChange={(e) => setReviewer(e.target.value)} />
          </label>
          <button
            disabled={busy || !reviewSetId.trim() || !reviewer.trim()}
            onClick={() =>
              void run(async () => {
                const loaded = await call<Queue>(`${reviewPath}/queue?reviewer=${encodeURIComponent(reviewer.trim())}`);
                setQueue(loaded);
                setScores(Object.fromEntries(loaded.items.map((item) => [item.item_id, { ...item.ratings }])));
                return loaded;
              })
            }
          >
            Load my queue
          </button>
        </div>

        {queue && (
          <div className="space-y-4">
            {queue.items.map((item, index) => (
              <article key={item.item_id} className="space-y-2 rounded border p-4">
                <h3 className="font-semibold">Answer {index + 1}{item.language ? ` (${item.language})` : ""}</h3>
                <p><strong>Question:</strong> {item.question}</p>
                {item.reference && <p><strong>Reference:</strong> {item.reference}</p>}
                <p className="whitespace-pre-wrap rounded bg-surface-raised p-2"><strong>Answer:</strong> {item.answer}</p>
                <div className="flex flex-wrap gap-4">
                  {queue.dimensions.map((dimension) => (
                    <label key={dimension}>
                      {dimension}
                      <select
                        aria-label={`Score ${dimension} for answer ${index + 1}`}
                        className="ml-2 border p-1"
                        value={scores[item.item_id]?.[dimension] ?? ""}
                        onChange={(e) => setScore(item.item_id, dimension, e.target.value)}
                      >
                        <option value="">—</option>
                        {[0, 1, 2, 3, 4].map((value) => (
                          <option key={value} value={value}>{value}</option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>
              </article>
            ))}
            <button
              disabled={busy}
              onClick={() =>
                void run(() => {
                  const ratings = Object.entries(scores).flatMap(([itemId, dims]) =>
                    Object.entries(dims).map(([dimension, score]) => ({ item_id: itemId, dimension, score })),
                  );
                  return call(`${reviewPath}/ratings`, json({ reviewer: reviewer.trim(), ratings }));
                })
              }
            >
              Submit my ratings
            </button>
          </div>
        )}

        <div className="flex flex-wrap gap-3">
          <button disabled={busy || !reviewSetId.trim()} onClick={() => void run(() => call(`${reviewPath}/agreement`))}>
            Progress, agreement and LLM comparison
          </button>
          <a className="underline" href={`${API}/${reviewPath}/ratings.csv`}>Download human ratings (CSV)</a>
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Noise robustness</h2>
        <p>Mono PCM16 WAV, maximum 30 seconds and 5 MiB. Clean, 20, 10 and 0 dB nominal SNR.</p>
        <input aria-label="Audio file" type="file" accept=".wav" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <label className="block">
          Reference transcript
          <textarea className="block w-full border p-2" value={reference} onChange={(e) => setReference(e.target.value)} />
        </label>
        <label>
          Language{" "}
          <select value={language} onChange={(e) => setLanguage(e.target.value)}>
            {["auto", "en", "hi", "ur", "mr"].map((code) => (
              <option key={code}>{code}</option>
            ))}
          </select>
        </label>
        <button
          disabled={busy || !file || !reference.trim()}
          onClick={() => {
            if (!file) return;
            const form = new FormData();
            form.append("file", file);
            form.append("reference", reference);
            form.append("language", language);
            void run(() => call("noise", { method: "POST", body: form }));
          }}
        >
          Run noise experiment
        </button>
      </section>

      {busy && <p role="status">Processing…</p>}
      {error && <p role="alert" className="text-danger">{error}</p>}
      {result !== null && (
        <>
          <button
            onClick={() => {
              const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], { type: "application/json" }));
              const anchor = document.createElement("a");
              anchor.href = url;
              anchor.download = "validation-report.json";
              anchor.click();
              URL.revokeObjectURL(url);
            }}
          >
            Download JSON
          </button>
          <pre className="overflow-auto whitespace-pre-wrap rounded border p-4">{JSON.stringify(result, null, 2)}</pre>
        </>
      )}
    </main></>
  );
}
