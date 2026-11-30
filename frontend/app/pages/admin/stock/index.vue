<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const auth = useAuthStore()
const { api } = useApi()
const tab = ref<'balances' | 'movements' | 'adjust'>('balances')

const search = ref('')
const locationFilter = ref('ALL')
const reasonFilter = ref('ALL')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type ListResponse = {
  data: Array<Record<string, any>>
  pagination?: {
    page: number
    pageSize: number
    total: number
    totalPages: number
  }
}

const balancesQuery = computed(() => {
  const p = new URLSearchParams()
  p.set('page', String(page.value))
  p.set('page_size', pageSize.value)
  if (search.value.trim()) p.set('search', search.value.trim())
  if (locationFilter.value !== 'ALL') p.set('location_id', locationFilter.value)
  return p.toString()
})

const movementsQuery = computed(() => {
  const p = new URLSearchParams()
  p.set('page', String(page.value))
  p.set('page_size', pageSize.value)
  if (search.value.trim()) p.set('search', search.value.trim())
  if (locationFilter.value !== 'ALL') p.set('location_id', locationFilter.value)
  if (reasonFilter.value !== 'ALL') p.set('reason', reasonFilter.value)
  return p.toString()
})

const { data: stockRes, refresh: refreshStock, status } = await useAdminAsyncData(
  'admin-stock',
  () => api<ListResponse>(`/stock?${balancesQuery.value}`),
  { watch: [balancesQuery] }
)
const { data: movRes, refresh: refreshMov, status: movStatus } = await useAdminAsyncData(
  'admin-movements',
  () => api<ListResponse>(`/stock-movements?${movementsQuery.value}`),
  { watch: [movementsQuery] }
)
const { data: itemsRes } = await useAdminAsyncData('adj-items', () =>
  api<{ data: Array<{ id: number, name: string }> }>('/items?page_size=all')
)
const { data: locsRes } = await useAdminAsyncData('adj-locs', () =>
  api<Array<{ id: number, name: string }>>('/locations')
)

const balances = computed(() => stockRes.value?.data?.data || [])
const stockPagination = computed(() => stockRes.value?.data?.pagination)
const stockTotal = computed(() => stockPagination.value?.total ?? 0)
const stockTotalPages = computed(() => stockPagination.value?.totalPages ?? 0)

const movements = computed(() => movRes.value?.data?.data || [])
const movPagination = computed(() => movRes.value?.data?.pagination)
const movTotal = computed(() => movPagination.value?.total ?? 0)
const movTotalPages = computed(() => movPagination.value?.totalPages ?? 0)

const items = computed(() => itemsRes.value?.data?.data || [])
const locs = computed(() => locsRes.value?.data || [])
const itemOptions = computed(() => items.value.map(i => ({ label: i.name, value: i.id })))
const locOptions = computed(() => locs.value.map(l => ({ label: l.name, value: l.id })))
const locationFilterItems = computed(() => [
  { label: 'All locations', value: 'ALL' },
  ...locs.value.map(l => ({ label: l.name, value: String(l.id) }))
])

const listStatus = computed(() => (tab.value === 'movements' ? movStatus.value : status.value))
const listTotal = computed(() => (tab.value === 'movements' ? movTotal.value : stockTotal.value))
const listTotalPages = computed(() => (tab.value === 'movements' ? movTotalPages.value : stockTotalPages.value))
const listRowsLength = computed(() => (tab.value === 'movements' ? movements.value.length : balances.value.length))

watch(
  [search, locationFilter, reasonFilter, pageSize, tab],
  () => {
    if (page.value !== 1) page.value = 1
  }
)

const adj = reactive({
  code: `ADJ-${Date.now()}`,
  adjustment_date: new Date().toISOString().slice(0, 10),
  notes: '',
  item_id: undefined as number | undefined,
  location_id: undefined as number | undefined,
  qty_delta: 0
})
const adjError = ref('')
const adjLoading = ref(false)

watch(locs, (l) => {
  if (adj.location_id == null && l[0]) adj.location_id = l[0].id
}, { immediate: true })

async function submitAdj() {
  adjError.value = ''
  adjLoading.value = true
  try {
    await api('/stock-adjustments', {
      method: 'POST',
      body: {
        code: adj.code,
        adjustment_date: adj.adjustment_date,
        reason: 'ADJUSTMENT',
        notes: adj.notes || null,
        items: [{
          item_id: adj.item_id,
          location_id: adj.location_id,
          qty_delta: adj.qty_delta
        }]
      }
    })
    adj.code = `ADJ-${Date.now()}`
    adj.qty_delta = 0
    tab.value = 'balances'
    await Promise.all([refreshStock(), refreshMov()])
  } catch (e: unknown) {
    adjError.value = (e as { data?: { message?: string } })?.data?.message || 'Failed'
  } finally {
    adjLoading.value = false
  }
}
</script>

