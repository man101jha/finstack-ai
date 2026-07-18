import { ResolveResponse, AskFilingsResult } from "./types";

const getApiBaseUrl = () => {
  // Use public env var if set, otherwise default to local port 8000
  return process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
};

export async function resolveCompany(query: string): Promise<ResolveResponse> {
  const apiBaseUrl = getApiBaseUrl();
  const response = await fetch(`${apiBaseUrl}/resolve`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query }),
  });

  if (!response.ok) {
    throw new Error(`Failed to resolve company symbol: ${response.statusText}`);
  }

  return response.json();
}

export async function streamAnalysis(
  query: string,
  forceRefresh: boolean,
  onEvent: (data: any) => void,
  onError: (err: any) => void
): Promise<void> {
  const apiBaseUrl = getApiBaseUrl();
  try {
    const response = await fetch(`${apiBaseUrl}/analyze?stream=true`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ query, force_refresh: forceRefresh }),
    });

    if (!response.ok) {
      throw new Error(`Failed to start analysis stream: ${response.statusText}`);
    }

    if (!response.body) {
      throw new Error("Analysis stream response body is unavailable");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      
      // Keep the last split part if incomplete
      buffer = lines.pop() || "";

      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith("data: ")) {
          const eventDataStr = trimmed.substring(6);
          try {
            const eventData = JSON.parse(eventDataStr);
            onEvent(eventData);
          } catch (err) {
            console.error("Error parsing streaming event JSON", err, eventDataStr);
          }
        }
      }
    }
  } catch (err) {
    onError(err);
  }
}

export async function askFilings(symbol: string, question: string): Promise<AskFilingsResult> {
  const apiBaseUrl = getApiBaseUrl();
  const response = await fetch(`${apiBaseUrl}/filings/${encodeURIComponent(symbol)}/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ question }),
  });

  if (!response.ok) {
    throw new Error(`Filings analysis request failed: ${response.statusText}`);
  }

  return response.json();
}

export async function ingestFiling(symbol: string, file: File, docType: string): Promise<any> {
  const apiBaseUrl = getApiBaseUrl();
  const formData = new FormData();
  formData.append("file", file);
  formData.append("doc_type", docType);

  const response = await fetch(`${apiBaseUrl}/filings/${encodeURIComponent(symbol)}/ingest`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`Filing ingestion request failed: ${response.statusText}`);
  }

  return response.json();
}
