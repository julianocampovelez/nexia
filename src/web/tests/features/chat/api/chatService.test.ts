import { describe, it, expect, vi, beforeEach } from 'vitest';
import { chatService } from '@/features/chat/api/chatService';
import { apiClient } from '@/shared/api/apiClient';
import type { ChatMessageRequest } from '@/features/chat/types';

vi.mock('@/shared/api/apiClient', () => ({
  apiClient: {
    post: vi.fn(),
  },
}));

describe('chatService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('sendMessage', () => {
    it('envía un POST a /chat/{id} con el mensaje', async () => {
      const mockResponse = {
        data: {
          message: {
            id: 'resp-1',
            content: 'Hola, ¿en qué puedo ayudarte?',
            sender: 'agent' as const,
            timestamp: '2024-01-01T12:00:00.000Z',
          },
        },
      };
      vi.mocked(apiClient.post).mockResolvedValue(mockResponse);

      const request: ChatMessageRequest = {
        id: 'msg-1',
        content: 'Hola',
        sender: 'user',
        timestamp: '2024-01-01T11:59:00.000Z',
      };

      const result = await chatService.sendMessage('conv-123', request);

      expect(apiClient.post).toHaveBeenCalledWith('/chat/conv-123', request);
      expect(result).toEqual(mockResponse.data.message);
    });

    it('propaga errores del apiClient', async () => {
      vi.mocked(apiClient.post).mockRejectedValue(new Error('Network Error'));

      const request: ChatMessageRequest = {
        id: 'msg-2',
        content: 'Test',
        sender: 'user',
        timestamp: '2024-01-01T12:00:00.000Z',
      };

      await expect(chatService.sendMessage('conv-456', request)).rejects.toThrow('Network Error');
    });
  });
});
