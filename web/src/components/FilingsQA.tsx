"use client";

import React, { useState } from "react";
import { askFilings, ingestFiling } from "@/lib/api";
import { SearchCitation } from "@/lib/types";

interface FilingsQAProps {
  symbol: string;
}

interface QaEntry {
  question: string;
  answer: string;
  citations: SearchCitation[];
}

export default function FilingsQA({ symbol }: FilingsQAProps) {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState<QaEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [qaError, setQaError] = useState<string | null>(null);

  // File Upload states
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [docType, setDocType] = useState("annual_report");
  const [uploading, setUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setQaError(null);
    const activeQuestion = question;
    setQuestion("");

    try {
      const result = await askFilings(symbol, activeQuestion);
      // Insert most recent Q&A at the top of history
      setHistory((prev) => [
        {
          question: activeQuestion,
          answer: result.answer,
          citations: result.citations || [],
        },
        ...prev,
      ]);
    } catch (err: any) {
      console.error(err);
      setQaError(err.message || "Failed to retrieve answer from filings RAG.");
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      const res = await ingestFiling(symbol, selectedFile, docType);
      setUploadSuccess(`Successfully ingested filing: ${res.chunks_added || 0} chunks compiled.`);
      setSelectedFile(null);
      
      // Reset input element
      const fileInput = document.getElementById("filing-file-input") as HTMLInputElement;
      if (fileInput) fileInput.value = "";
    } catch (err: any) {
      console.error(err);
      setUploadError(err.message || "Failed to upload and ingest document.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="flex flex-col gap-8 font-sans">
      <header className="flex flex-col gap-2">
        <h2 className="text-xs font-mono text-text-muted uppercase tracking-widest">
          05 // Ask The Filings (RAG Engine)
        </h2>
        <p className="text-xs text-text-muted">
          Upload and query filings (Annual Reports, Concall Transcripts, Presentations) to fetch grounded insights.
        </p>
      </header>

      {/* Ingestion & Upload Section */}
      <div className="bg-bg-raised/40 border border-hairline p-5 flex flex-col gap-4">
        <h3 className="text-[10px] font-mono uppercase text-text-muted tracking-wider">
          Upload Filing Document
        </h3>
        
        <form onSubmit={handleUpload} className="flex flex-col md:flex-row md:items-end gap-4">
          <div className="flex-1 flex flex-col gap-1.5">
            <span className="text-[10px] font-mono text-text-muted uppercase">Select PDF:</span>
            <input
              id="filing-file-input"
              type="file"
              accept=".pdf"
              onChange={(e) => {
                const files = e.target.files;
                if (files && files.length > 0) {
                  setSelectedFile(files[0]);
                }
              }}
              className="w-full text-xs font-mono text-text-muted file:mr-4 file:py-1.5 file:px-3 file:border file:border-hairline file:bg-bg-raised file:text-text-primary file:hover:border-accent file:text-xs file:font-mono file:cursor-pointer outline-none"
              disabled={uploading}
            />
          </div>

          <div className="w-full md:w-48 flex flex-col gap-1.5">
            <span className="text-[10px] font-mono text-text-muted uppercase">Document Type:</span>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="w-full bg-bg-raised text-xs font-mono text-text-primary border border-hairline py-1.5 px-2 outline-none focus:border-accent"
              disabled={uploading}
            >
              <option value="annual_report">Annual Report</option>
              <option value="concall">Concall Transcript</option>
              <option value="investor_presentation">Investor Presentation</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={uploading || !selectedFile}
            className="w-full md:w-auto text-xs font-mono border border-hairline hover:border-accent text-text-primary px-4 py-2 transition-colors disabled:opacity-30 disabled:hover:border-hairline shrink-0"
          >
            {uploading ? "INGESTING..." : "INGEST DOCUMENT"}
          </button>
        </form>

        {uploadSuccess && (
          <p className="font-mono text-[10px] text-gain bg-gain/5 border border-gain/20 p-2">
            {uploadSuccess}
          </p>
        )}
        {uploadError && (
          <p className="font-mono text-[10px] text-loss bg-loss/5 border border-loss/20 p-2">
            {uploadError}
          </p>
        )}
      </div>

      {/* Query Section */}
      <form onSubmit={handleAsk} className="flex flex-col gap-3">
        <span className="text-[10px] font-mono text-text-muted uppercase">Submit Query:</span>
        <div className="flex flex-col md:flex-row gap-3">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g. What were management comments on margin expansion in Q3?"
            className="flex-1 bg-bg-raised text-text-primary border border-hairline px-4 py-2.5 font-mono text-sm focus:border-accent outline-none transition-colors"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="w-full md:w-auto text-xs font-mono border border-hairline hover:border-accent text-text-primary px-5 py-2.5 transition-colors disabled:opacity-30 disabled:hover:border-hairline shrink-0"
          >
            ASK FILINGS
          </button>
        </div>
      </form>

      {/* RAG Loading Animation */}
      {loading && (
        <div className="py-4 animate-pulse">
          <span className="text-[10px] font-mono uppercase text-text-muted">
            SEARCHING EMBEDDINGS & BM25 INDEX...
          </span>
          <div className="h-[1px] bg-hairline relative overflow-hidden mt-2">
            <div 
              className="absolute inset-0 bg-accent w-1/3 animate-[shimmer-qa_1.5s_infinite_ease-in-out]"
              style={{
                animation: "shimmer-qa 1.5s infinite ease-in-out"
              }}
            />
          </div>
          <style>{`
            @keyframes shimmer-qa {
              0% { transform: translateX(-100%); }
              100% { transform: translateX(300%); }
            }
          `}</style>
        </div>
      )}

      {qaError && (
        <p className="font-mono text-xs text-loss bg-loss/5 border border-loss/20 p-3">
          {qaError}
        </p>
      )}

      {/* Q&A Session History */}
      {history.length > 0 && (
        <div className="flex flex-col gap-6 mt-4">
          <div className="border-b border-hairline pb-2">
            <h3 className="text-[10px] font-mono text-text-muted uppercase tracking-wider">
              Terminal Q&A Logs (Session History)
            </h3>
          </div>

          <div className="flex flex-col gap-8 max-h-[500px] overflow-y-auto pr-2">
            {history.map((item, idx) => (
              <div
                key={idx}
                className="flex flex-col gap-3 pb-6 border-b border-hairline/30 last:border-0 last:pb-0 animate-fade-slide-in"
              >
                {/* Question */}
                <div className="flex gap-2 items-baseline text-xs font-mono text-text-muted">
                  <span className="text-accent uppercase font-bold text-[10px]">Q:</span>
                  <span className="font-medium text-text-primary">{item.question}</span>
                </div>

                {/* Answer */}
                <div className="flex gap-2 items-start pl-2">
                  <span className="font-mono text-accent text-[10px] mt-1.5 uppercase font-bold shrink-0">A:</span>
                  <p className="font-display italic text-text-primary text-base leading-relaxed pl-1">
                    {item.answer}
                  </p>
                </div>

                {/* Citations Footer */}
                {item.citations && item.citations.length > 0 && (
                  <div className="pl-6 flex flex-wrap gap-2 items-center text-[9px] font-mono text-text-muted uppercase">
                    <span>Citations:</span>
                    {item.citations.map((cit, cIdx) => (
                      <span
                        key={cIdx}
                        className="bg-bg-raised border border-hairline/80 px-2 py-0.5"
                        title={cit.text}
                      >
                        {cit.source}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
