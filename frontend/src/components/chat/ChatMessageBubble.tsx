/**
 * Chat message bubble.
 */

import { Bot, User } from "lucide-react";

import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";

interface ChatMessageBubbleProps {
  message: ChatMessage;
}

export function ChatMessageBubble({ message }: ChatMessageBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div className={cn("flex gap-3", isUser ? "flex-row-reverse" : "flex-row")}>
      <div
        className={cn(
          "flex h-9 w-9 shrink-0 items-center justify-center rounded-xl shadow-sm",
          isUser
            ? "bg-gradient-to-br from-violet-600 to-indigo-600 text-white"
            : "bg-muted/80 text-muted-foreground",
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>
      <div
        className={cn(
          "max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed sm:max-w-[75%]",
          isUser
            ? "rounded-tr-sm bg-gradient-to-br from-violet-600 to-indigo-600 text-white shadow-glow-sm"
            : "glass-panel rounded-tl-sm text-foreground",
        )}
      >
        <p className="whitespace-pre-wrap">{message.content}</p>
        {message.response && (
          <details className="mt-3 text-xs opacity-80">
            <summary className="cursor-pointer select-none transition-opacity hover:opacity-100">
              Query details
            </summary>
            <pre className="mt-2 overflow-x-auto rounded-lg bg-background/50 p-2 text-[11px]">
              {JSON.stringify(message.response.data.slice(0, 5), null, 2)}
            </pre>
          </details>
        )}
      </div>
    </div>
  );
}
