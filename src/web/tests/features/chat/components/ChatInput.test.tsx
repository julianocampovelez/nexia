import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ChatInput } from '@/features/chat/components/ChatInput';

describe('ChatInput', () => {
  it('renderiza el input y el botón de envío', () => {
    render(<ChatInput onSend={vi.fn()} />);

    expect(screen.getByLabelText('Escribe tu mensaje')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Enviar mensaje' })).toBeInTheDocument();
  });

  it('el botón está deshabilitado cuando el input está vacío', () => {
    render(<ChatInput onSend={vi.fn()} />);

    const button = screen.getByRole('button', { name: 'Enviar mensaje' });
    expect(button).toBeDisabled();
  });

  it('el botón se habilita cuando hay texto', async () => {
    const user = userEvent.setup();
    render(<ChatInput onSend={vi.fn()} />);

    const input = screen.getByLabelText('Escribe tu mensaje');
    await user.type(input, 'Hola');

    const button = screen.getByRole('button', { name: 'Enviar mensaje' });
    expect(button).toBeEnabled();
  });

  it('el botón permanece deshabilitado con solo espacios', async () => {
    const user = userEvent.setup();
    render(<ChatInput onSend={vi.fn()} />);

    const input = screen.getByLabelText('Escribe tu mensaje');
    await user.type(input, '   ');

    const button = screen.getByRole('button', { name: 'Enviar mensaje' });
    expect(button).toBeDisabled();
  });

  it('llama onSend con el mensaje trimmeado y limpia el input', async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(<ChatInput onSend={onSend} />);

    const input = screen.getByLabelText('Escribe tu mensaje');
    await user.type(input, '  Hola mundo  ');
    await user.click(screen.getByRole('button', { name: 'Enviar mensaje' }));

    expect(onSend).toHaveBeenCalledWith('Hola mundo');
    expect(input).toHaveValue('');
  });

  it('envía el mensaje con Enter', async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(<ChatInput onSend={onSend} />);

    const input = screen.getByLabelText('Escribe tu mensaje');
    await user.type(input, 'Mensaje con Enter{Enter}');

    expect(onSend).toHaveBeenCalledWith('Mensaje con Enter');
  });

  it('no envía con Shift+Enter', async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(<ChatInput onSend={onSend} />);

    const input = screen.getByLabelText('Escribe tu mensaje');
    await user.type(input, 'Mensaje');

    // Usar fireEvent para simular Shift+Enter sin que dispare el submit nativo del form
    fireEvent.keyDown(input, { key: 'Enter', shiftKey: true });

    expect(onSend).not.toHaveBeenCalled();
  });

  it('el input se deshabilita cuando disabled=true', () => {
    render(<ChatInput onSend={vi.fn()} disabled />);

    const input = screen.getByLabelText('Escribe tu mensaje');
    expect(input).toBeDisabled();
  });

  it('el botón se deshabilita cuando disabled=true incluso con texto', async () => {
    const user = userEvent.setup();
    const { rerender } = render(<ChatInput onSend={vi.fn()} />);

    const input = screen.getByLabelText('Escribe tu mensaje');
    await user.type(input, 'Texto');

    rerender(<ChatInput onSend={vi.fn()} disabled />);

    const button = screen.getByRole('button', { name: 'Enviar mensaje' });
    expect(button).toBeDisabled();
  });
});
