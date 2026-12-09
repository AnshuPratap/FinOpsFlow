import type { DataProvenance } from '../types'

/**
 * Shared provenance metadata attached to all Phase 2C synthetic fixtures.
 * Ensures every screen and dataset clearly identifies itself as synthetic mock data.
 */
export const SYNTHETIC_PROVISIONAL_PROVENANCE: DataProvenance = {
  isSynthetic: true,
  dataLabel: 'SYNTHETIC_MOCK_DATA',
  contractStatus: 'provisional-contract',
  sourceNote:
    'Synthetic FinOpsFlow mock dataset aligned with documentation/data_schema.md. Not real cloud billing or telemetry.',
}

export const SYNTHETIC_CONFIRMED_SCHEMA_PROVENANCE: DataProvenance = {
  isSynthetic: true,
  dataLabel: 'SYNTHETIC_MOCK_DATA',
  contractStatus: 'confirmed-schema',
  sourceNote:
    'Synthetic FinOpsFlow mock rows shaped to the confirmed FOCUS 1.0 / staging table contract.',
}
