import { useEffect, useState } from "react";

type ServiceStatus = "checking" | "ready" | "unavailable" | "unreachable";

const statusText: Record<ServiceStatus, string> = {
  checking: "Checking the service…",
  ready: "Service ready",
  unavailable: "Database unavailable",
  unreachable: "Could not reach the service",
};

async function readStatus(signal: AbortSignal): Promise<ServiceStatus> {
  const response = await fetch("/readyz", { cache: "no-store", signal });
  const body: unknown = await response.json();

  if (typeof body === "object" && body !== null && "status" in body) {
    if (response.ok && body.status === "ready") return "ready";
    if (response.status === 503 && body.status === "unavailable") {
      return "unavailable";
    }
  }
  return "unreachable";
}

export function App() {
  const [status, setStatus] = useState<ServiceStatus>("checking");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(7000)]);

    async function checkStatus() {
      try {
        const result = await readStatus(signal);
        if (!controller.signal.aborted) setStatus(result);
      } catch {
        if (!controller.signal.aborted) setStatus("unreachable");
      }
    }

    void checkStatus();
    return () => controller.abort();
  }, [attempt]);

  return (
    <main>
      <h1>UK Higher Education Intelligence Platform</h1>
      <section aria-labelledby="service-heading">
        <h2 id="service-heading">Service status</h2>
        <p role="status" data-status={status}>{statusText[status]}</p>
        <button
          type="button"
          disabled={status === "checking"}
          onClick={() => {
            setStatus("checking");
            setAttempt((current) => current + 1);
          }}
        >
          Check again
        </button>
      </section>
    </main>
  );
}
