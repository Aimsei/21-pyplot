import { describe, expect, it, vi, beforeEach } from 'vitest'
import { ApiError, apiRequest, getStoredDevUserId, setStoredDevUserId } from './apiClient'

describe('apiClient', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('retombe sur null quand le stockage est indisponible (jsdom)', () => {
    // En environnement sans localStorage, le client doit dégrader gracieusement
    setStoredDevUserId('abc-123')
    expect(getStoredDevUserId()).toBeNull()
  })

  it('lève ApiError sur réponse non-OK', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 403,
        json: () => Promise.resolve({ error: { code: 'forbidden', message: 'Accès refusé' } }),
      }),
    )
    await expect(apiRequest('/search/experts')).rejects.toThrow(ApiError)
    await expect(apiRequest('/search/experts')).rejects.toMatchObject({
      status: 403,
      code: 'forbidden',
    })
  })

  it('retourne le JSON sur réponse OK', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ status: 'ok' }),
      }),
    )
    const data = await apiRequest<{ status: string }>('/health')
    expect(data.status).toBe('ok')
  })
})
