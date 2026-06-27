/**
 * Chat input with suggested questions.
 */

import { Send, Sparkles } from "lucide-react";
import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const DEFAULT_SUGGESTIONS = [
  "Summarize the numeric columns.",
  "Find anomalies in the data.",
  "Show the first 10 rows.",
];

interface ChatInputProps {
  onSend: (question: string) => void;
  isLoading: boolean;
  disabled?: boolean;
  suggestedQuestions?: string[];
}

export function ChatInput({
  onSend,
  isLoading,
  disabled,
  suggestedQuestions = DEFAULT_SUGGESTIONS,
}: ChatInputProps) {
  const [question, setQuestion] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!question.trim() || isLoading) return;
    onSend(question);
    setQuestion("");
  };

  return (
    <div className="space-y-3 border-t border-white/[0.06] bg-card/80 p-4 backdrop-blur-xl">
      {suggestedQuestions.length > 0 && (
        <div className="flex flex-wrap gap-2">
          <span className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
            <Sparkles className="h-3 w-3 text-primary" />
            Suggestions
          </span>
          {suggestedQuestions.map((q) => (
            <button
              key={q}
              type="button"
              disabled={isLoading || disabled}
              onClick={() => onSend(q)}
              className="rounded-full border border-white/10 bg-muted/40 px-3 py-1.5 text-xs text-muted-foreground transition-all duration-200 hover:border-primary/40 hover:bg-primary/10 hover:text-foreground disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>
      )}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <Input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about your data…"
          disabled={isLoading || disabled}
          aria-label="Chat question"
          className="rounded-xl border-white/10 bg-background/60 focus-visible:ring-primary/50"
        />
        <Button
          type="submit"
          disabled={isLoading || disabled || !question.trim()}
          size="icon"
          className="shrink-0 rounded-xl"
        >
          <Send className="h-4 w-4" />
          <span className="sr-only">Send</span>
        </Button>
      </form>
    </div>
  );
}
