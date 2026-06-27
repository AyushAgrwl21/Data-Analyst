/**
 * Chat With Data hooks.
 */

import { useMutation } from "@tanstack/react-query";
import { useCallback, useState } from "react";

import { askQuestion } from "@/services/chatApi";
import type { ChatMessage } from "@/types/chat";

function createMessageId(): string {
  return crypto.randomUUID();
}

export function useChat(datasetId: string | undefined) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  const mutation = useMutation({
    mutationFn: (question: string) => askQuestion(datasetId!, question, false),
    onSuccess: (response, question) => {
      const assistantMessage: ChatMessage = {
        id: createMessageId(),
        role: "assistant",
        content: response.answer,
        response,
        createdAt: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMessage]);
    },
  });

  const sendMessage = useCallback(
    async (question: string) => {
      if (!datasetId || !question.trim()) return;

      const userMessage: ChatMessage = {
        id: createMessageId(),
        role: "user",
        content: question.trim(),
        createdAt: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMessage]);

      await mutation.mutateAsync(question.trim());
    },
    [datasetId, mutation],
  );

  const clearMessages = useCallback(() => setMessages([]), []);

  return {
    messages,
    sendMessage,
    clearMessages,
    isLoading: mutation.isPending,
    error: mutation.error,
  };
}
