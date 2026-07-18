"use client";

import React, { useState, useEffect } from "react";
import { MarketDataResult } from "@/lib/types";

interface PriceHeaderProps {
  data: MarketDataResult;
}

export default function PriceHeader({ data }: PriceHeaderProps) {
  const {
    symbol,
    current_price: currentPrice,
    day_change_percent: dayChangePercent,
    fifty_two_week_high: high52,
    fifty_two_week_low: low52,
    volume,
    market_cap: marketCap,
    history = [],
  } = data;

  const [displayPrice, setDisplayPrice] = useState(0);
  const [shouldAnimate, setShouldAnimate] = useState(true);

  useEffect(() => {
    // Check user settings for reduced motion
    const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    setShouldAnimate(!mediaQuery.matches);
    
    if (mediaQuery.matches) {
      setDisplayPrice(currentPrice);
      return;
    }

    let start = 0;
    const duration = 400; // ms
    const startTime = performance.now();
    let animationFrameId: number;

    const animate = (currentTime: number) => {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Linear ease-out fallback
      setDisplayPrice(progress * currentPrice);
      if (progress < 1) {
        animationFrameId = requestAnimationFrame(animate);
      }
    };

    animationFrameId = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(animationFrameId);
  }, [currentPrice]);

  // Compute Sparkline Path
  const last30Days = history.slice(-30);
  const closes = last30Days.map((p) => p.close);
  const min = closes.length > 0 ? Math.min(...closes) : 0;
  const max = closes.length > 0 ? Math.max(...closes) : 0;
  const range = max - min || 1;

  const width = 120;
  const height = 24;

  const points = closes.map((close, idx) => {
    const x = (idx / (closes.length - 1)) * width;
    // Map close price, invert y axis for SVG coordinates, leave padding
    const y = height - ((close - min) / range) * (height - 6) - 3;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const pathD = points.length > 0 ? `M ${points.join(" L ")}` : "";
  const isTrendUp = closes.length > 1 ? closes[closes.length - 1] >= closes[0] : dayChangePercent >= 0;
  const trendColor = isTrendUp ? "var(--gain)" : "var(--loss)";

  // Format Large Values (e.g. 1.2M, 14.5T)
  const formatLargeNumber = (num: number, isCurrency: boolean = false) => {
    const prefix = isCurrency ? "₹" : "";
    if (num >= 1e12) return `${prefix}${(num / 1e12).toFixed(2)}T`;
    if (num >= 1e9) return `${prefix}${(num / 1e9).toFixed(2)}B`;
    if (num >= 1e6) return `${prefix}${(num / 1e6).toFixed(2)}M`;
    return prefix + num.toLocaleString("en-IN");
  };

  const formatPrice = (price: number) => {
    return price.toLocaleString("en-IN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  };

  return (
    <div className="flex flex-col gap-6 font-sans">
      <style>{`
        @keyframes draw-sparkline {
          to { stroke-dashoffset: 0; }
        }
      `}</style>

      {/* Ticker & Name Block */}
      <div className="flex flex-col gap-1 align-baseline items-start">
        <span className="animate-sweep text-xs font-mono font-semibold uppercase text-accent tracking-wider mb-2">
          {symbol}
        </span>
        <h1 className="text-4xl font-display font-medium text-text-primary leading-tight">
          {symbol === "TCS" ? "Tata Consultancy Services" : symbol}
        </h1>
      </div>

      {/* Signature Inline Price + Sparkline Block */}
      <div className="flex items-baseline gap-4 flex-wrap mt-1">
        <span className="text-3xl font-mono font-medium text-text-primary tracking-tight">
          ₹{formatPrice(displayPrice)}
        </span>
        <span
          className={`text-base font-mono font-semibold ${
            dayChangePercent >= 0 ? "text-gain" : "text-loss"
          }`}
        >
          {dayChangePercent >= 0 ? "+" : ""}
          {dayChangePercent.toFixed(2)}%
        </span>
        
        {/* Sparkline Canvas Vector */}
        {pathD && (
          <div className="inline-flex items-center self-baseline h-[24px]">
            <svg
              width={width}
              height={height}
              className="overflow-visible"
              aria-hidden="true"
            >
              <path
                d={pathD}
                fill="none"
                stroke={trendColor}
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                style={
                  shouldAnimate
                    ? {
                        strokeDasharray: 200,
                        strokeDashoffset: 200,
                        animation: "draw-sparkline 1.2s cubic-bezier(0.25, 1, 0.5, 1) forwards",
                      }
                    : {}
                }
              />
            </svg>
          </div>
        )}
      </div>

      {/* Monochrome Quick-Data Strip */}
      <div className="flex flex-wrap gap-x-6 gap-y-2 text-[10px] font-mono uppercase text-text-muted tracking-wider">
        <div>
          52W High: <span className="text-text-primary">₹{formatPrice(high52)}</span>
        </div>
        <div className="text-hairline">|</div>
        <div>
          52W Low: <span className="text-text-primary">₹{formatPrice(low52)}</span>
        </div>
        <div className="text-hairline">|</div>
        <div>
          Volume: <span className="text-text-primary">{formatLargeNumber(volume)}</span>
        </div>
        <div className="text-hairline">|</div>
        <div>
          Market Cap: <span className="text-text-primary">{formatLargeNumber(marketCap, true)}</span>
        </div>
      </div>
    </div>
  );
}
