import { useRef, useState } from "react";
import {
  ArrowUp,
  CodeXml,
  Lightbulb,
  LoaderCircle,
  NotebookPen,
  Telescope,
} from "lucide-react";

const prompts = [
  {
    icon: Lightbulb,
    label: "Brainstorm",
    text: "Suggest five unexpected ideas for a weekend project.",
  },
  {
    icon: NotebookPen,
    label: "Write",
    text: "Help me write a short introduction for my portfolio. Ask me three questions first.",
  },
  {
    icon: CodeXml,
    label: "Code",
    text: "Show me how to build a small interactive clock with TypeScript 7 and ES modules.",
  },
  {
    icon: Telescope,
    label: "Explore",
    text: "Why does the night sky look different in each season?",
  },
];

// A family of curves, drawn once and recolored by the current theme.
const artwork = (
  <svg viewBox="0 -18 400 200" className="art" aria-hidden="true">
    {Array.from({ length: 56 }, (_, i) => {
      const t = (1 - Math.cos((i / 55) * Math.PI)) / 2;
      return (
        <path
          key={t}
          d={`M 5 83
              C ${95 - 55 * t} ${124 - 96 * t}, ${131 - 90 * t} ${-95 + 358 * t}, ${160 + 70 * t} ${90 - 25 * t}
              S ${320 + 28 * t} ${67 + 125 * t}, 395 75`}
        />
      );
    })}
  </svg>
);

type WelcomeProps = {
  hidden: boolean;
  unavailable: boolean;
  ready: boolean;
  onSend: (text: string) => Promise<void>;
};

export function Welcome({ hidden, unavailable, ready, onSend }: WelcomeProps) {
  const input = useRef<HTMLTextAreaElement>(null);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);

  async function send() {
    if (!ready || sending || !text.trim()) return;
    setSending(true);
    setFailed(false);
    try {
      await onSend(text.trim());
    } catch {
      setFailed(true);
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="welcome" hidden={hidden}>
      {artwork}
      <h1>How can I help you today?</h1>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void send();
        }}
      >
        <textarea
          ref={input}
          // biome-ignore lint/a11y/noAutofocus: Each new chat starts ready for typing.
          autoFocus
          aria-label="Message"
          placeholder="Ask anything"
          rows={1}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            // Safari can fire compositionend before the IME's Enter keydown (229).
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing &&
              event.nativeEvent.keyCode !== 229
            ) {
              event.preventDefault();
              void send();
            }
          }}
        />
        <button
          type="submit"
          aria-label="Send message"
          disabled={!ready || sending || !text.trim()}
        >
          {sending || !ready ? (
            <LoaderCircle className="loading" />
          ) : (
            <ArrowUp />
          )}
        </button>
      </form>
      <div className="prompts">
        {prompts.map(({ icon: Icon, label, text }) => (
          <button
            type="button"
            key={label}
            onClick={() => {
              setText(text);
              input.current?.focus();
            }}
          >
            <Icon /> {label}
          </button>
        ))}
      </div>
      {(failed || unavailable) && (
        <p role="alert">
          Couldn’t reach the chat server. Check that the backend is running.
        </p>
      )}
    </section>
  );
}
