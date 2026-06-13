import type { FC } from 'react';
import { ChatHeader } from './ChatHeader';
import { ChatBubble } from './ChatBubble';
import { ChatInput } from './ChatInput';
import { TypingIndicator } from './TypingIndicator';
import { QuickActions } from './QuickActions';
import { useChat } from '../hooks/useChat';
import { useAutoScroll } from '../hooks/useAutoScroll';

export const ChatWindow: FC = () => {
  const { messages, isTyping, sendMessage } = useChat();
  const scrollRef = useAutoScroll([messages.length, isTyping]);

  const showQuickActions = messages.length <= 1;

  return (
    <div className="flex flex-col h-full w-full max-w-[900px] mx-auto bg-canvas shadow-[0_4px_40px_rgba(0,0,0,0.08),_0_0_0_1px_rgba(0,0,0,0.03)] sm:rounded-[24px] overflow-hidden">
      <ChatHeader />

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto px-4 py-4 sm:px-6 sm:py-6 space-y-4"
        role="log"
        aria-label="Historial de conversación"
        aria-live="polite"
      >
        {messages.map((message) => (
          <ChatBubble key={message.id} message={message} />
        ))}
        {isTyping && <TypingIndicator />}
      </div>

      <QuickActions onSelect={sendMessage} visible={showQuickActions} />
      <ChatInput onSend={sendMessage} disabled={isTyping} />
    </div>
  );
};
