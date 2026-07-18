"use client";

import React, { useEffect, useState } from "react";
import { resolveCompany } from "@/lib/api";
import { ResolveResponse } from "@/lib/types";

export default function ApiTestPage() {
  const [result, setResult] = useState<ResolveResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    resolveCompany("TCS")
      .then((data) => {
        console.log("resolveCompany('TCS') response:", data);
        setResult(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error("resolveCompany('TCS') error:", err);
        setError(err.message || String(err));
        setLoading(false);
      });
  }, []);

  return (
    <div className="max-w-[840px] mx-auto px-6 py-24 font-sans text-text-primary">
      <h1 className="text-3xl font-display font-medium mb-8">API Resolution Connection Test</h1>
      
      <div className="hairline-divider !my-0 mb-8" />

      {loading && <p className="font-mono text-text-muted">LOADING: Querying resolveCompany("TCS")...</p>}
      
      {error && (
        <div className="p-4 bg-loss/10 border border-loss text-loss font-mono text-sm">
          ERROR: {error}
        </div>
      )}

      {result && (
        <div className="flex flex-col gap-4 font-mono text-sm bg-bg-raised p-6 border border-hairline">
          <div>
            <span className="text-text-muted">Target function:</span> resolveCompany("TCS")
          </div>
          <div>
            <span className="text-text-muted">resolved_ticker:</span>{" "}
            <span className="text-accent">{result.resolved_ticker || "null"}</span>
          </div>
          <div>
            <span className="text-text-muted">disambiguation_candidates:</span>{" "}
            {result.disambiguation_candidates ? (
              <pre className="mt-2 text-xs text-text-muted bg-bg-base p-3 border border-hairline overflow-x-auto">
                {JSON.stringify(result.disambiguation_candidates, null, 2)}
              </pre>
            ) : (
              "null"
            )}
          </div>
        </div>
      )}
    </div>
  );
}
