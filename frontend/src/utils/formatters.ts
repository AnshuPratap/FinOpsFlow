import type { BillingCurrencyCode, UnitEconomicsDenominatorType } from '../types'

const MONTH_NAMES = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
] as const

export type UnavailableReason =
  | 'missing'
  | 'zero_denominator'
  | 'unallocated'
  | 'unavailable'

/**
 * Standardizes presentation labels for missing, zero-denominator, or unavailable values.
 * Ensures missing telemetry or costs are never silently displayed as 0.
 */
export function formatUnavailable(reason: UnavailableReason = 'unavailable'): string {
  switch (reason) {
    case 'missing':
      return 'Missing Data'
    case 'zero_denominator':
      return 'N/A (Zero Denominator)'
    case 'unallocated':
      return 'Unallocated'
    default:
      return 'Unavailable'
  }
}

/**
 * Formats a currency-qualified monetary amount for UI presentation.
 * Never merges currencies; isolates MISSING currency without inventing a symbol.
 */
export function formatCurrency(
  value: number | null | undefined,
  currency: BillingCurrencyCode | string,
  options: { compact?: boolean; decimals?: number } = {},
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return formatUnavailable('missing')
  }

  const decimals = options.decimals ?? (options.compact ? 1 : 2)

  if (currency === 'MISSING' || !currency) {
    return `${value.toFixed(decimals)} (Missing Currency)`
  }

  const locale = currency === 'INR' ? 'en-IN' : 'en-US'

  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency,
    notation: options.compact ? 'compact' : 'standard',
    minimumFractionDigits: options.compact ? 0 : decimals,
    maximumFractionDigits: decimals,
  }).format(value)
}

/**
 * Formats high-precision unit costs (such as Cost per API Call) cleanly.
 * Returns N/A when denominator was zero or telemetry was missing.
 */
export function formatUnitCost(
  value: number | null | undefined,
  currency: BillingCurrencyCode | string,
  denominatorType: UnitEconomicsDenominatorType = 'ActiveUsers',
  fallbackReason: UnavailableReason = 'unavailable',
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return formatUnavailable(fallbackReason)
  }

  const decimals = denominatorType === 'ApiCalls' ? 6 : 4
  return formatCurrency(value, currency, { decimals })
}

/**
 * Formats percentage figures cleanly without dividing or altering raw numbers.
 */
export function formatPercentage(
  value: number | null | undefined,
  options: { signed?: boolean; decimals?: number } = {},
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return formatUnavailable('unavailable')
  }

  const decimals = options.decimals ?? 1
  const prefix = options.signed && value > 0 ? '+' : ''
  return `${prefix}${value.toFixed(decimals)}%`
}

/**
 * Formats large counts (such as ActiveUsers or ApiCalls) for presentation.
 * Preserves legitimate 0 as "0" while keeping null/undefined as "Missing Data".
 */
export function formatLargeNumber(
  value: number | null | undefined,
  options: { compact?: boolean; decimals?: number } = {},
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return formatUnavailable('missing')
  }

  return new Intl.NumberFormat('en-US', {
    notation: options.compact ? 'compact' : 'standard',
    maximumFractionDigits: options.decimals ?? (options.compact ? 2 : 0),
  }).format(value)
}

/**
 * Formats ISO date strings (`YYYY-MM-DD` or `YYYY-MM`) safely in UTC
 * so local browser timezones never shift a reporting date by one day.
 */
export function formatDisplayDate(
  isoDate: string | null | undefined,
  granularity: 'daily' | 'monthly' = 'daily',
): string {
  if (!isoDate) {
    return formatUnavailable('missing')
  }

  const parts = isoDate.split('-')
  const year = Number(parts[0])
  const monthIndex = Number(parts[1]) - 1

  if (!Number.isInteger(year) || monthIndex < 0 || monthIndex > 11) {
    return isoDate
  }

  const monthLabel = MONTH_NAMES[monthIndex]

  if (granularity === 'monthly' || parts.length === 2) {
    return `${monthLabel} ${year}`
  }

  const day = Number(parts[2]?.slice(0, 2))
  if (!Number.isInteger(day) || day < 1 || day > 31) {
    return isoDate
  }

  return `${monthLabel} ${day}, ${year}`
}
