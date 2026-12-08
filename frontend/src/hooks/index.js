export {
  useApi,
  usePaginatedList,
  useInfiniteList,
  useMutation,
} from './useApi'

export {
  useHospitals,
  useHospital,
  useHospitalStats,
  useHospitalInventorySummary,
  useHospitalMap,
} from './useHospitals'

export {
  useMedicines,
  useMedicine,
  useMedicineCategories,
  useMedicineNetworkStats,
} from './useMedicines'

export {
  useInventoryBatches,
  useHospitalInventory,
  useNetworkInventory,
  useInventorySummary,
  useStockMovements,
  useRecordConsumption,
  useInventoryTransfer,
} from './useInventory'

export {
  useForecasts,
  useForecast,
  useStockoutRisks,
  useNetworkRiskSummary,
  useCriticalShortages,
  useForecastAccuracy,
} from './useForecasting'

export {
  useExpiringBatches,
  useHospitalExpiryAnalysis,
  useNetworkExpiryRisks,
  useExpiryStats,
  useWasteReport,
} from './useExpiry'

export {
  useTransferRecommendations,
  useEligibleDonors,
  useTransferProposals,
  useActiveTransfers,
  useTransferHistory,
  useRedistributionStats,
} from './useRedistribution'

export {
  useProcurementRecommendations,
  usePurchaseOrders,
  usePurchaseOrder,
  useSuppliers,
  useProcurementStats,
  useSupplierPerformance,
} from './useProcurement'

export {
  useSimulations,
  useSimulation,
  usePresetScenarios,
  usePresetScenario,
  useValidateScenario,
  useCompareSimulations,
  useSimulationResults,
  useMultiRunComparison,
  useSimulationStatus,
} from './useSimulation'

export {
  useDashboardAnalytics,
  useNetworkOverview,
  useConsumptionAnalytics,
  useInventoryAnalytics,
  useFinancialAnalytics,
  useCustomReport,
  useExportData,
} from './useAnalytics'

export {
  useAIAssistant,
  useAIQuickActions,
} from './useAIAssistant'

export {
  useSettings,
  useNotificationPreferences,
  useProfile,
} from './useSettings'