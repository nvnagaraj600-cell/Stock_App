import type { Stock } from "../types";

export async function getDashboard() {
  const [summaryRes, stocksRes] = await Promise.all([
    fetch("/api/dashboard/summary"),
    fetch("/api/stocks"),
  ]);
  if (!summaryRes.ok || !stocksRes.ok) throw new Error("Unable to load dashboard data");
  return {
    summary: await summaryRes.json() as Record<string, number | string | null>,
    stocks: await stocksRes.json() as Stock[],
  };
}
