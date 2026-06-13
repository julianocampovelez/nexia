import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useChat } from '@/features/chat/hooks/useChat';
import { chatService } from '@/features/chat/api/chatService';

vi.mock('@/features/chat/api/chatService', () => ({
  chatService: {
    sendMessage: vi.fn(),
  },
}));

// Mock crypto.randomUUID
vi.stubGlobal('crypto', {
  randomUUID: () => 'mock-uuid-' + Math.random().toString(36).slice(2, 9),
});

describe('useChat', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('inicia con un mensaje de bienvenida del agente', () => {
    const { result } = renderHook(() => useChat());

    expect(result.current.messages).toHaveLength(1);
    expect(result.current.messages[0].sender).toBe('agent');
    expect(result.current.messages[0].content).toContain('Nexia');
  });

  it('inicia sin estar escribiendo', () => {
    const { result } = renderHook(() => useChat());
    expect(result.current.isTyping).toBe(false);
  });

  it('agrega el mensaje del usuario al enviar', async () => {
    vi.mocked(chatService.sendMessage).mockResolvedValue({
      id: 'agent-1',
      content: 'Respuesta',
      sender: 'agent',
      timestamp: new Date().toISOString(),
    });

    const { result } = renderHook(() => useChat());

    await act(async () => {
      await result.current.sendMessage('Hola');
    });

    const userMsg = result.current.messages.find(
      (m) => m.sender === 'user' && m.content === 'Hola'
    );
    expect(userMsg).toBeDefined();
  });

  it('agrega la respuesta del agente tras el envío exitoso', async () => {
    vi.mocked(chatService.sendMessage).mockResolvedValue({
      id: 'agent-1',
      content: '¿En qué puedo ayudarte?',
      sender: 'agent',
      timestamp: new Date().toISOString(),
    });

    const { result } = renderHook(() => useChat());

    await act(async () => {
      await result.current.sendMessage('Hola');
    });

    const agentMsg = result.current.messages.find(
      (m) => m.content === '¿En qué puedo ayudarte?'
    );
    expect(agentMsg).toBeDefined();
    expect(agentMsg?.sender).toBe('agent');
  });

  it('muestra mensaje de fallback cuando el servicio falla', async () => {
    vi.mocked(chatService.sendMessage).mockRejectedValue(new Error('Network'));

    const { result } = renderHook(() => useChat());

    await act(async () => {
      await result.current.sendMessage('Hola');
    });

    const fallback = result.current.messages.find((m) =>
      m.content.includes('no pude conectar')
    );
    expect(fallback).toBeDefined();
    expect(fallback?.sender).toBe('agent');
  });

  it('isTyping vuelve a false tras respuesta exitosa', async () => {
    vi.mocked(chatService.sendMessage).mockResolvedValue({
      id: 'agent-1',
      content: 'Ok',
      sender: 'agent',
      timestamp: new Date().toISOString(),
    });

    const { result } = renderHook(() => useChat());

    await act(async () => {
      await result.current.sendMessage('Test');
    });

    expect(result.current.isTyping).toBe(false);
  });

  it('isTyping vuelve a false tras error', async () => {
    vi.mocked(chatService.sendMessage).mockRejectedValue(new Error('Fail'));

    const { result } = renderHook(() => useChat());

    await act(async () => {
      await result.current.sendMessage('Test');
    });

    expect(result.current.isTyping).toBe(false);
  });
});
