/**
 * Chat With Data API service.
 */

import apiClient from "@/services/api";
import type { ChatQueryRequest, ChatQueryResponse } from "@/types/chat";

export async function askQuestion(
  datasetId: string,
  question: string,
  useGemini = false,
): Promise<ChatQueryResponse> {
  const body: ChatQueryRequest = { question };
  const { data } = await apiClient.post<ChatQueryResponse>(
    `/datasets/${datasetId}/chat`,
    body,
    { params: { use_gemini: useGemini } },
  );
  return data;
}

export async function fetchChatSuggestions(datasetId: string): Promise<string[]> {
  const { data } = await apiClient.get<string[]>(
    `/datasets/${datasetId}/chat/suggestions`,
  );
  return data;
}
