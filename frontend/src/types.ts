export type Stock = {
  id: number;
  symbol: string;
  public_holdings?: string;
  market_cap_cr?: number;
  cmp?: number;
  difference?: number;
  monthly_open?: number;
  yearly_open?: number;
  yearly_swing?: string;
  monthly_swing?: string;
  anniversary_high?: string;
  anniversary_low?: string;
  lot_size?: number;
  amount?: number;
  combined_signal: "BUY" | "SELL" | "HOLD";
  source_timestamp?: string;
};
