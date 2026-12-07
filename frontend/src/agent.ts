import type { InstrumentRef } from "./store";

export type AgentConfidence = "low" | "medium" | "high";

export interface AgentEvidence {
  id: string;
  kind: string;
  summary: string;
  source_provider: string;
  as_of: string;
  retrieved_at: string;
}

export interface AgentFinding {
  statement: string;
  confidence: AgentConfidence;
  evidence_ids: string[];
}

export interface AgentAnswer {
  summary: string;
  findings: AgentFinding[];
  evidence: AgentEvidence[];
  tools_used: string[];
  model_calls: number;
  providers_used: string[];
  limitations: string[];
  degraded: boolean;
  from_cache: boolean;
  disclaimer: string;
}

export interface ProviderUsage {
  requests: number;
  input_tokens: number;
  output_tokens: number;
  limit: number;
  remaining: number;
}

export interface AgentUsage {
  providers: {
    gemini: ProviderUsage;
    groq: ProviderUsage;
  };
}

export class AgentApiError extends Error {
  readonly status: number;
  readonly detail?: string;

  constructor(status: number, detail?: string) {
    super(`Agent request failed (${status}).`);
    this.status = status;
    this.detail = detail;
  }
}

export function parseAgentAnswer(value: unknown): AgentAnswer | null {
  if (
    !isRecord(value) ||
    !isNonEmptyString(value.summary) ||
    !Array.isArray(value.findings) ||
    !Array.isArray(value.evidence) ||
    !isStringArray(value.tools_used) ||
    !isNonNegativeInteger(value.model_calls) ||
    !isStringArray(value.providers_used) ||
    !isStringArray(value.limitations) ||
    typeof value.degraded !== "boolean" ||
    typeof value.from_cache !== "boolean" ||
    !isNonEmptyString(value.disclaimer)
  ) {
    return null;
  }

  const findings = value.findings.filter(isAgentFinding);
  const evidence = value.evidence.filter(isAgentEvidence);
  if (
    findings.length !== value.findings.length ||
    evidence.length !== value.evidence.length ||
    (!value.degraded && findings.length === 0)
  ) {
    return null;
  }
  const evidenceIds = new Set(evidence.map((item) => item.id));
  if (findings.some((finding) => finding.evidence_ids.some((id) => !evidenceIds.has(id)))) {
    return null;
  }

  return {
    summary: value.summary,
    findings,
    evidence,
    tools_used: value.tools_used,
    model_calls: value.model_calls,
    providers_used: value.providers_used,
    limitations: value.limitations,
    degraded: value.degraded,
    from_cache: value.from_cache,
    disclaimer: value.disclaimer,
  };
}

export function parseAgentUsage(value: unknown): AgentUsage | null {
  if (!isRecord(value) || !isRecord(value.providers)) return null;
  const gemini = parseProviderUsage(value.providers.gemini);
  const groq = parseProviderUsage(value.providers.groq);
  return gemini && groq ? { providers: { gemini, groq } } : null;
}

export function shortenEvidenceId(id: string): string {
  return id.slice(0, 6);
}

export function formatAgentUsageLine(usage: AgentUsage): string {
  const { gemini, groq } = usage.providers;
  return `AI requests today: gemini ${gemini.requests} / ${gemini.limit} · groq ${groq.requests} / ${groq.limit}`;
}

export async function requestAgentAnswer(
  instrument: InstrumentRef,
  question: string,
  signal: AbortSignal,
): Promise<AgentAnswer> {
  const response = await fetch("/api/v1/agent/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      exchange: instrument.exchange,
      symbol: instrument.symbol,
      question,
    }),
    signal,
  });
  if (!response.ok) {
    throw new AgentApiError(response.status, await problemDetail(response));
  }
  const answer = parseAgentAnswer(await response.json());
  if (!answer) throw new Error("Agent answer was invalid.");
  return answer;
}

export async function requestAgentUsage(signal?: AbortSignal): Promise<AgentUsage> {
  const response = await fetch("/api/v1/agent/usage", { signal });
  if (!response.ok) {
    throw new AgentApiError(response.status, await problemDetail(response));
  }
  const usage = parseAgentUsage(await response.json());
  if (!usage) throw new Error("Agent usage response was invalid.");
  return usage;
}

async function problemDetail(response: Response): Promise<string | undefined> {
  try {
    const body: unknown = await response.json();
    return isRecord(body) && typeof body.detail === "string" ? body.detail : undefined;
  } catch {
    return undefined;
  }
}

function parseProviderUsage(value: unknown): ProviderUsage | null {
  if (
    !isRecord(value) ||
    !isNonNegativeInteger(value.requests) ||
    !isNonNegativeInteger(value.input_tokens) ||
    !isNonNegativeInteger(value.output_tokens) ||
    !isNonNegativeInteger(value.limit) ||
    !isNonNegativeInteger(value.remaining)
  ) {
    return null;
  }
  return {
    requests: value.requests,
    input_tokens: value.input_tokens,
    output_tokens: value.output_tokens,
    limit: value.limit,
    remaining: value.remaining,
  };
}

function isAgentFinding(value: unknown): value is AgentFinding {
  return (
    isRecord(value) &&
    isNonEmptyString(value.statement) &&
    (value.confidence === "low" || value.confidence === "medium" || value.confidence === "high") &&
    isStringArray(value.evidence_ids) &&
    value.evidence_ids.length > 0
  );
}

function isAgentEvidence(value: unknown): value is AgentEvidence {
  return (
    isRecord(value) &&
    isNonEmptyString(value.id) &&
    isNonEmptyString(value.kind) &&
    isNonEmptyString(value.summary) &&
    isNonEmptyString(value.source_provider) &&
    isValidDateTime(value.as_of) &&
    isValidDateTime(value.retrieved_at)
  );
}

function isValidDateTime(value: unknown): value is string {
  return typeof value === "string" && value.trim() !== "" && !Number.isNaN(Date.parse(value));
}

function isNonEmptyString(value: unknown): value is string {
  return typeof value === "string" && value.trim() !== "";
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}

function isNonNegativeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}
