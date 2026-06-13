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
      content: '¡Bienvenido a **Nexia**! Tecnología que te conecta.\n\nSoy tu asistente impulsado por IA, diseñado para brindarte la mejor experiencia en productos electrónicos.\n\nPara comenzar, por favor indícame tu **número de cédula** y así podré ayudarte con:\n\n• Compras y recomendaciones de productos\n\n• Consultar el estado de tus pedidos\n\n• Soporte técnico\n\n',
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
