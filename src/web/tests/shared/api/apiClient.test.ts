import { describe, it, expect } from 'vitest';
import { apiClient } from '@/shared/api/apiClient';

describe('apiClient', () => {
  it('tiene baseURL configurada con /api/v1', () => {
    expect(apiClient.defaults.baseURL).toContain('/api/v1');
  });

  it('tiene Content-Type application/json', () => {
    expect(apiClient.defaults.headers['Content-Type']).toBe('application/json');
  });

  it('tiene timeout de 30 segundos', () => {
    expect(apiClient.defaults.timeout).toBe(30000);
  });
});
