"use client";

import React, { useState, useEffect } from "react";
import { useParams, useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { streamAnalysis } from "@/lib/api";
import {
  MarketDataResult,
  FundamentalsResult,
  TechnicalResult,
  NewsResult,
  SynthesisResult,
} from "@/lib/types";
import PriceHeader from "@/components/PriceHeader";
import FilingsQA from "@/components/FilingsQA";

// Quiet Line Skeleton loader
function SectionSkeleton({ label }: { label: string }) {
  return (
    <div className="flex flex-col gap-3 py-6 animate-pulse">
      <span className="text-[10px] font-mono uppercase tracking-wider text-text-muted">
        {label} &mdash; LOADING
      </span>
      <div className="h-[1px] bg-hairline relative overflow-hidden">
        <div 
          className="absolute inset-0 bg-accent-dim/30 w-1/3 animate-[shimmer_1.5s_infinite_ease-in-out]" 
          style={{
            animation: "shimmer-anim 1.5s infinite ease-in-out"
          }}
        />
      </div>
      <style>{`
        @keyframes shimmer-anim {
          0% { transform: translateX(-100%); }
          100% { transform: translateX(300%); }
        }
      `}</style>
    </div>
  );
}

export default function AnalyzePage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const router = useRouter();

  const symbol = (params.symbol as string || "").toUpperCase();
  const forceRefresh = searchParams.get("force_refresh") === "true";

  const [marketData, setMarketData] = useState<MarketDataResult | null>(null);
  const [fundamentals, setFundamentals] = useState<FundamentalsResult | null>(null);
  const [technical, setTechnical] = useState<TechnicalResult | null>(null);
  const [news, setNews] = useState<NewsResult | null>(null);
  const [synthesis, setSynthesis] = useState<SynthesisResult | null>(null);

  const [errors, setErrors] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!symbol) return;

    let isSubscribed = true;

    setLoading(true);
    streamAnalysis(
      symbol,
      forceRefresh,
      (eventData) => {
        if (!isSubscribed) return;

        // Check for node errors
        if (eventData.error) {
          setErrors((prev) => [...prev, eventData.error]);
          return;
        }

        // Map graph node updates
        if (eventData.market_data?.market_data) {
          setMarketData(eventData.market_data.market_data);
        }
        if (eventData.fundamentals?.fundamentals) {
          setFundamentals(eventData.fundamentals.fundamentals);
        }
        if (eventData.technical?.technical) {
          setTechnical(eventData.technical.technical);
        }
        if (eventData.news?.news) {
          setNews(eventData.news.news);
        }
        if (eventData.synthesis?.synthesis) {
          setSynthesis(eventData.synthesis.synthesis);
        }
      },
      (err) => {
        if (!isSubscribed) return;
        console.error("SSE Connection Error", err);
        setErrors((prev) => [...prev, err.message || "SSE connection failed."]);
        setLoading(false);
      }
    ).then(() => {
      if (isSubscribed) {
        setLoading(false);
      }
    });

    return () => {
      isSubscribed = false;
    };
  }, [symbol, forceRefresh]);

  const getSentimentColor = (sentiment: string) => {
    const s = sentiment.toLowerCase();
    if (s.includes("bull") || s.includes("positive")) return "text-gain";
    if (s.includes("bear") || s.includes("negative")) return "text-loss";
    return "text-text-muted";
  };

  const getResolverStatus = () => "completed";

  const getMarketDataStatus = () => {
    if (marketData) return "completed";
    if (loading) return "running";
    return "failed";
  };

  const getFundamentalsStatus = () => {
    if (fundamentals) return "completed";
    if (errors.some((e) => e.toLowerCase().includes("fundamental"))) return "failed";
    if (loading) return "running";
    return "failed";
  };

  const getTechnicalStatus = () => {
    if (technical) return "completed";
    if (errors.some((e) => e.toLowerCase().includes("technical"))) return "failed";
    if (marketData && loading) return "running";
    if (loading) return "waiting";
    return "failed";
  };

  const getNewsStatus = () => {
    if (news) return "completed";
    if (errors.some((e) => e.toLowerCase().includes("news"))) return "failed";
    if (loading) return "running";
    return "failed";
  };

  const getSynthesisStatus = () => {
    if (synthesis) return "completed";
    if (errors.some((e) => e.toLowerCase().includes("synthesis"))) return "failed";
    if (marketData && fundamentals && technical && news && loading) return "running";
    if (loading) return "waiting";
    return "failed";
  };

  const steps = [
    { id: "resolver", label: "Ticker Resolve", status: getResolverStatus() },
    { id: "market_data", label: "Market Data", status: getMarketDataStatus() },
    { id: "fundamentals", label: "Fundamentals", status: getFundamentalsStatus() },
    { id: "technical", label: "Technical Trend", status: getTechnicalStatus() },
    { id: "news", label: "News Sentiment", status: getNewsStatus() },
    { id: "synthesis", label: "Report Synthesis", status: getSynthesisStatus() },
  ];

  const getStatusMarker = (status: "waiting" | "running" | "completed" | "failed") => {
    switch (status) {
      case "completed":
        return <span className="text-gain mr-2 select-none">&bull;</span>;
      case "running":
        return <span className="text-accent animate-pulse mr-2 select-none font-bold">&#9654;</span>;
      case "failed":
        return <span className="text-loss mr-2 select-none">&times;</span>;
      case "waiting":
      default:
        return <span className="text-text-muted/40 mr-2 select-none">&deg;</span>;
    }
  };

  const getStatusClass = (status: "waiting" | "running" | "completed" | "failed") => {
    switch (status) {
      case "completed":
        return "text-text-primary";
      case "running":
        return "text-accent font-medium";
      case "failed":
        return "text-loss font-semibold";
      case "waiting":
      default:
        return "text-text-muted/40";
    }
  };

  return (
    <div className="max-w-[1100px] mx-auto px-6 py-20 font-sans text-text-primary">
      {/* Return Navigation */}
      <nav className="mb-12">
        <Link
          href="/search"
          className="text-xs font-mono text-text-muted hover:text-accent transition-colors uppercase tracking-wider"
        >
          &larr; Back to search terminal
        </Link>
      </nav>

      <div className="grid grid-cols-1 lg:grid-cols-[200px_1fr] gap-12 items-start mt-8">
        {/* Left progress panel (desktop) */}
        <aside className="w-[200px] flex flex-col gap-5 sticky top-24 h-fit hidden lg:flex border-r border-hairline/35 pr-6 select-none">
          <span className="text-[10px] font-mono uppercase tracking-widest text-text-muted">
            Execution Stages
          </span>
          <div className="flex flex-col gap-3.5 font-mono text-[10px] uppercase tracking-wider">
            {steps.map((s) => (
              <div key={s.id} className={`flex items-center ${getStatusClass(s.status as any)}`}>
                {getStatusMarker(s.status as any)}
                <span>{s.label}</span>
              </div>
            ))}
          </div>
        </aside>

        {/* Main Content Pane */}
        <div className="flex flex-col max-w-[840px] w-full min-w-0">
          {/* Mobile view of progress stages (stacked) */}
          <div className="lg:hidden mb-8 border border-hairline bg-bg-raised/40 p-4 font-mono text-[9px] uppercase tracking-wider text-text-muted select-none">
            <span className="text-[10px] text-text-primary block mb-2 font-bold">// STAGES PROGRESS:</span>
            <div className="flex flex-wrap gap-x-4 gap-y-1">
              {steps.map((s) => (
                <div key={s.id} className={`flex items-center ${getStatusClass(s.status as any)}`}>
                  {getStatusMarker(s.status as any)}
                  <span>{s.label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Ticker Load State or Masthead */}
          {!marketData ? (
            <div className="py-12">
              <SectionSkeleton label={`RESOLVING TICKER ${symbol}`} />
            </div>
          ) : (
            <div className="animate-fade-slide-in">
              <PriceHeader data={marketData} />
            </div>
          )}

      {/* Errors Panel */}
      {errors.length > 0 && (
        <div className="mt-8 p-4 bg-loss/5 border border-loss/20 text-loss font-mono text-xs flex flex-col gap-1">
          <span className="font-semibold uppercase">SYSTEM_ERRORS:</span>
          {errors.map((err, idx) => (
            <p key={idx}>&bull; {err}</p>
          ))}
        </div>
      )}

      {/* SECTION: FUNDAMENTALS */}
      <div className="hairline-divider" />
      <section className="flex flex-col gap-6">
        <h2 className="text-xs font-mono text-text-muted uppercase tracking-widest">
          01 // Company Fundamentals
        </h2>
        {!fundamentals ? (
          <SectionSkeleton label="Fundamentals Scraper" />
        ) : (
          <div className="animate-fade-slide-in flex flex-col gap-8">
            <table className="w-full text-sm font-sans">
              <tbody>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Price-to-Earnings (P/E)</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.pe.toFixed(2)}</td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Price-to-Book (P/B)</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.pb.toFixed(2)}</td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Return on Equity (ROE)</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.roe.toFixed(2)}%</td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Return on Capital Employed (ROCE)</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.roce.toFixed(2)}%</td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Debt-to-Equity</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.debt_to_equity.toFixed(2)}</td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Current Ratio</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.current_ratio.toFixed(2)}</td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Dividend Yield</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.dividend_yield.toFixed(2)}%</td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Sales Growth (YoY / 3Yr)</td>
                  <td className="font-mono text-right text-text-primary py-2">
                    {fundamentals.sales_growth_yoy.toFixed(2)}% / {fundamentals.sales_growth_3yr.toFixed(2)}%
                  </td>
                </tr>
                <tr className="border-b border-hairline/40 py-2">
                  <td className="text-text-muted py-2">Profit Growth (YoY / 3Yr)</td>
                  <td className="font-mono text-right text-text-primary py-2">
                    {fundamentals.profit_growth_yoy.toFixed(2)}% / {fundamentals.profit_growth_3yr.toFixed(2)}%
                  </td>
                </tr>
                <tr className="py-2">
                  <td className="text-text-muted py-2">Promoter Holding</td>
                  <td className="font-mono text-right text-text-primary py-2">{fundamentals.promoter_holding.toFixed(2)}%</td>
                </tr>
              </tbody>
            </table>

            {/* Quarterly Performance Table */}
            {fundamentals.quarterly_results && fundamentals.quarterly_results.length > 0 && (
              <div className="flex flex-col gap-3 mt-4">
                <h3 className="text-[10px] font-mono text-text-muted uppercase tracking-wider">
                  Latest Quarterly Performance Metrics (INR Crores)
                </h3>
                <div className="overflow-x-auto w-full -mx-4 px-4 md:mx-0 md:px-0">
                  <table className="w-full text-xs font-sans text-left min-w-[500px] md:min-w-0">
                    <thead>
                      <tr className="border-b border-hairline text-text-muted">
                        <th className="font-normal py-2">Quarter</th>
                        <th className="font-normal text-right py-2">Revenue</th>
                        <th className="font-normal text-right py-2">Net Profit</th>
                        <th className="font-normal text-right py-2">OPM %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {fundamentals.quarterly_results.map((q, idx) => (
                        <tr key={idx} className="border-b border-hairline/20 font-mono">
                          <td className="py-2.5 font-sans text-text-primary">{q.quarter}</td>
                          <td className="text-right py-2.5">₹{q.revenue.toLocaleString("en-IN")}</td>
                          <td className="text-right py-2.5">₹{q.net_profit.toLocaleString("en-IN")}</td>
                          <td className="text-right py-2.5">
                            {q.opm_percent >= 0 ? `${q.opm_percent}%` : "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </section>

      {/* SECTION: TECHNICALS */}
      <div className="hairline-divider" />
      <section className="flex flex-col gap-6">
        <h2 className="text-xs font-mono text-text-muted uppercase tracking-widest">
          02 // Technical Trend Analysis
        </h2>
        {!technical ? (
          <SectionSkeleton label="Technical Indicator Engine" />
        ) : (
          <div className="animate-fade-slide-in">
            <div className="overflow-x-auto w-full -mx-4 px-4 md:mx-0 md:px-0">
              <table className="w-full text-sm font-sans min-w-[600px] md:min-w-0">
                <thead>
                  <tr className="border-b border-hairline text-text-muted text-left">
                    <th className="font-normal py-2 text-xs font-mono uppercase">Indicator</th>
                    <th className="font-normal py-2 text-xs font-mono uppercase">Measured Value</th>
                    <th className="font-normal py-2 text-xs font-mono uppercase text-right">Market Signal</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="border-b border-hairline/40 py-3">
                    <td className="py-3 text-text-muted">Relative Strength Index (RSI 14)</td>
                    <td className="font-mono text-text-primary">{technical.rsi.value.toFixed(2)}</td>
                    <td className="text-right font-mono text-xs uppercase font-semibold text-text-primary">
                      {technical.rsi.signal}
                    </td>
                  </tr>
                  <tr className="border-b border-hairline/40 py-3">
                    <td className="py-3 text-text-muted">MACD (12, 26, 9)</td>
                    <td className="font-mono text-text-primary">
                      Hist: {technical.macd.histogram.toFixed(2)}
                    </td>
                    <td className="text-right font-mono text-xs uppercase font-semibold text-text-primary">
                      {technical.macd.signal_label}
                    </td>
                  </tr>
                  <tr className="border-b border-hairline/40 py-3">
                    <td className="py-3 text-text-muted">Moving Averages (50 / 200 SMA)</td>
                    <td className="font-mono text-text-primary">
                      ₹{technical.sma.sma_50.toFixed(1)} / ₹{technical.sma.sma_200.toFixed(1)}
                    </td>
                    <td className="text-right font-mono text-xs uppercase font-semibold text-text-primary">
                      {technical.sma.signal_label}
                    </td>
                  </tr>
                  <tr className="py-3">
                    <td className="py-3 text-text-muted">Bollinger Bands (20, 2)</td>
                    <td className="font-mono text-text-primary">
                      L: ₹{technical.bollinger_bands.lower.toFixed(1)} / U: ₹{technical.bollinger_bands.upper.toFixed(1)}
                    </td>
                    <td className="text-right font-mono text-xs uppercase font-semibold text-text-primary">
                      {technical.bollinger_bands.signal_label}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>

      {/* SECTION: NEWS & SENTIMENT */}
      <div className="hairline-divider" />
      <section className="flex flex-col gap-6">
        <h2 className="text-xs font-mono text-text-muted uppercase tracking-widest">
          03 // News & Sentiment Aggregation
        </h2>
        {!news ? (
          <SectionSkeleton label="News Aggregator & LLM Sentiment Analyzer" />
        ) : (
          <div className="animate-fade-slide-in flex flex-col gap-6">
            {/* Overall Sentiment Header */}
            <div className="flex gap-4 items-baseline pb-4 border-b border-hairline/30">
              <span className="text-[10px] font-mono uppercase text-text-muted">
                AGGREGATED_SENTIMENT:
              </span>
              <span className={`font-mono text-sm uppercase font-semibold ${getSentimentColor(news.overall_sentiment)}`}>
                {news.overall_sentiment}
              </span>
              <p className="text-xs text-text-muted italic flex-1 pl-4 border-l border-hairline/40">
                {news.reasoning}
              </p>
            </div>

            {/* Articles List */}
            <div className="flex flex-col gap-6 mt-2">
              {news.articles && news.articles.length > 0 ? (
                news.articles.map((art, idx) => (
                  <article key={idx} className="flex flex-col gap-1 pb-4 border-b border-hairline/20 last:border-0 last:pb-0">
                    <div className="flex justify-between items-baseline gap-2">
                      <h4 className="font-display font-medium text-base text-text-primary hover:text-accent transition-colors">
                        <a href={art.url} target="_blank" rel="noopener noreferrer">
                          {art.headline}
                        </a>
                      </h4>
                      <span className="font-mono text-[10px] uppercase text-text-muted shrink-0">
                        // {art.source}
                      </span>
                    </div>
                    <p className="font-sans text-xs text-text-muted leading-relaxed">
                      {art.summary}
                    </p>
                  </article>
                ))
              ) : (
                <p className="font-mono text-xs text-text-muted italic">
                  No company-specific India-relevant news fetched in the last 7 days.
                </p>
              )}
            </div>
          </div>
        )}
      </section>

      {/* SECTION: SYNTHESIS REPORT */}
      <div className="hairline-divider" />
      <section className="flex flex-col gap-6">
        <h2 className="text-xs font-mono text-text-muted uppercase tracking-widest">
          04 // Consolidated Research Summary
        </h2>
        {!synthesis ? (
          <SectionSkeleton label="Synthesis Report Agent" />
        ) : (
          <div className="animate-fade-slide-in bg-bg-raised border border-accent-dim/20 p-6 flex flex-col gap-6">
            {/* Executive Summary in serif prose */}
            <div className="flex flex-col gap-2">
              <h3 className="text-xs font-mono text-accent uppercase tracking-wider">
                🎯 Executive Summary
              </h3>
              <p className="font-display text-text-primary text-lg leading-relaxed italic">
                &ldquo;{synthesis.executive_summary}&rdquo;
              </p>
            </div>

            <div className="h-[1px] bg-hairline/50" />

            {/* Highlights and points to note */}
            {synthesis.points_to_note && synthesis.points_to_note.length > 0 && (
              <div className="flex flex-col gap-3">
                <h4 className="text-xs font-mono text-text-muted uppercase tracking-wider">
                  Highlights & Risk Conditions
                </h4>
                <ul className="font-sans text-xs text-text-primary flex flex-col gap-2 list-none pl-0">
                  {synthesis.points_to_note.map((pt, idx) => (
                    <li key={idx} className="flex gap-2 items-start">
                      <span className="text-accent shrink-0 select-none font-mono">&bull;</span>
                      <span className="leading-relaxed">{pt}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="h-[1px] bg-hairline/50" />

            {/* Factual reads */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs font-sans text-text-muted">
              <div className="flex flex-col gap-1">
                <span className="font-mono uppercase text-[10px] text-text-muted">Technical Indicators Summary:</span>
                <p className="leading-relaxed text-text-primary">{synthesis.technical_read}</p>
              </div>
              <div className="flex flex-col gap-1 border-t md:border-t-0 md:border-l border-hairline/40 pt-4 md:pt-0 md:pl-6">
                <span className="font-mono uppercase text-[10px] text-text-muted">News & Sentiment Reading:</span>
                <p className="leading-relaxed text-text-primary">{synthesis.news_sentiment_summary}</p>
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Filings QA Panel */}
      <div className="hairline-divider" />
      <div id="filings-qa-section">
        <FilingsQA symbol={symbol} />
      </div>
        </div>
      </div>
    </div>
  );
}
