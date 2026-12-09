import { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Pill,
  Search,
  RefreshCw,
  Snowflake,
  Shield,
  Plus,
  ArrowUpRight,
} from 'lucide-react'
import { useMedicines } from '../../hooks'
import {
  Button,
  Input,
  Select,
  Badge,
  DataTable,
  EmptyState,
  PageSkeleton,
  Modal,
} from '../../components/common'
import toast from 'react-hot-toast'

export default function MedicineList() {
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [coldChainOnly, setColdChainOnly] = useState(false)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [form, setForm] = useState({
    generic_name: '',
    brand_name: '',
    strength: '',
    form: 'TABLET',
    route: 'ORAL',
    atc_code: '',
    category: 'ANALGESIC',
    storage_temp_min: '15',
    storage_temp_max: '25',
    cold_chain: false,
    controlled_schedule: 'NONE',
  })

  const {
    medicines = [],
    pagination,
    loading,
    refresh,
    create,
    creating,
    setPage,
    setPageSize,
  } = useMedicines({ page_size: 50 })

  const categories = useMemo(
    () => [...new Set(medicines.map((m) => m.category).filter(Boolean))],
    [medicines]
  )

  const filteredMedicines = useMemo(() => {
    const q = search.trim().toLowerCase()
    return medicines.filter((m) => {
      const matchesQ =
        !q ||
        m.generic_name?.toLowerCase().includes(q) ||
        m.brand_name?.toLowerCase().includes(q) ||
        m.atc_code?.toLowerCase().includes(q) ||
        m.category?.toLowerCase().includes(q)
      const matchesCat = !category || m.category === category
      const matchesCold = !coldChainOnly || m.cold_chain
      return matchesQ && matchesCat && matchesCold
    })
  }, [medicines, search, category, coldChainOnly])

  const coldChainCount = useMemo(
    () => medicines.filter((m) => m.cold_chain).length,
    [medicines]
  )

  const handleCreate = async (e) => {
    e.preventDefault()
    try {
      await create({
        generic_name: form.generic_name,
        brand_name: form.brand_name || undefined,
        strength: form.strength,
        form: form.form,
        route: form.route,
        atc_code: form.atc_code || undefined,
        category: form.category,
        storage_temp_min: parseFloat(form.storage_temp_min),
        storage_temp_max: parseFloat(form.storage_temp_max),
        cold_chain: form.cold_chain,
        controlled_schedule: form.controlled_schedule,
      })
      toast.success('Medicine added to WHO ATC catalog')
      setShowCreateModal(false)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to add medicine')
    }
  }

  const columns = [
    {
      key: 'generic_name',
      header: 'Generic / Formulation',
      sortable: true,
      render: (v, row) => (
        <div>
          <div className="font-semibold text-neutral-900 dark:text-neutral-100 flex items-center gap-1.5">
            {v} <span className="font-mono text-xs text-neutral-500">{row.strength}</span>
            <ArrowUpRight className="w-3.5 h-3.5 text-neutral-400" />
          </div>
          {row.brand_name && (
            <div className="text-xs text-neutral-500">Brand: {row.brand_name}</div>
          )}
        </div>
      ),
    },
    {
      key: 'atc_code',
      header: 'ATC Code',
      sortable: true,
      render: (v) => <span className="font-mono text-xs font-semibold">{v || '—'}</span>,
    },
    {
      key: 'category',
      header: 'Therapeutic Class',
      sortable: true,
      render: (v) => <Badge variant="primary">{v || 'OTHER'}</Badge>,
    },
    {
      key: 'form',
      header: 'Form / Route',
      render: (v, row) => (
        <span className="font-mono text-xs text-neutral-600 dark:text-neutral-300">
          {v} · {row.route}
        </span>
      ),
    },
    {
      key: 'cold_chain',
      header: 'Storage',
      render: (v) =>
        v ? (
          <Badge variant="medium">
            <Snowflake className="w-3 h-3" /> 2–8°C COLD
          </Badge>
        ) : (
          <Badge variant="neutral">AMBIENT</Badge>
        ),
    },
    {
      key: 'controlled_schedule',
      header: 'Schedule',
      render: (v) =>
        v && v !== 'NONE' ? (
          <Badge variant="high">
            <Shield className="w-3 h-3" /> {v}
          </Badge>
        ) : (
          <span className="font-mono text-xs text-neutral-400">NONE</span>
        ),
    },
  ]

  if (loading && medicines.length === 0) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            WHO ATC Drug Registry
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Medicine Catalog</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            {medicines.length} formulations · {coldChainCount} cold-chain biologics
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => refresh()} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          <Button size="sm" onClick={() => setShowCreateModal(true)} leftIcon={<Plus className="w-3.5 h-3.5" />}>
            Add Medicine
          </Button>
        </div>
      </div>

      <div className="card p-4 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
        <div className="flex-1">
          <Input
            placeholder="Search generic name, brand, or ATC code..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            leftIcon={<Search className="w-4 h-4" />}
          />
        </div>
        <div className="w-full sm:w-52">
          <Select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            options={[
              { value: '', label: 'All therapeutic classes' },
              ...categories.map((c) => ({ value: c, label: c })),
            ]}
          />
        </div>
        <button
          type="button"
          onClick={() => setColdChainOnly((v) => !v)}
          className={`btn btn-sm ${coldChainOnly ? 'btn-primary' : 'btn-outline'}`}
        >
          <Snowflake className="w-3.5 h-3.5" />
          Cold-Chain Only
        </button>
      </div>

      <div className="card overflow-hidden">
        {filteredMedicines.length > 0 ? (
          <DataTable
            columns={columns}
            data={filteredMedicines}
            loading={loading}
            pagination={pagination}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            onRowClick={(row) => navigate(`/medicines/${row.id}`)}
          />
        ) : (
          <div className="p-8">
            <EmptyState
              iconType="medicines"
              title="No matching medicines"
              description="Try clearing your filters or add a new medicine."
            />
          </div>
        )}
      </div>

      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Add Medicine to Catalog"
        size="md"
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Generic Name"
              required
              value={form.generic_name}
              onChange={(e) => setForm({ ...form, generic_name: e.target.value })}
              placeholder="Amoxicillin"
            />
            <Input
              label="Brand Name"
              value={form.brand_name}
              onChange={(e) => setForm({ ...form, brand_name: e.target.value })}
              placeholder="Amoxil"
            />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <Input
              label="Strength"
              required
              value={form.strength}
              onChange={(e) => setForm({ ...form, strength: e.target.value })}
              placeholder="500mg"
            />
            <Select
              label="Form"
              value={form.form}
              onChange={(e) => setForm({ ...form, form: e.target.value })}
              options={[
                { value: 'TABLET', label: 'Tablet' },
                { value: 'CAPSULE', label: 'Capsule' },
                { value: 'INJECTION', label: 'Injection' },
                { value: 'SYRUP', label: 'Syrup' },
                { value: 'INHALER', label: 'Inhaler' },
                { value: 'IV_FLUID', label: 'IV Fluid' },
              ]}
            />
            <Select
              label="Route"
              value={form.route}
              onChange={(e) => setForm({ ...form, route: e.target.value })}
              options={[
                { value: 'ORAL', label: 'Oral' },
                { value: 'IV', label: 'IV' },
                { value: 'IM', label: 'IM' },
                { value: 'SC', label: 'Subcutaneous' },
                { value: 'INHALATION', label: 'Inhalation' },
              ]}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="WHO ATC Code"
              value={form.atc_code}
              onChange={(e) => setForm({ ...form, atc_code: e.target.value })}
              placeholder="J01CA04"
            />
            <Input
              label="Category"
              required
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              placeholder="ANTIBIOTIC"
            />
          </div>
          <label className="flex items-center gap-2 cursor-pointer pt-1">
            <input
              type="checkbox"
              checked={form.cold_chain}
              onChange={(e) => setForm({ ...form, cold_chain: e.target.checked })}
              className="w-4 h-4 accent-primary-500"
            />
            <span className="text-sm">Requires Cold-Chain Storage (2°C – 8°C)</span>
          </label>
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200 dark:border-neutral-800">
            <Button type="button" variant="outline" onClick={() => setShowCreateModal(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={creating}>
              {creating ? 'Saving...' : 'Save Medicine'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
