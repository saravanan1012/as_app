<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const auth = useAuthStore()
const { api } = useApi()
const showNew = ref(false)

const search = ref('')
const directionFilter = ref('ALL')
const methodFilter = ref('ALL')
const dateFrom = ref('')
const dateTo = ref('')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type TxRow = {
  id: number
  transaction_date: string
  type?: string | null
  direction?: string | null
  amount: number
  reference_type?: string | null
  reference_id?: number | null
  reference_number?: string | null
  reference_label?: string | null
  payment_method?: string | null
  notes?: string | null
}

type TxListResponse = {
  data: Array<TxRow>
  pagination?: {
    page: number
    pageSize: number
    total: number
    totalPages: number
  }
}

const query = computed(() => {
  const p = new URLSearchParams()
  p.set('page', String(page.value))
  p.set('page_size', pageSize.value)
  if (search.value.trim()) p.set('search', search.value.trim())
  if (directionFilter.value !== 'ALL') p.set('direction', directionFilter.value)
  if (methodFilter.value !== 'ALL') p.set('payment_method', methodFilter.value)
  if (dateFrom.value) p.set('date_from', dateFrom.value)
  if (dateTo.value) p.set('date_to', dateTo.value)
  return p.toString()
})

const { data, refresh, status } = await useAdminAsyncData(
  'admin-tx',
  () => api<TxListResponse>(`/transactions?${query.value}`),
  { watch: [query] }
)

const rows = computed(() => data.value?.data?.data || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)

watch(
  [search, directionFilter, methodFilter, dateFrom, dateTo, pageSize],
  () => {
    if (page.value !== 1) page.value = 1
  }
)

const form = reactive({
  transaction_date: new Date().toISOString().slice(0, 10),
  amount: 0,
  type: 'PAYMENT',
  direction: 'IN',
  payment_method: 'CASH',
  reference_type: '',
  reference_id: null as number | null,
  reference_number: '',
  notes: ''
})
const error = ref('')
const loading = ref(false)

function referenceLink(r: TxRow): string | null {
  if (!r.reference_id) return null
  if (r.reference_type === 'SALE_ORDER') return `/admin/sales-orders/${r.reference_id}`
  if (r.reference_type === 'PURCHASE_ORDER') return `/admin/purchase-orders/${r.reference_id}`
  return null
}

