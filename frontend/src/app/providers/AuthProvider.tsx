// Pont de compatibilité : ré-exporte le contexte auth de test-merge
// sous l'interface attendue par les features portées depuis main.
export { useAuth } from '../providers'
export type { AuthenticatedUser } from '@/shared/types/api'
