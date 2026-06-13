import { useState, useCallback, useRef } from 'react';
import type { ChatMessage, ChatMessageRequest } from '../types';
import { chatService } from '../api/chatService';

function generateUUID(): string {
  return crypto.randomUUID();
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: generateUUID(),
      content: 'Bienvenido a Nexia. Soy tu asistente de compras inteligente. En qué puedo ayudarte hoy?',
      sender: 'agent',
      timestamp: new Date(),
    },
  ]);
  const [isTyping, setIsTyping] = useState(false);
  const conversationIdRef = useRef(generateUUID());

  const sendMessage = useCallback(async (content: string) => {
    const now = new Date();
    const userMessage: ChatMessage = {
      id: generateUUID(),
      content,
      sender: 'user',
      timestamp: now,
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsTyping(true);

    const request: ChatMessageRequest = {
      id: userMessage.id,
      content: userMessage.content,
      sender: 'user',
      timestamp: now.toISOString(),
    };

    try {
      const response = await chatService.sendMessage(
        conversationIdRef.current,
        request,
      );

      const agentMessage: ChatMessage = {
        id: response.id,
        content: response.content,
        sender: 'agent',
        timestamp: new Date(response.timestamp),
      };

      setMessages((prev) => [...prev, agentMessage]);
    } catch {
      // Fallback: respuesta local si el backend no está disponible
      const fallbackMessage: ChatMessage = {
        id: generateUUID(),
        content: 'Lo siento, no pude conectar con el servidor. Por favor intenta de nuevo en unos momentos.',
        sender: 'agent',
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, fallbackMessage]);
    } finally {
      setIsTyping(false);
    }
  }, []);

  return { messages, isTyping, sendMessage };
}
