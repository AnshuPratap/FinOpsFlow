import { MockDataProvider } from './mockDataProvider'

export type { DashboardDataProvider, DataSourceMetadata } from './dataProvider'
export { MockDataProvider } from './mockDataProvider'

/**
 * Active frontend data provider instance.
 * Swap MockDataProvider with a future ApiDataProvider when backend analytical endpoints are ready.
 */
export const dashboardDataProvider = new MockDataProvider()
