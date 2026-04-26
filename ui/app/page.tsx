"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";

type FeatureDefs = Record<string, { dtype: string; owner: string }>;

type OnlineResp = {
  features: Record<string, (number | null)[]>;
  freshness_sec: Record<string, number>;
  stale_count: Record<string, number>;
  latency_ms: number;
};

type Parity = {
  parity_rate?: number;
  checked?: number;
  stale_count?: number;
  mean_freshness_sec?: number;
};

const DEFAULT_FEATURES = [
  "avg_purchase_30d",
  "login_streak",
  "support_tickets",
  "tier_score",
  "risk_flag",
];

export default function Home() {
  const [defs, setDefs] = useState<FeatureDefs | null>(null);
  const [online, setOnline] = useState<OnlineResp | null>(null);
  const [parity, setParity] = useState<Parity | null>(null);
  const [entityIds, setEntityIds] = useState("1,2,3,4,5");

  useEffect(() => {
    fetch(`${API}/features`).then((r) => r.json()).then(setDefs).catch(() => {});
  }, []);

  async function lookupOnline() {
    const url = `${API}/online_features?entity_ids=${entityIds}&feature_set=${DEFAULT_FEATURES.join(
      ","
    )}`;
    const r = await fetch(url);
    setOnline(await r.json());
  }

  async function loadParity() {
    const r = await fetch(`${API}/parity`);
    setParity(await r.json());
  }

  return (
    <main className="min-h-screen p-8 max-w-4xl mx-auto">
      <h1 className="text-3xl font-bold">Feature Store Cockpit</h1>
      <p className="opacity-70 mb-6">
        Browse feature definitions, look up online values, audit online/offline parity.
      </p>

      <section className="rounded-2xl border p-4 bg-white mb-6">
        <div className="text-xs uppercase opacity-60 mb-2">Feature browser</div>
        {defs ? (
          <table className="w-full text-sm">
            <thead className="text-left opacity-60">
              <tr>
                <th>name</th>
                <th>dtype</th>
                <th>owner</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(defs).map(([name, d]) => (
                <tr key={name} className="border-t">
                  <td className="py-1"><code>{name}</code></td>
                  <td>{d.dtype}</td>
                  <td>{d.owner}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-sm opacity-60">Start the API to load features.</p>
        )}
      </section>

      <section className="rounded-2xl border p-4 bg-white mb-6">
        <div className="text-xs uppercase opacity-60 mb-2">Online lookup</div>
        <div className="flex gap-2 items-center">
          <input
            value={entityIds}
            onChange={(e) => setEntityIds(e.target.value)}
            className="border rounded px-2 py-1 text-sm w-64"
            placeholder="entity_ids (comma-separated)"
          />
          <button
            onClick={lookupOnline}
            className="rounded-xl px-3 py-1.5 bg-black text-white text-sm"
          >
            Lookup
          </button>
        </div>
        {online && (
          <div className="mt-4 text-sm">
            <div className="opacity-60">latency: {online.latency_ms} ms</div>
            <div className="grid grid-cols-2 gap-2 mt-3">
              {Object.entries(online.freshness_sec).map(([name, fresh]) => {
                const stale = (online.stale_count?.[name] ?? 0) > 0;
                return (
                  <div key={name} className="border rounded p-2">
                    <div className="font-medium"><code>{name}</code></div>
                    <div className="text-xs opacity-70">
                      freshness:{" "}
                      <span className={stale ? "text-amber-600" : "text-green-600"}>
                        {Math.round(fresh)} s {stale ? "(STALE)" : ""}
                      </span>
                    </div>
                    <div className="text-xs mt-1">
                      values:{" "}
                      {(online.features[name] || [])
                        .map((v) => (v === null ? "—" : v.toFixed(2)))
                        .join(", ")}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </section>

      <section className="rounded-2xl border p-4 bg-white">
        <div className="text-xs uppercase opacity-60 mb-2">Online/offline parity</div>
        <button
          onClick={loadParity}
          className="rounded-xl px-3 py-1.5 border text-sm"
        >
          Run parity check
        </button>
        {parity && (
          <div className="mt-4 grid grid-cols-3 gap-3 text-sm">
            <Stat
              label="Parity rate"
              value={`${((parity.parity_rate ?? 0) * 100).toFixed(2)}%`}
              tone={(parity.parity_rate ?? 0) >= 0.99 ? "ok" : "warn"}
            />
            <Stat
              label="Checked rows"
              value={String(parity.checked ?? 0)}
            />
            <Stat
              label="Stale features"
              value={String(parity.stale_count ?? 0)}
              tone={(parity.stale_count ?? 0) === 0 ? "ok" : "warn"}
            />
          </div>
        )}
      </section>
    </main>
  );
}

function Stat({
  label,
  value,
  tone = "ok",
}: {
  label: string;
  value: string;
  tone?: "ok" | "warn";
}) {
  return (
    <div className="rounded-xl border p-3">
      <div className="text-xs uppercase tracking-wide opacity-60">{label}</div>
      <div
        className={
          "text-xl font-semibold mt-1 " +
          (tone === "warn" ? "text-amber-600" : "")
        }
      >
        {value}
      </div>
    </div>
  );
}
