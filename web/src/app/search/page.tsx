"use client";

import React, { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { COMPANY_DATABASE, CompanyRecord } from "@/lib/companies";

export default function SearchPage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [recommendations, setRecommendations] = useState<CompanyRecord[]>([]);
  const [selectedCompany, setSelectedCompany] = useState<CompanyRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState<number | null>(null);
  const [forceRefresh, setForceRefresh] = useState(false);
  const [placeholder, setPlaceholder] = useState("");
  
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const recRefs = useRef<(HTMLButtonElement | null)[]>([]);

  // Typewriter placeholder phrases effect
  useEffect(() => {
    const phrases = [
      "Search 'TCS' for Tata Consultancy Services...",
      "Search 'Tata Steel' for TATASTEEL...",
      "Search 'Reliance' for RELIANCE...",
      "Search 'Infosys' for INFY...",
      "Search 'Trent' for TRENT...",
      "Search 'Zomato' for ZOMATO..."
    ];
    let isSubscribed = true;
    let phraseIdx = 0;
    let charIdx = 0;
    let isDeleting = false;
    let activeText = "";
    let timeoutId: NodeJS.Timeout;

    const type = () => {
      if (!isSubscribed) return;
      const currentPhrase = phrases[phraseIdx];
      
      if (isDeleting) {
        activeText = currentPhrase.substring(0, charIdx - 1);
        charIdx--;
      } else {
        activeText = currentPhrase.substring(0, charIdx + 1);
        charIdx++;
      }

      setPlaceholder(activeText);

      let typingSpeed = isDeleting ? 40 : 80;

      if (!isDeleting && charIdx === currentPhrase.length) {
        typingSpeed = 1500; // Hold phrase at end
        isDeleting = true;
      } else if (isDeleting && charIdx === 0) {
        isDeleting = false;
        phraseIdx = (phraseIdx + 1) % phrases.length;
        typingSpeed = 400; // Pause before typing next phrase
      }

      timeoutId = setTimeout(type, typingSpeed);
    };

    timeoutId = setTimeout(type, 800);

    return () => {
      isSubscribed = false;
      clearTimeout(timeoutId);
    };
  }, []);

  useEffect(() => {
    // Focus the search input on load
    inputRef.current?.focus();
  }, []);

  // Filter recommendations as user types
  useEffect(() => {
    const q = query.trim().toLowerCase();
    
    // Trigger recommendations only when typing more than 3 characters (length >= 4)
    if (q.length > 3) {
      // Hide recommendations if query already matches the selected company exactly
      if (selectedCompany && (q === selectedCompany.symbol.toLowerCase() || q === selectedCompany.name.toLowerCase())) {
        setRecommendations([]);
        return;
      }

      const filtered = COMPANY_DATABASE.filter(
        (c) =>
          c.symbol.toLowerCase().includes(q) ||
          c.name.toLowerCase().includes(q)
      );
      setRecommendations(filtered);
      setActiveIndex(filtered.length > 0 ? 0 : null);
    } else {
      setRecommendations([]);
      setActiveIndex(null);
      setSelectedCompany(null); // Reset selection if query drops below 4 characters
    }
  }, [query, selectedCompany]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const q = query.trim().toUpperCase();
    if (!q) return;

    // Enforce selection from the list only
    const exactMatch = COMPANY_DATABASE.find(
      (c) => c.symbol.toUpperCase() === q || c.name.toUpperCase() === q
    );

    if (exactMatch) {
      selectCandidate(exactMatch.symbol);
    } else {
      setError(
        "Invalid Query: You must select a company name from the recommended dropdown list (active when typing more than 3 characters)."
      );
    }
  };

  const handleSelectRecommendation = (company: CompanyRecord) => {
    setQuery(company.symbol);
    setSelectedCompany(company);
    setRecommendations([]);
    selectCandidate(company.symbol);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (recommendations.length === 0) return;

    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((prev) => 
        prev === null || prev === recommendations.length - 1 ? 0 : prev + 1
      );
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((prev) => 
        prev === null || prev === 0 ? recommendations.length - 1 : prev - 1
      );
    } else if (e.key === "Enter") {
      if (activeIndex !== null && recommendations[activeIndex]) {
        e.preventDefault();
        handleSelectRecommendation(recommendations[activeIndex]);
      }
    } else if (e.key === "Escape") {
      setRecommendations([]);
      setActiveIndex(null);
    }
  };

  const selectCandidate = (symbol: string) => {
    setLoading(true);
    let path = `/analyze/${encodeURIComponent(symbol)}`;
    if (forceRefresh) {
      path += "?force_refresh=true";
    }
    router.push(path);
  };

  // Sync scroll for focused recommendations
  useEffect(() => {
    if (activeIndex !== null && recRefs.current[activeIndex]) {
      recRefs.current[activeIndex]?.scrollIntoView({
        block: "nearest",
      });
    }
  }, [activeIndex]);

  // Click outside listener to close dropdown
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current && 
        !dropdownRef.current.contains(event.target as Node) &&
        inputRef.current &&
        !inputRef.current.contains(event.target as Node)
      ) {
        setRecommendations([]);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  return (
    <div className="max-w-[840px] mx-auto px-6 py-32 flex flex-col justify-center min-h-screen font-sans">
      <header className="mb-12 flex flex-col gap-2">
        <h1 className="text-3xl font-display font-medium text-text-primary tracking-tight">
          FinStack AI
        </h1>
        <p className="text-xs font-mono text-text-muted uppercase tracking-wider">
          Multi-Agent Analyst & Research Terminal
        </p>
      </header>

      <main className="flex flex-col gap-6">
        <form onSubmit={handleSearchSubmit} className="flex flex-col gap-3">
          <div className="relative">
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              className="w-full bg-bg-raised text-text-primary font-mono text-base px-4 py-3 border border-hairline focus:border-accent outline-none transition-colors"
              disabled={loading}
              autoComplete="off"
            />
            {loading && (
              <span className="absolute right-4 top-1/2 -translate-y-1/2 text-xs font-mono text-text-muted animate-pulse">
                REDIRECTING...
              </span>
            )}

            {/* Recommendations Dropdown Panel */}
            {recommendations.length > 0 && (
              <div 
                ref={dropdownRef}
                className="absolute left-0 right-0 top-full mt-1 bg-bg-raised border border-hairline z-50 max-h-[250px] overflow-y-auto select-none"
              >
                {recommendations.map((rec, idx) => {
                  const isActive = idx === activeIndex;
                  return (
                    <button
                      key={rec.symbol}
                      type="button"
                      ref={(el) => { recRefs.current[idx] = el; }}
                      onMouseDown={() => handleSelectRecommendation(rec)}
                      onMouseEnter={() => setActiveIndex(idx)}
                      className={`w-full text-left px-4 py-3 flex flex-col border-b border-hairline/40 font-sans transition-colors outline-none last:border-0 ${
                        isActive 
                          ? "bg-secondary/20 text-text-primary border-l-2 border-l-accent" 
                          : "text-text-muted hover:text-text-primary"
                      }`}
                    >
                      <span className="font-display font-medium text-sm">
                        {rec.name}
                      </span>
                      <span className="font-mono text-[10px] text-text-muted uppercase mt-0.5">
                        {rec.symbol} // NSE
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div className="flex items-center justify-between">
            <label className="flex items-center gap-2 text-xs font-mono text-text-muted select-none cursor-pointer">
              <input
                type="checkbox"
                checked={forceRefresh}
                onChange={(e) => setForceRefresh(e.target.checked)}
                className="accent-accent bg-bg-raised border border-hairline"
              />
              Bypass cache (Force Refresh)
            </label>
            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="text-xs font-mono border border-hairline hover:border-accent text-text-primary px-4 py-1.5 transition-colors disabled:opacity-30 disabled:hover:border-hairline"
            >
              SEARCH [ENTER]
            </button>
          </div>
        </form>

        {error && (
          <p className="font-mono text-xs text-loss bg-loss/5 border border-loss/20 p-3">
            {error}
          </p>
        )}
      </main>

      <footer className="mt-24 pt-4 border-t border-hairline flex justify-between text-[10px] font-mono text-text-muted">
        <span>STATION LOGGED IN: TERMINAL_01</span>
        <span>NSE/BSE RESEARCH ONLY</span>
      </footer>
    </div>
  );
}
