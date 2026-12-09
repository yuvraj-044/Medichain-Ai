import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import Login from '../pages/Auth/Login'
import Redistribution from '../pages/Redistribution'
import Transfers from '../pages/Transfers'
import Expiry from '../pages/Expiry'
import Analytics from '../pages/Analytics'

const mockLogin = vi.fn()
const mockCreateTransfer = vi.fn()
const mockApproveTransfer = vi.fn()
const mockDispatchTransfer = vi.fn()
const mockReceiveTransfer = vi.fn()
const mockGetTransfer = vi.fn()
const mockRefresh = vi.fn()

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 'u-1',
      email: 'superadmin@medichain.ai',
      full_name: 'System Administrator',
      role: 'SUPER_ADMIN',
      hospital_id: null,
    },
    isAuthenticated: false,
    loading: false,
    login: mockLogin,
    logout: vi.fn(),
  }),
}))

vi.mock('../hooks', () => ({
  useTransferRecommendations: () => ({
    recommendations: [
      {
        medicine_id: 'm-1',
        medicine_name: 'Insulin Glargine',
        priority: 'CRITICAL',
        proposed_transfer_qty: 100,
        transport_hours: 3.5,
        estimated_cost: 2850,
        rationale: 'Surplus at Metro covers shortage at City General while keeping safety stock.',
        donor: {
          hospital_id: 'h-metro',
          hospital_name: 'Metro Medical Center',
          transferable_stock: 400,
        },
        recipient: {
          hospital_id: 'h-city',
          hospital_name: 'City General Hospital',
          risk_score: 92,
        },
        batches: [{ batch_id: 'b-1', batch_number: 'DEMO-SC1', quantity: 100 }],
        validation: {
          is_valid: true,
          donor_remaining_stock: 300,
          recipient_days_of_supply_after: 16,
        },
      },
    ],
    loading: false,
    refresh: mockRefresh,
  }),
  useTransferProposals: () => ({
    proposals: [
      {
        id: 'tr-1111-2222',
        from_hospital_name: 'Metro Medical Center',
        to_hospital_name: 'City General Hospital',
        status: 'APPROVED',
        priority: 'HIGH',
        total_quantity: 50,
        requested_at: '2026-12-09T10:00:00Z',
      },
    ],
    transfers: [
      {
        id: 'tr-1111-2222',
        from_hospital_name: 'Metro Medical Center',
        to_hospital_name: 'City General Hospital',
        status: 'APPROVED',
        priority: 'HIGH',
        total_quantity: 50,
        requested_at: '2026-12-09T10:00:00Z',
      },
    ],
    loading: false,
    refresh: mockRefresh,
    create: mockCreateTransfer,
    approve: mockApproveTransfer,
    reject: vi.fn(),
    dispatch: mockDispatchTransfer,
    receive: mockReceiveTransfer,
    cancel: vi.fn(),
    acting: false,
  }),
  useExpiringBatches: () => ({
    batches: [
      {
        batch_id: 'b-exp-1',
        batch_number: 'DEMO-SC2-EXP-12D',
        medicine_name: 'Ceftriaxone 1g',
        hospital_name: 'City General Hospital',
        available_quantity: 140,
        expiry_date: '2026-12-21',
        days_to_expiry: 12,
        risk_level: 'CRITICAL',
        expiry_value: 1960,
      },
    ],
    pagination: { page: 1, size: 20, total: 1, pages: 1 },
    loading: false,
    refresh: mockRefresh,
    setPage: vi.fn(),
    setPageSize: vi.fn(),
  }),
  useExpiryStats: () => ({
    stats: {
      expired_batches: 1,
      expired_value: 48,
      expiring_30_days: 2,
      expiring_60_days: 2,
      expiring_90_days: 2,
    },
    refresh: mockRefresh,
  }),
  useDashboardAnalytics: () => ({
    analytics: { network_overview: { total_hospitals: 11 } },
    loading: false,
    refresh: mockRefresh,
  }),
  useNetworkOverview: () => ({
    overview: {
      total_hospitals: 2,
      total_beds: 950,
      hospitals: [
        {
          hospital_id: 'h-metro',
          name: 'Metro Medical Center',
          hospital_type: 'TERTIARY',
          bed_capacity: 550,
          total_batches: 24,
          total_units: 18500,
          total_value: 142000,
          expiring_30_days: 2,
        },
        {
          hospital_id: 'h-city',
          name: 'City General Hospital',
          hospital_type: 'GENERAL',
          bed_capacity: 400,
          total_batches: 18,
          total_units: 9400,
          total_value: 76000,
          expiring_30_days: 3,
        },
      ],
    },
    loading: false,
    refresh: mockRefresh,
  }),
  useConsumptionAnalytics: () => ({
    analytics: {
      total_consumed: 4250,
      trend: [
        { date: '2026-12-01', quantity: 140 },
        { date: '2026-12-02', quantity: 165 },
      ],
      by_department: [
        { department: 'ICU', quantity: 1800 },
        { department: 'Emergency', quantity: 1200 },
      ],
      top_medicines: [
        { name: 'Insulin Glargine', quantity: 950 },
        { name: 'Ceftriaxone 1g', quantity: 780 },
      ],
    },
    loading: false,
    refresh: mockRefresh,
  }),
  useInventoryAnalytics: () => ({
    analytics: {
      total_batches: 42,
      total_units: 27900,
      expiry_distribution: [
        { bucket: 'Expired', count: 1 },
        { bucket: '0-30d', count: 5 },
        { bucket: '31-60d', count: 8 },
      ],
      by_category: [
        { category: 'Antibiotics', units: 12000, value: 98000 },
        { category: 'Endocrine', units: 8000, value: 84000 },
      ],
    },
    loading: false,
    refresh: mockRefresh,
  }),
  useFinancialAnalytics: () => ({
    analytics: {
      total_inventory_value: 218000,
      expiring_at_risk_value: 14500,
      procurement_committed_value: 32000,
      active_purchase_orders: 3,
    },
    loading: false,
    refresh: mockRefresh,
  }),
  useExportData: () => ({
    exportData: vi.fn().mockResolvedValue({}),
    loading: false,
    error: null,
  }),
}))

