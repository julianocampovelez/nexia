import { describe, it, expect } from 'vitest';
import { cn } from '@/shared/lib/cn';

describe('cn', () => {
  it('combina clases simples', () => {
    expect(cn('foo', 'bar')).toBe('foo bar');
  });

  it('maneja valores condicionales', () => {
    expect(cn('base', false && 'hidden', 'visible')).toBe('base visible');
  });

  it('resuelve conflictos de tailwind (último gana)', () => {
    const result = cn('px-4', 'px-6');
    expect(result).toBe('px-6');
  });

  it('maneja undefined y null', () => {
    expect(cn('foo', undefined, null, 'bar')).toBe('foo bar');
  });

  it('maneja arrays', () => {
    expect(cn(['foo', 'bar'])).toBe('foo bar');
  });
});