<template>
  <AdminPage
    title="Stock"
    description="Balances, ledger, and adjustments"
  >
    <div class="mb-6 flex flex-wrap gap-2">
      <UButton
        :variant="tab === 'balances' ? 'solid' : 'outline'"
        @click="tab = 'balances'"
      >
        Balances
      </UButton>
      <UButton
        :variant="tab === 'movements' ? 'solid' : 'outline'"
        @click="tab = 'movements'"
      >
        Movements
      </UButton>
      <UButton
        v-if="auth.hasPermission('stock.write')"
        :variant="tab === 'adjust' ? 'solid' : 'outline'"
        @click="tab = 'adjust'"
      >
        Adjust
      </UButton>
    </div>

    <div
      v-if="tab !== 'adjust'"
      class="mb-6 flex flex-wrap gap-2"
    >
      <AdminSearchInput
        v-model="search"
        placeholder="Search item code or name"
        @enter="tab === 'movements' ? refreshMov() : refreshStock()"
      />
      <USelect
        v-model="locationFilter"
        :items="locationFilterItems"
        class="w-44"
      />
      <USelect
        v-if="tab === 'movements'"
        v-model="reasonFilter"
        :items="[
          { label: 'All reasons', value: 'ALL' },
          { label: 'Adjustment', value: 'ADJUSTMENT' },
          { label: 'Sale', value: 'SO_SALE' },
          { label: 'Sale cancel', value: 'SO_CANCEL' },
          { label: 'Sale return', value: 'SO_RETURN' },
          { label: 'PO receive', value: 'PO_RECEIVE' },
          { label: 'PO return', value: 'PO_RETURN' }
        ]"
        class="w-40"
      />
      <USelect
        v-model="pageSize"
        :items="[...ADMIN_PAGE_SIZE_OPTIONS]"
        class="w-32"
      />
    </div>

    <div v-if="tab === 'balances'">
      <p
        v-if="status === 'pending'"
        class="text-ink-muted"
      >
        Loading…
      </p>
      <ul class="divide-y divide-gold-300/60 border-y border-gold-300/60">
        <li
          v-for="r in balances"
          :key="r.id"
          class="flex flex-wrap justify-between gap-2 py-3 text-sm"
        >
          <span>
            {{ r.item_name || `Item #${r.item_id}` }}
            <span
              v-if="r.item_code"
              class="text-ink-muted"
            > · {{ r.item_code }}</span>
            <span class="text-ink-muted"> · {{ r.location_name || `Loc #${r.location_id}` }}</span>
          </span>
          <span class="tabular-nums">
            on hand {{ r.quantity_on_hand }} · avail {{ r.quantity_available }}
          </span>
        </li>
      </ul>
    </div>

    <div v-else-if="tab === 'movements'">
      <p
        v-if="movStatus === 'pending'"
        class="text-ink-muted"
      >
        Loading…
      </p>
      <ul class="divide-y divide-gold-300/60 border-y border-gold-300/60">
        <li
          v-for="m in movements"
          :key="m.id"
          class="py-3 text-sm"
        >
          <div class="flex justify-between gap-2">
            <span>{{ m.reason }} · item #{{ m.item_id }}</span>
            <span
              class="tabular-nums"
              :class="m.qty_delta >= 0 ? 'text-green-800' : 'text-red-700'"
            >
              {{ m.qty_delta > 0 ? '+' : '' }}{{ m.qty_delta }}
            </span>
          </div>
          <p class="mt-1 text-ink-muted">
            after {{ m.qty_after }} · {{ m.reference_type || '—' }} #{{ m.reference_id || '—' }}
          </p>
        </li>
      </ul>
    </div>

    <form
      v-else
      class="max-w-lg space-y-4"
      @submit.prevent="submitAdj"
    >
      <UFormField label="Code">
        <UInput
          v-model="adj.code"
          required
          class="w-full"
        />
      </UFormField>
      <UFormField label="Date">
        <UInput
          v-model="adj.adjustment_date"
          type="date"
          class="w-full"
        />
      </UFormField>
      <UFormField label="Item">
        <USelect
          v-model="adj.item_id"
          :items="itemOptions"
          value-key="value"
          class="w-full"
          placeholder="Select item"
        />
      </UFormField>
      <UFormField label="Location">
        <USelect
          v-model="adj.location_id"
          :items="locOptions"
          value-key="value"
          class="w-full"
          placeholder="Select location"
        />
      </UFormField>
      <UFormField label="Qty delta (+/−)">
        <UInput
          v-model.number="adj.qty_delta"
          type="number"
          required
          class="w-full"
        />
      </UFormField>
      <UFormField label="Notes">
        <UInput
          v-model="adj.notes"
          class="w-full"
        />
      </UFormField>
      <p
        v-if="adjError"
        class="text-sm text-red-700"
      >
        {{ adjError }}
      </p>
      <UButton
        type="submit"
        :loading="adjLoading"
      >
        Post adjustment
      </UButton>
    </form>

    <div
      v-if="tab !== 'adjust' && listStatus !== 'pending' && listTotal > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ listTotal }} row{{ listTotal === 1 ? '' : 's' }}
        <span v-if="listTotalPages > 1"> · page {{ page }} of {{ listTotalPages }}</span>
      </p>
      <div
        v-if="listTotalPages > 1"
        class="flex gap-2"
      >
        <UButton
          variant="outline"
          size="sm"
          :disabled="page <= 1"
          @click="page = Math.max(1, page - 1)"
        >
          Previous
        </UButton>
        <UButton
          variant="outline"
          size="sm"
          :disabled="page >= listTotalPages"
          @click="page = Math.min(listTotalPages, page + 1)"
        >
          Next
        </UButton>
      </div>
    </div>

    <p
      v-if="tab !== 'adjust' && listStatus !== 'pending' && !listRowsLength"
      class="mt-6 text-ink-muted"
    >
      No {{ tab }} match these filters.
      <button
        class="text-gold-800 underline"
        type="button"
        @click="tab === 'movements' ? refreshMov() : refreshStock()"
      >
        Refresh
      </button>
    </p>
  </AdminPage>
</template>
