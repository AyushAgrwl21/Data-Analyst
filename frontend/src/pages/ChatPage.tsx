/**
 * Chat page — conversational interface for dataset Q&A.
 */

import { useEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";

import { useQuery } from "@tanstack/react-query";
import { Bot, MessageSquare } from "lucide-react";

import { ChatInput } from "@/components/chat/ChatInput";
import { ChatMessageBubble } from "@/components/chat/ChatMessageBubble";
import { DatasetGuard } from "@/components/common/DatasetGuard";
import { QueryError } from "@/components/common/ErrorAlert";
import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { useChat } from "@/hooks/useChat";
import { fetchChatSuggestions } from "@/services/chatApi";
import { useAppStore } from "@/store/appStore";

function TypingIndicator() {
  return (
    <div className="flex items-start gap-3 animate-fade-up">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500/30 to-indigo-500/20">
        <Bot className="h-4 w-4 text-primary" />
      </div>
      <div className="glass-panel rounded-2xl rounded-tl-sm px-4 py-3">
        <div className="flex gap-1.5">
          {[0, 1, 2].map((i) => (
            <span
              key={i}
              className="h-2 w-2 animate-pulse rounded-full bg-primary/60"
              style={{ animationDelay: `${i * 150}ms` }}
            />
          ))}
        </div>
      </div>
    </div>
  );
}

export function ChatPage() {
  const { datasetId } = useParams<{ datasetId: string }>();
  const activeDataset = useAppStore((s) => s.activeDataset);
  const { messages, sendMessage, isLoading, error } = useChat(datasetId);
  const scrollRef = useRef<HTMLDivElement>(null);

  const suggestionsQuery = useQuery({
    queryKey: ["chat-suggestions", datasetId],
    queryFn: () => fetchChatSuggestions(datasetId!),
    enabled: Boolean(datasetId),
  });

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isLoading]);

  const handleSend = async (question: string) => {
    try {
      await sendMessage(question);
    } catch (err) {
      toast.error("Question failed", {
        description: err instanceof Error ? err.message : "Could not process question.",
      });
    }
  };

  return (
    <DatasetGuard>
      <div className="mx-auto flex h-[calc(100vh-8rem)] max-w-4xl flex-col">
        <PageHeader
          badge="Chat with Data"
          title="Ask anything"
          description={`Natural-language questions about ${activeDataset?.filename ?? "your dataset"}.`}
          className="mb-6 shrink-0"
        />

        <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-2xl border border-white/[0.08] bg-card/50 shadow-glass backdrop-blur-xl">
          <div ref={scrollRef} className="flex-1 space-y-5 overflow-y-auto p-4 sm:p-6">
            {messages.length === 0 && !isLoading && (
              <EmptyState
                icon={MessageSquare}
                title="Start a conversation"
                description="Ask a question using your dataset's column names, or pick a suggestion below."
                className="border-0 bg-transparent py-8"
              />
            )}

            {messages.map((message, index) => (
              <div key={message.id} className="animate-fade-up" style={{ animationDelay: `${index * 30}ms` }}>
                <ChatMessageBubble message={message} />
              </div>
            ))}

            {isLoading && <TypingIndicator />}

            {error && !isLoading && <QueryError error={error} />}
          </div>

          <ChatInput
            onSend={(q) => void handleSend(q)}
            isLoading={isLoading}
            {...(suggestionsQuery.data ? { suggestedQuestions: suggestionsQuery.data } : {})}
          />
        </div>
      </div>
    </DatasetGuard>
  );
}
