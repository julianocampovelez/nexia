import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ChatBubble } from '@/features/chat/components/ChatBubble';
import type { ChatMessage } from '@/features/chat/types';

describe('ChatBubble', () => {
  const baseDate = new Date('2024-06-15T10:30:00');

  const userMessage: ChatMessage = {
    id: '1',
    content: 'Hola, necesito ayuda',
    sender: 'user',
    timestamp: baseDate,
  };

  const agentMessage: ChatMessage = {
    id: '2',
    content: 'Claro, ¿en qué puedo ayudarte?',
    sender: 'agent',
    timestamp: baseDate,
  };

  it('renderiza el contenido del mensaje del usuario', () => {
    render(<ChatBubble message={userMessage} />);
    expect(screen.getByText('Hola, necesito ayuda')).toBeInTheDocument();
  });

  it('renderiza el contenido del mensaje del agente', () => {
    render(<ChatBubble message={agentMessage} />);
    expect(screen.getByText('Claro, ¿en qué puedo ayudarte?')).toBeInTheDocument();
  });

  it('muestra la hora formateada', () => {
    render(<ChatBubble message={userMessage} />);
    // Verifica que el timestamp se renderiza (formato puede variar por locale)
    const timeElement = screen.getByText(/\d{1,2}:\d{2}/);
    expect(timeElement).toBeInTheDocument();
  });

  it('alinea mensajes del usuario a la derecha', () => {
    const { container } = render(<ChatBubble message={userMessage} />);
    const wrapper = container.firstElementChild;
    expect(wrapper?.className).toContain('justify-end');
  });

  it('alinea mensajes del agente a la izquierda', () => {
    const { container } = render(<ChatBubble message={agentMessage} />);
    const wrapper = container.firstElementChild;
    expect(wrapper?.className).toContain('justify-start');
  });

  it('renderiza markdown en mensajes del agente', () => {
    const mdMessage: ChatMessage = {
      id: '3',
      content: '**Negrita** y *cursiva*',
      sender: 'agent',
      timestamp: baseDate,
    };
    render(<ChatBubble message={mdMessage} />);
    expect(screen.getByText('Negrita')).toBeInTheDocument();
  });
});