vi.mock('../services', () => ({
  redistributionService: {
    getTransfer: (...args) => mockGetTransfer(...args),
  },
  hospitalService: {
    list: vi.fn().mockResolvedValue([]),
  },
  expiryService: {
    getExpiredBatches: vi.fn().mockResolvedValue([]),
    generateAlerts: vi.fn().mockResolvedValue({ alerts_created: 1 }),
  },
}))

describe('MediChain AI Frontend Integration Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders login page with role demo accounts and submits credentials', async () => {
    mockLogin.mockResolvedValue({})
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    )

    expect(screen.getByText(/Sign in to MediChain AI/i)).toBeInTheDocument()
    expect(screen.getByText(/System Administrator/i)).toBeInTheDocument()
    expect(screen.getByText(/Procurement Officer/i)).toBeInTheDocument()

    fireEvent.change(screen.getByPlaceholderText(/superadmin@medichain\.ai/i), {
      target: { value: 'pharmacist@medichain.ai' },
    })
    fireEvent.change(screen.getByPlaceholderText(/Enter password/i), {
      target: { value: 'pharmacist123' },
    })
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }))

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('pharmacist@medichain.ai', 'pharmacist123', true)
    })
  })

  it('sends proposed_quantity (not quantity) when confirming transfer request', async () => {
    mockCreateTransfer.mockResolvedValue({ id: 'new-tr' })
    render(
      <MemoryRouter>
        <Redistribution />
      </MemoryRouter>
    )

    expect(screen.getByText(/Transfer Medicine to Another Hospital/i)).toBeInTheDocument()
    expect(screen.getByText(/Can Share: 400 units/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Request Transfer/i }))
    expect(screen.getByText(/Confirm Transfer Request/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Confirm Request/i }))

    await waitFor(() => {
      expect(mockCreateTransfer).toHaveBeenCalledWith(
        expect.objectContaining({
          from_hospital_id: 'h-metro',
          to_hospital_id: 'h-city',
          items: [
            {
              medicine_id: 'm-1',
              batch_id: 'b-1',
              proposed_quantity: 100,
            },
          ],
        })
      )
    })
  })

  it('dispatches approved transfer with explicit dispatched_items after confirmation', async () => {
    mockGetTransfer.mockResolvedValue({
      id: 'tr-1111-2222',
      items: [{ id: 'item-1', batch_id: 'b-1', proposed_quantity: 50, dispatched_quantity: 0 }],
    })
    mockDispatchTransfer.mockResolvedValue({ id: 'tr-1111-2222', status: 'DISPATCHED' })

    render(
      <MemoryRouter>
        <Transfers />
      </MemoryRouter>
    )

    expect(screen.getByText(/Approved — stock has been reserved/i)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /^Dispatch$/i }))
    expect(screen.getByText(/Confirm Shipment Dispatch/i)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /^Confirm$/i }))

    await waitFor(() => {
      expect(mockDispatchTransfer).toHaveBeenCalledWith('tr-1111-2222', {
        dispatched_items: [{ item_id: 'item-1', batch_id: 'b-1', dispatched_quantity: 50 }],
      })
    })
  })

  it('displays expiry batches and plain-English FEFO detail modal', () => {
    render(
      <MemoryRouter>
        <Expiry />
      </MemoryRouter>
    )

    expect(screen.getByText(/Expiry Watchlist/i)).toBeInTheDocument()
    expect(screen.getByText('DEMO-SC2-EXP-12D')).toBeInTheDocument()
    fireEvent.click(screen.getByText('DEMO-SC2-EXP-12D'))
    expect(screen.getByText(/Use Earliest Expiry First/i)).toBeInTheDocument()
  })

  it('renders graph analysis sections across all 4 Analytics tabs', () => {
    render(
      <MemoryRouter>
        <Analytics />
      </MemoryRouter>
    )

    // Tab 1: Usage & Demand Graphs (default)
    expect(screen.getByText(/Daily Medicine Consumption/i)).toBeInTheDocument()
    expect(screen.getByText(/Usage by Hospital Department/i)).toBeInTheDocument()
    expect(screen.getByText(/Top Consumed Medicines/i)).toBeInTheDocument()

    // Tab 2: Inventory & Expiry Graphs
    fireEvent.click(screen.getByRole('button', { name: /Inventory & Expiry Graphs/i }))
    expect(screen.getByText(/Batch Expiry Horizon Distribution/i)).toBeInTheDocument()
    expect(screen.getByText(/Stock Value by Therapeutic Category/i)).toBeInTheDocument()
    expect(screen.getByText(/Unit Distribution by Medicine Category/i)).toBeInTheDocument()

    // Tab 3: Hospital Comparison Graphs
    fireEvent.click(screen.getByRole('button', { name: /Hospital Comparison Graphs/i }))
    expect(screen.getByText(/Total Stock Units by Hospital/i)).toBeInTheDocument()
    expect(screen.getByText(/Hospital Valuation \(\$\) & Expiring Batches/i)).toBeInTheDocument()
    expect(screen.getByText('Metro Medical Center')).toBeInTheDocument()

    // Tab 4: Financial Exposure Graphs
    fireEvent.click(screen.getByRole('button', { name: /Financial Exposure Graphs/i }))
    expect(screen.getByText(/Financial Risk & Procurement Comparison/i)).toBeInTheDocument()
    expect(screen.getByText(/Capital Risk Composition/i)).toBeInTheDocument()
  })
})
