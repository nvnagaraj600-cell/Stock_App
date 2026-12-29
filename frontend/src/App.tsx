import { useEffect, useMemo, useState } from "react";
import { getDashboard } from "./api/client";
import type { Stock } from "./types";

const signalClass: Record<Stock["combined_signal"], string> = {
  BUY: "text-emerald-700 bg-emerald-50",
  SELL: "text-red-700 bg-red-50",
  HOLD: "text-slate-700 bg-slate-100",
};

export default function App() {
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [summary, setSummary] = useState<Record<string, number | string | null>>({});
  const [filter, setFilter] = useState("ALL");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<Stock | null>(null);
  const [history, setHistory] = useState<Array<{signal: string; reasons: Record<string, string>; created_at: string}>>([]);

  useEffect(() => {
    getDashboard()
      .then((data) => { setStocks(data.stocks); setSummary(data.summary); })
      .catch((err) => setError(err.message));
  }, []);

  const visible = useMemo(() => stocks
    .filter((stock) => filter === "ALL" || stock.combined_signal === filter)
    .filter((stock) => stock.symbol.toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => (b.market_cap_cr ?? 0) - (a.market_cap_cr ?? 0)),
  [stocks, filter, search]);

  const openStock = async (stock: Stock) => {
    setSelected(stock);
    try {
      const response = await fetch(`/api/signals/${encodeURIComponent(stock.symbol)}`);
      if (!response.ok) throw new Error("Unable to load signal history");
      setHistory(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load signal history");
    }
  };

  return (
    <main className="min-h-screen bg-slate-50 p-6 text-slate-900">
      <header className="mb-6 flex items-center justify-between">
        <div><p className="text-sm text-slate-500">Stock intelligence</p><h1 className="text-2xl font-bold">Signal Dashboard</h1></div>
        <span className="rounded-full bg-white px-3 py-2 text-xs shadow">Delayed / EOD data</span>
      </header>
      {error && <div className="mb-4 rounded border border-red-200 bg-red-50 p-3 text-red-700" role="alert">{error}</div>}
      <section className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {[
          ["Monitored", summary.total_stocks], ["BUY", summary.buy],
          ["SELL", summary.sell], ["HOLD", summary.hold],
          ["Last sync", summary.last_sync ? new Date(String(summary.last_sync)).toLocaleString() : "Never"],
        ].map(([label, value]) => (
          <div key={String(label)} className="rounded-xl bg-white p-4 shadow-sm">
            <p className="text-sm text-slate-500">{label}</p><p className="mt-2 text-xl font-semibold">{String(value ?? 0)}</p>
          </div>
        ))}
      </section>
      <section className="rounded-xl bg-white shadow-sm">
        <div className="flex flex-wrap gap-3 border-b p-4">
          <input aria-label="Search stocks" className="rounded border px-3 py-2" placeholder="Search symbol"
            value={search} onChange={(event) => setSearch(event.target.value)} />
          {["ALL", "BUY", "SELL", "HOLD"].map((item) => (
            <button key={item} className={`rounded px-3 py-2 ${filter === item ? "bg-slate-900 text-white" : "bg-slate-100"}`}
              onClick={() => setFilter(item)}>{item}</button>
          ))}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500">
              <tr>{["Symbol", "CMP", "Difference", "Market Cap (Cr)", "Yearly", "Monthly", "Anniv. High", "Anniv. Low", "Combined"].map((header) =>
                <th key={header} className="px-4 py-3">{header}</th>)}</tr>
            </thead>
            <tbody>
              {visible.map((stock) => (
                <tr key={stock.id} className="border-t cursor-pointer hover:bg-slate-50" onClick={() => openStock(stock)}>
                  <td className="px-4 py-3 font-semibold">{stock.symbol}</td>
                  <td className="px-4 py-3">{stock.cmp ?? "-"}</td>
                  <td className="px-4 py-3">{stock.difference ?? "-"}</td>
                  <td className="px-4 py-3">{stock.market_cap_cr ?? "-"}</td>
                  <td className="px-4 py-3">{stock.yearly_swing ?? "-"}</td>
                  <td className="px-4 py-3">{stock.monthly_swing ?? "-"}</td>
                  <td className="px-4 py-3">{stock.anniversary_high ?? "-"}</td>
                  <td className="px-4 py-3">{stock.anniversary_low ?? "-"}</td>
                  <td className="px-4 py-3"><span className={`rounded-full px-3 py-1 font-semibold ${signalClass[stock.combined_signal]}`}>{stock.combined_signal}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
          {!visible.length && <p className="p-8 text-center text-slate-500">No stocks match this view.</p>}
        </div>
      </section>
      {selected && (
        <aside className="fixed right-0 top-0 h-full w-full max-w-md overflow-y-auto bg-white p-6 shadow-2xl" aria-label="Stock details">
          <button className="float-right rounded bg-slate-100 px-3 py-1" onClick={() => setSelected(null)}>Close</button>
          <p className="text-sm text-slate-500">Stock details</p>
          <h2 className="mt-1 text-2xl font-bold">{selected.symbol}</h2>
          <div className="mt-5 grid grid-cols-2 gap-3 text-sm">
            <div className="rounded bg-slate-50 p-3"><span className="text-slate-500">CMP</span><p className="font-semibold">{selected.cmp ?? "-"}</p></div>
            <div className="rounded bg-slate-50 p-3"><span className="text-slate-500">Difference</span><p className="font-semibold">{selected.difference ?? "-"}</p></div>
            <div className="rounded bg-slate-50 p-3"><span className="text-slate-500">Monthly Open</span><p className="font-semibold">{selected.monthly_open ?? "-"}</p></div>
            <div className="rounded bg-slate-50 p-3"><span className="text-slate-500">Yearly Open</span><p className="font-semibold">{selected.yearly_open ?? "-"}</p></div>
          </div>
          <h3 className="mt-6 font-semibold">Combined signal: {selected.combined_signal}</h3>
          <ul className="mt-3 space-y-2 text-sm">
            {["yearly_swing", "monthly_swing", "anniversary_high", "anniversary_low"].map((key) => (
              <li key={key} className="flex justify-between rounded border p-2"><span>{key.replace(/_/g, " ")}</span><strong>{String(selected[key as keyof Stock] ?? "-")}</strong></li>
            ))}
          </ul>
          <h3 className="mt-6 font-semibold">Signal history</h3>
          <ul className="mt-3 space-y-2">
            {history.map((item, index) => (
              <li key={index} className="rounded border p-3 text-sm">
                <strong>{item.signal}</strong><span className="float-right text-slate-500">{new Date(item.created_at).toLocaleString()}</span>
              </li>
            ))}
            {!history.length && <li className="text-sm text-slate-500">No history available.</li>}
          </ul>
        </aside>
      )}
    </main>
  );
}
