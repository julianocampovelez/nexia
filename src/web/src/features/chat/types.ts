/**
 * Tipos del dominio chat.
 *
 * Mantienen consistencia con los schemas del backend:
 * - MessageRequest (backend) ↔ ChatMessageRequest (frontend)
 * - MessageResponse (backend) ↔ ChatMessageResponse (frontend)
 */

export interface ChatMessage {
  id: string;
  content: string;
  sender: 'user' | 'agent';
  timestamp: Date;
}

export interface ChatState {
  messages: ChatMessage[];
  isTyping: boolean;
  isConnected: boolean;
}

/**
 * Esquema de envío al backend.
 * Corresponde a MessageRequest en el backend.
 */
export interface ChatMessageRequest {
  id: string;
  content: string;
  sender: 'user';
  timestamp: string; // ISO 8601
}

/**
 * Esquema de respuesta del backend.
 * Corresponde a MessageResponse en el backend.
 */
export interface ChatMessageResponse {
  id: string;
  content: string;
  sender: 'agent';
  timestamp: string; // ISO 8601
}

/**
 * Respuesta completa del endpoint POST /api/v1/chat/{id}
 * Corresponde a ChatResponse en el backend.
 */
export interface ChatApiResponse {
  message: ChatMessageResponse;
}
