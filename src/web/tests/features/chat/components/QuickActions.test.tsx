import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QuickActions } from '@/features/chat/components/QuickActions';

describe('QuickActions', () => {
  it('renderiza las sugerencias cuando visible=true', () => {
    render(<QuickActions onSelect={vi.fn()} visible={true} />);

    expect(screen.getByText('Quiero ver celulares')).toBeInTheDocument();
    expect(screen.getByText('Busco un computador portátil')).toBeInTheDocument();
    expect(screen.getByText('Necesito un televisor')).toBeInTheDocument();
    expect(screen.getByText('Cuáles son las ofertas?')).toBeInTheDocument();
  });

  it('no renderiza nada cuando visible=false', () => {
    const { container } = render(<QuickActions onSelect={vi.fn()} visible={false} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('llama onSelect con el texto de la sugerencia al hacer click', async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    render(<QuickActions onSelect={onSelect} visible={true} />);

    await user.click(screen.getByText('Quiero ver celulares'));
    expect(onSelect).toHaveBeenCalledWith('Quiero ver celulares');
  });

  it('renderiza cada sugerencia como un botón', () => {
    render(<QuickActions onSelect={vi.fn()} visible={true} />);

    const buttons = screen.getAllByRole('button');
    expect(buttons).toHaveLength(4);
  });
});
