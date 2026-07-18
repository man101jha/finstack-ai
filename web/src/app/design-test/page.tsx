"use client";

import React from "react";

export default function DesignTestPage() {
  return (
    <div className="max-w-[840px] mx-auto px-6 py-24 flex flex-col gap-12">
      <header className="flex flex-col gap-2">
        <span className="text-xs font-mono tracking-widest text-text-muted uppercase">
          Design Tokens & Typography Test
        </span>
        <h1 className="text-5xl font-display font-medium text-text-primary">
          Tata Consultancy Services
        </h1>
      </header>
      
      <div className="hairline-divider !my-0" />

      <section className="flex flex-col gap-4">
        <h2 className="text-sm font-mono text-text-muted tracking-wider uppercase">
          Signature Element Baseline & Font Mockup
        </h2>
        <div className="flex items-baseline gap-4">
          <span className="text-3xl font-display font-semibold text-text-primary">
            TCS
          </span>
          <span className="text-4xl font-mono font-medium text-gain">
            ₹3,842.60
          </span>
          <span className="text-sm font-mono text-gain">
            +1.45%
          </span>
          <span className="text-xs font-mono text-text-muted">
            (Inline sparkline placeholder)
          </span>
        </div>
      </section>

      <div className="hairline-divider !my-0" />

      <section className="flex flex-col gap-4">
        <h2 className="text-sm font-mono text-text-muted tracking-wider uppercase">
          Active Ticker Underline Sweep
        </h2>
        <div>
          <span className="text-2xl font-mono text-accent animate-sweep font-semibold">
            HDFCBANK
          </span>
        </div>
      </section>

      <div className="hairline-divider !my-0" />

      <section className="flex flex-col gap-4">
        <h2 className="text-sm font-mono text-text-muted tracking-wider uppercase">
          Sans Body Copy & Muted Hierarchy
        </h2>
        <p className="font-sans text-text-primary leading-relaxed max-w-prose">
          This body copy uses the Inter font family. FinStack AI provides a quiet, 
          disciplined research note structure for financial analysis of Indian listed companies. 
          There are no boxes, cards, shadows, or decorative gradients. Only clean borders, clear typographies, 
          and rigorous, objective numbers.
        </p>
        <p className="font-sans text-text-muted text-sm max-w-prose">
          This secondary description text uses the muted text color variable for metadata readouts, 
          such as footnote remarks, timestamp markers, and RAG document citations.
        </p>
      </section>

      <div className="hairline-divider !my-0" />

      <section className="flex flex-col gap-4">
        <h2 className="text-sm font-mono text-text-muted tracking-wider uppercase">
          Loss Display Mockup
        </h2>
        <div className="font-mono text-loss text-xl">
          -₹1,240.15 (-3.20%)
        </div>
      </section>
    </div>
  );
}
