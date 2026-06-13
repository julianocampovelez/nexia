import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ChatHeader } from '@/features/chat/components/ChatHeader';

describe('ChatHeader', () => {
  it('renderiza el nombre del asistente', () => {
    render(<ChatHeader />);
    expect(screen.getByRole('heading', { name: 'Nexia' })).toBeInTheDocument();
  });

  it('muestra la descripción del asistente', () => {
    render(<ChatHeader />);
    expect(screen.getByText('Asistente inteligente de compras')).toBeInTheDocument();
  });

  it('muestra el indicador de estado en línea', () => {
    render(<ChatHeader />);
    expect(screen.getByText('En línea')).toBeInTheDocument();
  });

  it('renderiza el logo con alt correcto', () => {
    render(<ChatHeader />);
    const logo = screen.getByAltText('Nexia');
    expect(logo).toBeInTheDocument();
    expect(logo.tagName).toBe('IMG');
  });

  it('tiene el indicador de presencia accesible', () => {
    render(<ChatHeader />);
    expect(screen.getByLabelText('En línea')).toBeInTheDocument();
  });
});
