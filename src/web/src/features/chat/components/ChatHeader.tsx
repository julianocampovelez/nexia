import type { FC } from 'react';
import logo from '@/assets/logo.png';

export const ChatHeader: FC = () => {
  return (
    <header className="flex items-center gap-4 px-4 py-3 sm:px-6 sm:py-4 border-b border-hairline-soft bg-canvas">
      <div className="relative">
        <div className="w-[46px] h-[46px] rounded-full bg-gradient-to-br from-soft-cloud to-canvas flex items-center justify-center shadow-[0_2px_8px_rgba(0,0,0,0.06)]">
          <img
            src={logo}
            alt="Nexia"
            className="w-[28px] h-[28px] object-contain rounded-full"
            style={{
              filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.08))',
            }}
          />
        </div>
        <span
          className="absolute -bottom-[1px] -right-[1px] w-[13px] h-[13px] bg-success rounded-full border-[2.5px] border-canvas"
          aria-label="En línea"
        />
      </div>
      <div className="flex-1 min-w-0">
        <h1 className="text-[16px] font-medium leading-[1.5] text-ink m-0 font-heading">
          Nexia
        </h1>
        <p className="text-[13px] leading-[1.5] text-mute m-0">
          Asistente inteligente de compras
        </p>
      </div>
      <div className="flex items-center gap-2">
        <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-soft-cloud rounded-full text-[12px] text-mute font-medium">
          <span className="w-[6px] h-[6px] rounded-full bg-success animate-pulse-glow" />
          En línea
        </span>
      </div>
    </header>
  );
};
