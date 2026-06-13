import type { FC } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { messageInputSchema, type MessageInput } from '../schemas';

interface ChatInputProps {
  onSend: (message: string) => void;
  disabled?: boolean;
}

export const ChatInput: FC<ChatInputProps> = ({ onSend, disabled = false }) => {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<MessageInput>({
    resolver: zodResolver(messageInputSchema),
  });

  const onSubmit = (data: MessageInput) => {
    onSend(data.message.trim());
    reset();
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="border-t border-hairline-soft bg-canvas px-4 py-3 sm:px-6 sm:py-4"
      aria-label="Formulario de mensaje"
    >
      <div className="flex items-center gap-3 max-w-[900px] mx-auto">
        <div className="flex-1 relative">
          <label htmlFor="chat-message-input" className="sr-only">
            Escribe tu mensaje
          </label>
          <input
            id="chat-message-input"
            type="text"
            placeholder="Escribe tu mensaje..."
            autoComplete="off"
            disabled={disabled}
            className="w-full px-5 py-3 bg-soft-cloud text-ink text-[16px] leading-[1.5] rounded-full border-0 outline-none placeholder:text-mute focus:ring-2 focus:ring-ink/10 transition-shadow duration-200 disabled:opacity-50"
            {...register('message')}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSubmit(onSubmit)();
              }
            }}
          />
          {errors.message && (
            <span
              className="absolute -bottom-5 left-5 text-[12px] text-sale"
              role="alert"
            >
              {errors.message.message}
            </span>
          )}
        </div>
        <button
          type="submit"
          disabled={disabled}
          aria-label="Enviar mensaje"
          className="flex items-center justify-center w-[48px] h-[48px] rounded-full bg-ink text-on-primary transition-all duration-200 hover:scale-105 active:scale-95 disabled:opacity-50 disabled:hover:scale-100 animate-pulse-glow"
        >
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M22 2L11 13" />
            <path d="M22 2L15 22L11 13L2 9L22 2Z" />
          </svg>
        </button>
      </div>
    </form>
  );
};
