import { useEffect, useRef, useState } from "preact/hooks";
import {
  AgentApiError,
  formatAgentUsageLine,
  requestAgentAnswer,
  requestAgentUsage,
  shortenEvidenceId,
  type AgentAnswer,
  type AgentEvidence,
} from "./agent";
import { formatISTDateTime } from "./format";
import { keyOf, type InstrumentRef } from "./store";

interface AgentPanelProps {
  instrument?: InstrumentRef;
  active: boolean;
}

interface SavedAnswer {
  question: string;
  answer: AgentAnswer;
}

const SUGGESTIONS = [
  "Is it overbought?",
  "Summarize the fundamentals",
  "What do recent headlines say?",
  "Key risks from the data",
];
const sessionAnswers = new Map<string, SavedAnswer[]>();

export function AgentPanel({ instrument, active }: AgentPanelProps) {
  const instrumentKey = instrument ? keyOf(instrument) : "";
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<AgentAnswer | null>(null);
  const [history, setHistory] = useState<SavedAnswer[]>([]);
  const [expandedEvidence, setExpandedEvidence] = useState<Set<string>>(() => new Set());
  const [busy, setBusy] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [usageLine, setUsageLine] = useState("");
  const [usageError, setUsageError] = useState("");
  const requestController = useRef<AbortController | null>(null);
  const startedAt = useRef(0);
  const answerHeading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    requestController.current?.abort();
    requestController.current = null;
    setBusy(false);
    setError("");
    setExpandedEvidence(new Set());
    const saved = sessionAnswers.get(instrumentKey) ?? [];
    setHistory(saved);
    const latest = saved[saved.length - 1];
    setQuestion(latest?.question ?? "");
    setAnswer(latest?.answer ?? null);
  }, [instrumentKey]);

  useEffect(() => {
    if (!active) return;
    const controller = new AbortController();
    void loadUsage(controller.signal);
    return () => controller.abort();
  }, [active]);

  useEffect(() => {
    if (!busy) return;
    const timer = window.setInterval(() => {
      setElapsed(Math.floor((Date.now() - startedAt.current) / 1000));
    }, 250);
    return () => window.clearInterval(timer);
  }, [busy]);

  async function loadUsage(signal?: AbortSignal): Promise<void> {
    try {
      const usage = await requestAgentUsage(signal);
      setUsageLine(formatAgentUsageLine(usage));
      setUsageError("");
    } catch (cause) {
      if (cause instanceof DOMException && cause.name === "AbortError") return;
      setUsageLine("");
      setUsageError("AI usage is unavailable.");
    }
  }

  async function submitQuestion(rawQuestion: string): Promise<void> {
    const cleaned = rawQuestion.trim();
    if (!instrument || cleaned.length < 3 || cleaned.length > 300 || busy) return;
    setQuestion(rawQuestion);
    setAnswer(null);
    setError("");
    setBusy(true);
    setElapsed(0);
    startedAt.current = Date.now();
    const controller = new AbortController();
    requestController.current = controller;
    let timedOut = false;
    const timeout = window.setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, 60_000);

    try {
      const result = await requestAgentAnswer(instrument, cleaned, controller.signal);
      setAnswer(result);
      const entries = sessionAnswers.get(instrumentKey) ?? [];
      const next = [
        ...entries.filter((entry) => normalizeQuestion(entry.question) !== normalizeQuestion(cleaned)),
        { question: cleaned, answer: result },
      ].slice(-10);
      sessionAnswers.set(instrumentKey, next);
      setHistory(next);
      window.requestAnimationFrame(() => answerHeading.current?.focus());
      void loadUsage();
    } catch (cause) {
      if (timedOut) {
        setError("The request timed out. Try again.");
      } else if (cause instanceof DOMException && cause.name === "AbortError") {
        return;
      } else {
        setError(messageForError(cause));
      }
    } finally {
      window.clearTimeout(timeout);
      if (requestController.current === controller) {
        requestController.current = null;
        setBusy(false);
      }
    }
  }

  function chooseHistory(entry: SavedAnswer): void {
    setQuestion(entry.question);
    setAnswer(entry.answer);
    setError("");
    setExpandedEvidence(new Set());
    window.requestAnimationFrame(() => answerHeading.current?.focus());
  }

  function toggleEvidence(id: string): void {
    setExpandedEvidence((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  const canSubmit = Boolean(instrument && question.trim().length >= 3 && question.length <= 300);
  const evidenceById = new Map(answer?.evidence.map((item) => [item.id, item]) ?? []);

  return (
    <section class="agent-panel" aria-label="Ask about this stock">
      <h2 class="section-label agent-title">
        ASK ABOUT {instrument?.symbol ?? "A STOCK"}
      </h2>
      <form
        class="agent-form"
        onSubmit={(event) => {
          event.preventDefault();
          void submitQuestion(question);
        }}
      >
        <label class="sr-only" htmlFor="agent-question">
          Question about {instrument?.symbol ?? "the selected stock"}
        </label>
        <textarea
          id="agent-question"
          rows={3}
          maxLength={300}
          value={question}
          placeholder={instrument ? "Ask a research question…" : "Select a stock first"}
          disabled={!instrument || busy}
          aria-describedby="agent-question-count"
          onInput={(event) => setQuestion(event.currentTarget.value)}
          onKeyDown={(event) => {
            if (event.ctrlKey && event.key === "Enter") {
              event.preventDefault();
              void submitQuestion(question);
            }
          }}
        />
        <div class="agent-input-meta">
          <span id="agent-question-count">{question.length} / 300</span>
          <button type="submit" disabled={!canSubmit || busy}>Ask</button>
        </div>
      </form>

      <div class="agent-suggestions" aria-label="Suggested questions">
        {SUGGESTIONS.map((suggestion) => (
          <button
            type="button"
            key={suggestion}
            disabled={!instrument || busy}
            onClick={() => {
              setQuestion(suggestion);
              void submitQuestion(suggestion);
            }}
          >
            {suggestion}
          </button>
        ))}
      </div>

      {busy && (
        <div class="agent-progress" aria-live="polite">
          <span>Gathering data... {elapsed}s</span>
          <button
            type="button"
            onClick={() => requestController.current?.abort()}
          >
            Cancel
          </button>
        </div>
      )}
      {error && <p class="agent-error" role="status">{error}</p>}

      <div class="agent-answer" aria-live="polite">
        {answer && (
          <article>
            <div class="agent-answer-heading">
              <h3 ref={answerHeading} tabIndex={-1}>Research answer</h3>
              {answer.from_cache && <span class="agent-saved">Saved answer</span>}
            </div>
            <p class="agent-summary">{answer.summary}</p>
            {answer.degraded ? (
              <EvidenceList evidence={answer.evidence} />
            ) : (
              <ul class="agent-findings">
                {answer.findings.map((finding, index) => (
                  <li key={`${finding.statement}:${index}`}>
                    <p>{finding.statement}</p>
                    <span class="agent-confidence">{finding.confidence}</span>
                    <div class="agent-evidence-chips">
                      {finding.evidence_ids.map((id) => {
                        const evidence = evidenceById.get(id);
                        return evidence ? (
                          <span key={id}>
                            <button
                              type="button"
                              aria-expanded={expandedEvidence.has(id)}
                              aria-controls={`agent-evidence-${id}`}
                              onClick={() => toggleEvidence(id)}
                            >
                              {shortenEvidenceId(id)}
                            </button>
                            {expandedEvidence.has(id) && (
                              <EvidenceDetails evidence={evidence} id={`agent-evidence-${id}`} />
                            )}
                          </span>
                        ) : null;
                      })}
                    </div>
                  </li>
                ))}
              </ul>
            )}
            <p class="agent-tool-meta">
              Tools: {answer.tools_used.join(", ") || "none"} · Model calls: {answer.model_calls}
              {" · via "}{answer.providers_used.join(" + ") || "unavailable"}
            </p>
            {answer.limitations.length > 0 && (
              <ul class="agent-limitations">
                {answer.limitations.map((item, index) => <li key={`${item}:${index}`}>{item}</li>)}
              </ul>
            )}
            <p class="agent-disclaimer">{answer.disclaimer}</p>
          </article>
        )}
      </div>

      {history.length > 0 && (
        <nav class="agent-history" aria-label={`Recent questions about ${instrument?.symbol ?? "stock"}`}>
          <span class="agent-small-label">Recent questions</span>
          {history.slice().reverse().map((entry, index) => (
            <button type="button" key={`${entry.question}:${index}`} onClick={() => chooseHistory(entry)}>
              {entry.question}
            </button>
          ))}
        </nav>
      )}

      <p class="agent-usage" aria-live="polite">{usageLine || usageError}</p>
    </section>
  );
}

function EvidenceList({ evidence }: { evidence: AgentEvidence[] }) {
  return (
    <ul class="agent-degraded-evidence" aria-label="Evidence gathered">
      {evidence.map((item) => (
        <li key={item.id}>
          <EvidenceDetails evidence={item} />
        </li>
      ))}
    </ul>
  );
}

function EvidenceDetails({ evidence, id }: { evidence: AgentEvidence; id?: string }) {
  return (
    <div class="agent-evidence-details" id={id}>
      <p>{evidence.summary}</p>
      <small>
        {evidence.source_provider} · As of {formatISTDateTime(evidence.as_of)} IST · Retrieved{" "}
        {formatISTDateTime(evidence.retrieved_at)} IST
      </small>
    </div>
  );
}

function messageForError(cause: unknown): string {
  if (cause instanceof AgentApiError) {
    if (cause.status === 429) return "The agent is busy, try again in a moment";
    if (cause.status === 503) return cause.detail || "The research agent is unavailable.";
    if (cause.status === 504) return "The request timed out. Try again.";
  }
  if (cause instanceof TypeError) return "Could not connect to the research service.";
  return "The research service could not answer right now.";
}

function normalizeQuestion(question: string): string {
  return question.trim().replace(/\s+/g, " ").toLocaleLowerCase();
}
