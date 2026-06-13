import { describe, it, expect, vi } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useAutoScroll } from '@/features/chat/hooks/useAutoScroll';

describe('useAutoScroll', () => {
  it('retorna un ref', () => {
    const { result } = renderHook(() => useAutoScroll([0]));
    expect(result.current).toHaveProperty('current');
  });

  it('llama scrollTo cuando la dependencia cambia', () => {
    const scrollToMock = vi.fn();

    const { result, rerender } = renderHook(
      ({ dep }) => useAutoScroll(dep),
      { initialProps: { dep: [0] } }
    );

    // Simular el ref con un elemento mock
    Object.defineProperty(result.current, 'current', {
      value: {
        scrollHeight: 500,
        scrollTo: scrollToMock,
      },
      writable: true,
    });

    rerender({ dep: [1] });

    expect(scrollToMock).toHaveBeenCalledWith({
      top: 500,
      behavior: 'smooth',
    });
  });
});
