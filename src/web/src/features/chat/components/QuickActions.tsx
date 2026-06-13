import type { FC } from 'react';

interface QuickActionsProps {
  onSelect: (message: string) => void;
  visible: boolean;
}

const SUGGESTIONS = [
  'Quiero ver celulares',
  'Busco un computador portátil',
  'Necesito un televisor',
  'Cuáles son las ofertas?',
];

export const QuickActions: FC<QuickActionsProps> = ({ onSelect, visible }) => {
  if (!visible) return null;

  return (
    <div className="flex flex-wrap gap-2 px-4 sm:px-6 pb-2 animate-fade-in">
      {SUGGESTIONS.map((suggestion) => (
        <button
          key={suggestion}
          type="button"
          onClick={() => onSelect(suggestion)}
          className="px-4 py-2 bg-canvas border border-hairline text-ink text-[14px] font-medium rounded-full transition-all duration-200 hover:bg-ink hover:text-on-primary hover:border-ink active:scale-95"
        >
          {suggestion}
        </button>
      ))}
    </div>
  );
};
