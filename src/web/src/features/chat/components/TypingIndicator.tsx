import type { FC } from 'react';

export const TypingIndicator: FC = () => {
  return (
    <div className="flex justify-start animate-fade-in">
      <div className="bg-soft-cloud rounded-[20px] rounded-tl-[4px] px-5 py-4 flex items-center gap-[6px]">
        <span
          className="w-[8px] h-[8px] rounded-full bg-mute animate-bounce-dot"
          style={{ animationDelay: '0s' }}
          aria-hidden="true"
        />
        <span
          className="w-[8px] h-[8px] rounded-full bg-mute animate-bounce-dot"
          style={{ animationDelay: '0.16s' }}
          aria-hidden="true"
        />
        <span
          className="w-[8px] h-[8px] rounded-full bg-mute animate-bounce-dot"
          style={{ animationDelay: '0.32s' }}
          aria-hidden="true"
        />
        <span className="sr-only">Nexia está escribiendo</span>
      </div>
    </div>
  );
};
