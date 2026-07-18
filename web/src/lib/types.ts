export interface OHLCPoint {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface MarketDataResult {
  symbol: string;
  current_price: number;
  day_change_percent: number;
  fifty_two_week_high: number;
  fifty_two_week_low: number;
  volume: number;
  market_cap: number;
  history: OHLCPoint[];
}

export interface QuarterlyResult {
  quarter: string;
  revenue: number;
  net_profit: number;
  opm_percent: number;
}

export interface FundamentalsResult {
  symbol: string;
  pe: number;
  pb: number;
  roe: number;
  roce: number;
  debt_to_equity: number;
  current_ratio: number;
  dividend_yield: number;
  sales_growth_yoy: number;
  sales_growth_3yr: number;
  profit_growth_yoy: number;
  profit_growth_3yr: number;
  promoter_holding: number;
  quarterly_results: QuarterlyResult[];
}

export interface RsiResult {
  value: number;
  signal: string;
}

export interface MacdResult {
  macd: number;
  signal: number;
  histogram: number;
  signal_label: string;
}

export interface SmaResult {
  sma_50: number;
  sma_200: number;
  signal_label: string;
}

export interface BollingerBandsResult {
  lower: number;
  middle: number;
  upper: number;
  signal_label: string;
}

export interface TechnicalResult {
  symbol: string;
  close_price: number;
  rsi: RsiResult;
  macd: MacdResult;
  sma: SmaResult;
  bollinger_bands: BollingerBandsResult;
}

export interface ArticleInfo {
  headline: string;
  source: string;
  summary: string;
  url: string;
}

export interface NewsResult {
  symbol: string;
  articles: ArticleInfo[];
  overall_sentiment: string;
  reasoning: string;
}

export interface FundamentalsTableEntry {
  metric: string;
  value: string;
}

export interface SynthesisResult {
  executive_summary: string;
  fundamentals_table: FundamentalsTableEntry[];
  technical_read: string;
  news_sentiment_summary: string;
  points_to_note: string[];
}

export interface ResolveResponse {
  resolved_ticker: string | null;
  disambiguation_candidates: string[] | null;
}

export interface SearchCitation {
  source: string;
  text: string;
}

export interface AskFilingsResult {
  symbol: string;
  question: string;
  answer: string;
  citations: SearchCitation[];
}
