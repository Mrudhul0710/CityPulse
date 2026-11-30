import { useEffect, useRef, useState } from "react";
import { aiApi } from "../api/ai.api.js";
import { Button } from "../components/ui/Button.jsx";
import { Input } from "../components/ui/Input.jsx";

const SUGGESTIONS = [
  "What are the quiet hours for noise complaints?",
  "How long until a pothole gets fixed?",
  "How many issues are currently reported?",
];

export function AssistantPage() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hi, I'm the CityPulse assistant. Ask me about municipal policy, or about a specific issue and current stats.",
    },
  ]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState(null);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isSending]);

  async function sendMessage(text) {
    const content = text.trim();
    if (!content || isSending) return;

    setMessages((prev) => [...prev, { role: "user", content }]);
    setInput("");
    setError(null);
    setIsSending(true);

    try {
      const answer = await aiApi.chat(content);
      setMessages((prev) => [...prev, { role: "assistant", content: answer }]);
    } catch (err) {
      // Surface the failure as its own message rather than a silent drop,
      // so it's obvious from the transcript itself what happened -- useful
      // both for you testing it and for anyone watching a demo.
      setError(err.message);
      setMessages((prev) => [
        ...prev,
        { role: "error", content: err.message },
      ]);
    } finally {
      setIsSending(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    sendMessage(input);
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-73px)] max-w-2xl flex-col px-6 py-6">
      <div>
        <h1 className="font-display text-2xl text-ink">CityPulse Assistant</h1>
        <p className="mt-1 text-sm text-slate-muted">
          Backed by Groq + RAG over municipal policy docs, plus live issue lookups.
        </p>
      </div>

      <div className="mt-4 flex-1 space-y-3 overflow-y-auto rounded-md border border-slate-line bg-paper-raised p-4">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${
                m.role === "user"
                  ? "bg-pine text-white"
                  : m.role === "error"
                  ? "bg-brick-light text-brick"
                  : "bg-paper text-ink"
              }`}
            >
              {m.content}
            </div>
          </div>
        ))}
        {isSending && (
          <div className="flex justify-start">
            <div className="rounded-lg bg-paper px-3 py-2 text-sm text-slate-muted">
              Thinking…
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {messages.length <= 1 && (
        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => sendMessage(s)}
              className="rounded-full border border-slate-line px-3 py-1 text-xs text-slate-muted hover:border-pine hover:text-pine"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
        <Input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about policy, an issue, or stats…"
          disabled={isSending}
        />
        <Button type="submit" disabled={isSending || !input.trim()}>
          Send
        </Button>
      </form>

      {error && (
        <p className="mt-2 text-xs text-brick">
          If this keeps happening: confirm the AI service is running on the
          port set in VITE_AI_API_URL, and that GROQ_API_KEY is set in its .env.
        </p>
      )}
    </div>
  );
}
