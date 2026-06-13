import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { TypingIndicator } from '@/features/chat/components/TypingIndicator';

describe('TypingIndicator', () => {
  it('renderiza el texto accesible para screen readers', () => {
    render(<TypingIndicator />);
    expect(screen.getByText('Nexia está escribiendo')).toBeInTheDocument();
  });

  it('renderiza tres puntos animados', () => {
    const { container } = render(<TypingIndicator />);
    const dots = container.querySelectorAll('[aria-hidden="true"]');
    expect(dots).toHaveLength(3);
  });

  it('los puntos tienen animación con delays diferentes', () => {
    const { container } = render(<TypingIndicator />);
    const dots = container.querySelectorAll('[aria-hidden="true"]');

    expect((dots[0] as HTMLElement).style.animationDelay).toBe('0s');
    expect((dots[1] as HTMLElement).style.animationDelay).toBe('0.16s');
    expect((dots[2] as HTMLElement).style.animationDelay).toBe('0.32s');
  });
});
