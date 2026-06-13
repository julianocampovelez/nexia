import { type FC, useEffect, useRef, useState } from 'react';
import { Send } from 'lucide-react';

interface ChatInputProps {
  onSend: (message: string) => void;
  disabled?: boolean;
}

export const ChatInput: FC<ChatInputProps> = ({ onSend, disabled = false }) => {
  const [message, setMessage] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  const trimmed = message.trim();
  const isDisabled = disabled || trimmed.length === 0;

  // Auto-focus when input becomes enabled (agent finished responding)
  useEffect(() => {
    if (!disabled) {
      inputRef.current?.focus();
    }
  }, [disabled]);

  const handleSend = () => {
    if (isDisabled) return;
    onSend(trimmed);
    setMessage('');
  };

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        handleSend();
      }}
      className="border-t border-hairline-soft bg-canvas px-4 py-3 sm:px-6 sm:py-4"
      aria-label="Formulario de mensaje"
    >
      <div className="flex items-center gap-3 max-w-[900px] mx-auto">
        <div className="flex-1 relative">
          <label htmlFor="chat-message-input" className="sr-only">
            Escribe tu mensaje
          </label>
          <input
            ref={inputRef}
            id="chat-message-input"
            type="text"
            placeholder="Escribe tu mensaje..."
            autoComplete="off"
            disabled={disabled}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            className="w-full px-5 py-3 bg-soft-cloud text-ink text-[16px] leading-[1.5] rounded-full border-0 outline-none placeholder:text-mute focus:ring-2 focus:ring-ink/10 transition-shadow duration-200 disabled:opacity-50"
          />
        </div>
        <button
          type="submit"
          disabled={isDisabled}
          aria-label="Enviar mensaje"
          className="flex items-center justify-center w-[48px] h-[48px] rounded-full bg-ink text-on-primary transition-all duration-200 hover:scale-105 active:scale-95 disabled:opacity-50 disabled:hover:scale-100 animate-pulse-glow cursor-pointer disabled:cursor-default"
        >
          <Send size={20} aria-hidden="true" />
        </button>
      </div>
    </form>
  );
};