function referenceCaption(r: TxRow): string {
  if (r.reference_label) return r.reference_label
  if (r.reference_type && r.reference_id) return `${r.reference_type} #${r.reference_id}`
  return ''
}

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const body: Record<string, unknown> = {
      transaction_date: form.transaction_date,
      amount: form.amount,
      type: form.type,
      direction: form.direction,
      payment_method: form.payment_method,
      notes: form.notes || null
    }
    if (form.reference_type) {
      body.reference_type = form.reference_type
      if (form.reference_id != null) body.reference_id = form.reference_id
    }
    if (form.reference_number.trim()) body.reference_number = form.reference_number.trim()
    await api('/transactions', { method: 'POST', body })
    form.amount = 0
    form.notes = ''
    form.reference_type = ''
    form.reference_id = null
    form.reference_number = ''
    showNew.value = false
    await refresh()
  } catch (e: unknown) {
    error.value = (e as { data?: { message?: string } })?.data?.message || 'Failed'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AdminPage
    title="Transactions"
    description="Payments and cash movements"
  >
    <template #actions>
      <UButton
        v-if="auth.hasPermission('transactions.write')"
        @click="showNew = !showNew"
      >
        {{ showNew ? 'Cancel' : 'Record' }}
      </UButton>
    </template>

    <form
      v-if="showNew"
      class="mb-8 max-w-lg space-y-3 border-b border-gold-300/60 pb-8"
      @submit.prevent="submit"
    >
      <UFormField label="Date">
        <UInput
          v-model="form.transaction_date"
          type="date"
          class="w-full"
          required
        />
      </UFormField>
      <UFormField label="Amount">
        <UInput
          v-model.number="form.amount"
          type="number"
          step="0.01"
          class="w-full"
          required
        />
      </UFormField>
      <div class="grid grid-cols-2 gap-2">
        <USelect
          v-model="form.direction"
          :items="[
            { label: 'In', value: 'IN' },
            { label: 'Out', value: 'OUT' }
          ]"
        />
        <USelect
          v-model="form.payment_method"
          :items="[
            { label: 'Cash', value: 'CASH' },
            { label: 'UPI', value: 'UPI' },
            { label: 'Bank', value: 'BANK' },
            { label: 'Card', value: 'CARD' }
          ]"
        />
      </div>
      <div class="grid grid-cols-2 gap-2">
        <USelect
          v-model="form.reference_type"
          :items="[
            { label: 'No linked order', value: '' },
            { label: 'Sale order', value: 'SALE_ORDER' },
            { label: 'Purchase order', value: 'PURCHASE_ORDER' }
          ]"
        />
        <UInput
          v-model.number="form.reference_id"
          type="number"
          placeholder="Order id"
          class="w-full"
          :disabled="!form.reference_type"
        />
      </div>
      <UInput
        v-model="form.reference_number"
        placeholder="Payment ref / UTR (optional)"
        class="w-full"
      />
      <UInput
        v-model="form.notes"
        placeholder="Notes"
        class="w-full"
      />
      <p
        v-if="error"
        class="text-sm text-red-700"
      >
        {{ error }}
      </p>
      <UButton
        type="submit"
        :loading="loading"
      >
        Save
      </UButton>
    </form>

    <div class="mb-6 flex flex-wrap gap-2">
      <AdminSearchInput
        v-model="search"
        placeholder="Search notes, method…"
        @enter="refresh()"
      />
      <USelect
        v-model="directionFilter"
        :items="[
          { label: 'All directions', value: 'ALL' },
          { label: 'In', value: 'IN' },
          { label: 'Out', value: 'OUT' }
        ]"
        class="w-36"
      />
      <USelect
        v-model="methodFilter"
        :items="[
          { label: 'All methods', value: 'ALL' },
          { label: 'Cash', value: 'CASH' },
          { label: 'UPI', value: 'UPI' },
          { label: 'Bank', value: 'BANK' },
          { label: 'Card', value: 'CARD' }
        ]"
        class="w-36"
      />
      <UInput
        v-model="dateFrom"
        type="date"
        class="w-40"
        aria-label="From date"
      />
      <UInput
        v-model="dateTo"
        type="date"
        class="w-40"
        aria-label="To date"
      />
      <USelect
        v-model="pageSize"
        :items="[...ADMIN_PAGE_SIZE_OPTIONS]"
        class="w-32"
      />
    </div>

    <p
      v-if="status === 'pending'"
      class="text-ink-muted"
    >
      Loading…
    </p>

    <ul class="divide-y divide-gold-300/60 border-y border-gold-300/60">
      <li
        v-for="r in rows"
        :key="r.id"
        class="flex flex-wrap justify-between gap-2 py-3 text-sm"
      >
        <div class="min-w-0 flex-1">
          <p class="font-medium">
            {{ r.transaction_date }} · {{ r.payment_method || r.type || '—' }}
          </p>
          <p class="mt-1 text-ink-muted">
            <template v-if="referenceLink(r)">
              <NuxtLink
                :to="referenceLink(r)!"
                class="text-gold-800 hover:underline"
              >
                {{ referenceCaption(r) }}
              </NuxtLink>
              <span v-if="r.notes"> · {{ r.notes }}</span>
            </template>
            <template v-else>
              {{ r.notes || referenceCaption(r) || '—' }}
            </template>
          </p>
          <p
            v-if="r.reference_number"
            class="mt-0.5 text-xs text-ink-muted"
          >
            Ref {{ r.reference_number }}
          </p>
        </div>
        <span
          class="tabular-nums font-semibold"
          :class="r.direction === 'OUT' ? 'text-red-700' : 'text-green-800'"
        >
          {{ r.direction === 'OUT' ? '−' : '+' }}₹{{ Number(r.amount).toFixed(0) }}
        </span>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && total > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ total }} transaction{{ total === 1 ? '' : 's' }}
        <span v-if="totalPages > 1"> · page {{ page }} of {{ totalPages }}</span>
      </p>
      <div
        v-if="totalPages > 1"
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
          :disabled="page >= totalPages"
          @click="page = Math.min(totalPages, page + 1)"
        >
          Next
        </UButton>
      </div>
    </div>

    <p
      v-if="status !== 'pending' && !rows.length"
      class="mt-6 text-ink-muted"
    >
      No transactions match these filters.
      <button
        class="text-gold-800 underline"
        type="button"
        @click="refresh()"
      >
        Refresh
      </button>
    </p>
  </AdminPage>
</template>
