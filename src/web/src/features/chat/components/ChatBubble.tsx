import type { FC } from 'react';
import { cn } from '@/shared/lib/cn';
import type { ChatMessage } from '../types';

interface ChatBubbleProps {
  message: ChatMessage;
}

export const ChatBubble: FC<ChatBubbleProps> = ({ message }) => {
  const isAgent = message.sender === 'agent';

  return (
    <div
      className={cn(
        'flex animate-slide-up',
        isAgent ? 'justify-start' : 'justify-end'
      )}
    >
      <div
        className={cn(
          'max-w-[80%] px-5 py-3 text-[16px] leading-[1.5]',
          isAgent
            ? 'bg-soft-cloud text-ink rounded-[20px] rounded-tl-[4px]'
            : 'bg-ink text-on-primary rounded-[20px] rounded-tr-[4px]'
        )}
      >
        <p className="m-0">{message.content}</p>
        <span
          className={cn(
            'block mt-1 text-[12px] leading-[1.5]',
            isAgent ? 'text-mute' : 'text-stone'
          )}
        >
          {message.timestamp.toLocaleTimeString('es-CO', {
            hour: '2-digit',
            minute: '2-digit',
          })}
        </span>
      </div>
    </div>
  );
};
