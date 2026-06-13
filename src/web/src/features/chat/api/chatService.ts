import { apiClient } from '@/shared/api/apiClient';
import type { ChatMessageRequest, ChatMessageResponse, ChatApiResponse } from '../types';

export const chatService = {
  /**
   * Envía un mensaje al agente y retorna la respuesta.
   * POST /api/v1/chat/{id}
   */
  sendMessage: async (
    id: string,
    message: ChatMessageRequest,
  ): Promise<ChatMessageResponse> => {
    const response = await apiClient.post<ChatApiResponse>(
      `/chat/${id}`,
      message,
    );
    return response.data.message;
  },
};
