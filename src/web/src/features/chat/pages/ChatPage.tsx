import type { FC } from 'react';
import { ChatWindow } from '../components/ChatWindow';
import logoNombre from '@/assets/logo_nombre.jpg';

export const ChatPage: FC = () => {
  return (
    <main className="flex flex-col h-svh relative overflow-hidden bg-soft-cloud">
      {/* Fondo con líneas animadas visibles */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden" aria-hidden="true">
        {/* Línea diagonal 1 */}
        <div
          className="absolute w-[1.5px] h-[200%] bg-gradient-to-b from-transparent via-ink/[0.11] to-transparent"
          style={{
            top: '-50%',
            left: '12%',
            transform: 'rotate(25deg)',
            animation: 'line-drift 8s ease-in-out infinite',
          }}
        />
        {/* Línea diagonal 2 */}
        <div
          className="absolute w-[1.5px] h-[200%] bg-gradient-to-b from-transparent via-ink/[0.09] to-transparent"
          style={{
            top: '-50%',
            left: '32%',
            transform: 'rotate(-15deg)',
            animation: 'line-drift 12s ease-in-out infinite',
            animationDelay: '2s',
          }}
        />
        {/* Línea diagonal 3 */}
        <div
          className="absolute w-[1.5px] h-[200%] bg-gradient-to-b from-transparent via-ink/[0.10] to-transparent"
          style={{
            top: '-50%',
            right: '18%',
            transform: 'rotate(20deg)',
            animation: 'line-drift 10s ease-in-out infinite',
            animationDelay: '4s',
          }}
        />
        {/* Línea diagonal 4 */}
        <div
          className="absolute w-[1px] h-[200%] bg-gradient-to-b from-transparent via-ink/[0.08] to-transparent"
          style={{
            top: '-50%',
            right: '42%',
            transform: 'rotate(-30deg)',
            animation: 'line-drift 14s ease-in-out infinite',
            animationDelay: '1s',
          }}
        />
        {/* Línea diagonal 5 */}
        <div
          className="absolute w-[1.5px] h-[200%] bg-gradient-to-b from-transparent via-ink/[0.12] to-transparent"
          style={{
            top: '-50%',
            left: '58%',
            transform: 'rotate(35deg)',
            animation: 'line-drift 9s ease-in-out infinite',
            animationDelay: '3s',
          }}
        />
        {/* Línea diagonal 6 */}
        <div
          className="absolute w-[1px] h-[200%] bg-gradient-to-b from-transparent via-ink/[0.07] to-transparent"
          style={{
            top: '-50%',
            left: '78%',
            transform: 'rotate(-20deg)',
            animation: 'line-drift 11s ease-in-out infinite',
            animationDelay: '6s',
          }}
        />
        {/* Línea horizontal lenta 1 */}
        <div
          className="absolute h-[1.5px] w-[120%] bg-gradient-to-r from-transparent via-ink/[0.09] to-transparent"
          style={{
            top: '30%',
            left: '-10%',
            animation: 'line-slide 16s ease-in-out infinite',
          }}
        />
        {/* Línea horizontal lenta 2 */}
        <div
          className="absolute h-[1.5px] w-[120%] bg-gradient-to-r from-transparent via-ink/[0.10] to-transparent"
          style={{
            top: '65%',
            left: '-10%',
            animation: 'line-slide 20s ease-in-out infinite',
            animationDelay: '5s',
          }}
        />
      </div>

      {/* Barra superior con logo */}
      <nav
        className="relative z-10 flex items-center justify-between px-4 py-3 sm:px-6 bg-ink shadow-[0_2px_8px_rgba(0,0,0,0.1)]"
        aria-label="Navegación principal"
      >
        <div className="flex items-center gap-3">
          <img
            src={logoNombre}
            alt="Nexia"
            className="h-[30px] sm:h-[36px] w-auto object-contain rounded-[3px]"
          />
          <span className="text-[15px] sm:text-[16px] text-on-primary font-medium tracking-wide">
            Tecnología que te conecta
          </span>
        </div>
        <span className="text-[13px] sm:text-[14px] text-on-primary font-semibold tracking-wide">
          AIsistente
        </span>
      </nav>

      {/* Contenedor del chat */}
      <div className="relative z-10 flex-1 flex items-stretch sm:items-center sm:justify-center sm:p-6 overflow-hidden">
        <ChatWindow />
      </div>
    </main>
  );
};
