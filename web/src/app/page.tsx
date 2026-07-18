"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";

export default function LandingPage() {
  const [activeCycleIndex, setActiveCycleIndex] = useState(0);
  const tickers = ["TCS", "RELIANCE", "INFY", "HDFCBANK", "TATASTEEL"];

  // Cycle ticker animation in the hero mock
  useEffect(() => {
    const timer = setInterval(() => {
      setActiveCycleIndex((prev) => (prev + 1) % tickers.length);
    }, 2000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="max-w-[840px] mx-auto px-6 py-20 font-sans text-text-primary min-h-screen flex flex-col justify-between">
      {/* Custom Styles for Keyframe Animations */}
      <style>{`
        @keyframes blink {
          50% { opacity: 0; }
        }
        @keyframes float-gentle {
          0%, 100% { transform: translateY(0); }
          50% { transform: translateY(-4px); }
        }
        @keyframes signal-pulse {
          0% { stroke-dashoffset: 24; opacity: 0.3; }
          50% { opacity: 1; }
          100% { stroke-dashoffset: 0; opacity: 0.3; }
        }
        .animate-blink {
          animation: blink 1s step-end infinite;
        }
        .animate-float-node {
          animation: float-gentle 4s ease-in-out infinite;
        }
        .animate-signal-flow {
          stroke-dasharray: 8, 4;
          animation: signal-pulse 2s linear infinite;
        }
      `}</style>

      {/* Header */}
      <header className="flex justify-between items-baseline border-b border-hairline pb-4 select-none">
        <div className="flex flex-col gap-0.5">
          <span className="font-display font-medium text-lg tracking-tight text-text-primary">
            FinStack AI
          </span>
          <span className="font-mono text-[9px] text-text-muted tracking-widest uppercase">
            Analyst Terminal // v1.0
          </span>
        </div>
        <Link
          href="/search"
          className="font-mono text-xs text-accent hover:text-accent-dim uppercase tracking-wider transition-colors"
        >
          Access Terminal &rarr;
        </Link>
      </header>

      {/* Hero Section */}
      <main className="flex flex-col gap-16 py-16">
        <section className="flex flex-col gap-6">
          <h2 className="text-4xl md:text-5xl font-display font-medium text-text-primary leading-tight tracking-tight max-w-[700px]">
            A Clear, Unbiased Research Terminal for Indian Investors
          </h2>
          <p className="font-sans text-text-muted text-base leading-relaxed max-w-prose">
            Analyze fundamental health, track price trends, summarize recent news sentiment, 
            and search corporate filings directly inside a quiet, distraction-free interface built for deep equity research.
          </p>

          <div className="mt-4 flex flex-wrap gap-4 items-center">
            <Link
              href="/search"
              className="bg-accent hover:bg-accent-dim text-bg-base font-mono text-xs font-semibold px-8 py-3.5 tracking-wider uppercase transition-colors duration-200 border border-accent text-center shrink-0"
            >
              Get Started [Access Terminal]
            </Link>
            <span className="text-[10px] font-mono text-text-muted uppercase max-w-xs leading-normal">
              Click to open the lookup directory for NSE/BSE listed securities.
            </span>
          </div>
        </section>

        {/* Dynamic Animatic Graph Simulation */}
        <section className="border border-hairline bg-bg-raised/30 p-8 flex flex-col gap-6 items-center justify-center relative overflow-hidden select-none">
          <div className="absolute inset-0 bg-grid-pattern opacity-10 pointer-events-none" />
          
          <h3 className="text-[10px] font-mono text-text-muted uppercase tracking-widest mb-4">
            Analysis Workflow // Information Gathering Pipeline
          </h3>

          {/* Interactive Flow Diagram */}
          <div className="relative w-full max-w-[550px] aspect-[16/8] flex items-center justify-between gap-2">
            
            {/* SVG Connections Layer */}
            <svg className="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 550 200">
              {/* Query to parallel engines */}
              <path d="M 120 100 Q 185 30 250 30" fill="none" stroke="var(--accent-dim)" strokeWidth="1" className="animate-signal-flow" />
              <path d="M 120 100 Q 185 80 250 80" fill="none" stroke="var(--accent-dim)" strokeWidth="1" className="animate-signal-flow" />
              <path d="M 120 100 Q 185 130 250 130" fill="none" stroke="var(--accent-dim)" strokeWidth="1" className="animate-signal-flow" />
              
              {/* Engines to Consolidated Report */}
              <path d="M 370 30 Q 435 70 450 100" fill="none" stroke="var(--secondary)" strokeWidth="1" className="animate-signal-flow" />
              <path d="M 370 80 Q 435 90 450 100" fill="none" stroke="var(--secondary)" strokeWidth="1" className="animate-signal-flow" />
              <path d="M 370 130 Q 435 110 450 100" fill="none" stroke="var(--secondary)" strokeWidth="1" className="animate-signal-flow" />

              {/* Price Data to Trend Analysis link */}
              <path d="M 310 30 L 310 80" fill="none" stroke="var(--accent)" strokeWidth="1" strokeDasharray="3,3" />
            </svg>

            {/* Left Node: User Input */}
            <div className="w-[120px] bg-bg-raised border border-hairline p-3 z-10 text-center animate-float-node flex flex-col gap-1 shrink-0">
              <span className="text-[8px] font-mono text-text-muted">STAGE 01</span>
              <span className="text-[10px] font-mono font-medium text-text-primary">SEARCH QUERY</span>
              <div className="font-mono text-[9px] text-accent mt-1 border-t border-hairline pt-1">
                {tickers[activeCycleIndex]}
                <span className="animate-blink">_</span>
              </div>
            </div>

            {/* Middle Parallel Column Nodes */}
            <div className="flex flex-col gap-4 z-10 w-[120px] shrink-0">
              {/* Price Data Node */}
              <div className="bg-bg-raised border border-hairline p-2 text-center text-[9px] font-mono text-text-primary flex flex-col gap-0.5">
                <span className="text-[7px] text-text-muted">STAGE 02</span>
                <span>STOCK PRICES</span>
              </div>
              
              {/* Technical Indicator Node */}
              <div className="bg-bg-raised border border-hairline p-2 text-center text-[9px] font-mono text-text-primary flex flex-col gap-0.5">
                <span className="text-[7px] text-text-muted">STAGE 03</span>
                <span>TREND ALGORITHMS</span>
              </div>

              {/* Fundamentals Node */}
              <div className="bg-bg-raised border border-hairline p-2 text-center text-[9px] font-mono text-text-primary flex flex-col gap-0.5">
                <span className="text-[7px] text-text-muted">STAGE 04</span>
                <span>FINANCIAL DATA</span>
              </div>

              {/* News Node */}
              <div className="bg-bg-raised border border-hairline p-2 text-center text-[9px] font-mono text-text-primary flex flex-col gap-0.5">
                <span className="text-[7px] text-text-muted">STAGE 05</span>
                <span>NEWS SENTIMENT</span>
              </div>
            </div>

            {/* Right Node: Report Synthesis */}
            <div className="w-[120px] bg-bg-raised border border-accent-dim p-3 z-10 text-center flex flex-col gap-1 shrink-0">
              <span className="text-[8px] font-mono text-accent">STAGE 06</span>
              <span className="text-[10px] font-mono font-medium text-text-primary">RESEARCH NOTE</span>
              <div className="font-mono text-[8px] text-gain mt-1 border-t border-hairline/50 pt-1">
                COMPILATION COMPLETE
              </div>
            </div>

          </div>
        </section>

        {/* Feature Stack Cards (Represented as Stacked rows separated by hairlines) */}
        <section className="flex flex-col">
          <div className="pb-3 border-b border-hairline mb-6">
            <h3 className="text-xs font-mono text-text-muted uppercase tracking-wider">
              How FinStack Helps You Research
            </h3>
          </div>

          <div className="flex flex-col gap-8">
            {/* Feature 1 */}
            <div className="grid grid-cols-1 md:grid-cols-[180px_1fr] gap-4 items-baseline pb-6 border-b border-hairline/30">
              <span className="font-mono text-[10px] uppercase text-accent font-semibold tracking-wider">
                01 // Instant Gathering
              </span>
              <div className="flex flex-col gap-1.5">
                <h4 className="font-display font-medium text-lg text-text-primary">
                  All-in-One Information Scrapers
                </h4>
                <p className="font-sans text-xs text-text-muted leading-relaxed">
                  Fetches fundamentals, stock histories, indicator readings, and news simultaneously. 
                  The portal acts as a central hub so you don't have to visit multiple websites to get a full company snapshot.
                </p>
              </div>
            </div>

            {/* Feature 2 */}
            <div className="grid grid-cols-1 md:grid-cols-[180px_1fr] gap-4 items-baseline pb-6 border-b border-hairline/30">
              <span className="font-mono text-[10px] uppercase text-accent font-semibold tracking-wider">
                02 // Progressive Loads
              </span>
              <div className="flex flex-col gap-1.5">
                <h4 className="font-display font-medium text-lg text-text-primary">
                  Read Data as it Arrives
                </h4>
                <p className="font-sans text-xs text-text-muted leading-relaxed">
                  No blocking load screens. Fundamental parameters, trend indicators, and news details display 
                  individually the split-second they are found, allowing you to start analyzing immediately.
                </p>
              </div>
            </div>

            {/* Feature 3 */}
            <div className="grid grid-cols-1 md:grid-cols-[180px_1fr] gap-4 items-baseline pb-6 border-b border-hairline/30">
              <span className="font-mono text-[10px] uppercase text-accent font-semibold tracking-wider">
                03 // Baseline Charts
              </span>
              <div className="flex flex-col gap-1.5">
                <h4 className="font-display font-medium text-lg text-text-primary">
                  Inline Price Trend Indicators
                </h4>
                <p className="font-sans text-xs text-text-muted leading-relaxed">
                  Get visual context instantly. A clean, animating trend line sits directly next to the company 
                  name inline with the text. Read historical performance curves without leaving your reading line.
                </p>
              </div>
            </div>

            {/* Feature 4 */}
            <div className="grid grid-cols-1 md:grid-cols-[180px_1fr] gap-4 items-baseline pb-6 border-b border-hairline/30">
              <span className="font-mono text-[10px] uppercase text-accent font-semibold tracking-wider">
                04 // PDF Document Queries
              </span>
              <div className="flex flex-col gap-1.5">
                <h4 className="font-display font-medium text-lg text-text-primary">
                  Chat Directly with Corporate Reports
                </h4>
                <p className="font-sans text-xs text-text-muted leading-relaxed">
                  Upload concall transcripts or annual reports and ask direct questions (e.g. "What are management comments on raw material costs?"). 
                  Get responses linked directly to exact page numbers in the official PDFs.
                </p>
              </div>
            </div>

            {/* Feature 5 */}
            <div className="grid grid-cols-1 md:grid-cols-[180px_1fr] gap-4 items-baseline pb-2">
              <span className="font-mono text-[10px] uppercase text-accent font-semibold tracking-wider">
                05 // Unbiased Data
              </span>
              <div className="flex flex-col gap-1.5">
                <h4 className="font-display font-medium text-lg text-text-primary">
                  Zero Recommendations or Noise
                </h4>
                <p className="font-sans text-xs text-text-muted leading-relaxed">
                  Designed purely as an objective reference platform. We systematically exclude subjective advice, 
                  buy/sell tips, or target prices so you can draw your own conclusions based on raw financial data.
                </p>
              </div>
            </div>

          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="pt-4 border-t border-hairline flex flex-wrap justify-between gap-y-2 text-[10px] font-mono text-text-muted uppercase">
        <span>FinStack Analyst Platform // Terminal Code_01</span>
        <span>© 2026 RESEARCH TERMINAL</span>
      </footer>
    </div>
  );
}
