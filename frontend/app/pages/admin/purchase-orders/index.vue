<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const auth = useAuthStore()
const { api } = useApi()

const search = ref('')
const statusFilter = ref('ALL')
const paymentFilter = ref('ALL')
const dateFrom = ref('')
const dateTo = ref('')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type PoListResponse = {
  data: Array<Record<string, any>>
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
  if (statusFilter.value !== 'ALL') p.set('status', statusFilter.value)
  if (paymentFilter.value !== 'ALL') p.set('payment_status', paymentFilter.value)
  if (dateFrom.value) p.set('date_from', dateFrom.value)
  if (dateTo.value) p.set('date_to', dateTo.value)
  return p.toString()
})

const { data, refresh, status } = await useAdminAsyncData(
  'admin-po',
  () => api<PoListResponse>(`/purchase-orders?${query.value}`),
  { watch: [query] }
)

const rows = computed(() => data.value?.data?.data || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)

watch(
  [search, statusFilter, paymentFilter, dateFrom, dateTo, pageSize],
  () => {
    if (page.value !== 1) page.value = 1
  }
)
</script>

<template>
  <AdminPage
    title="Purchase orders"
    description="PO + GRN receive"
  >
    <template #actions>
      <UButton
        v-if="auth.hasPermission('purchase.orders.write')"
        to="/admin/purchase-orders/new"
      >
        New PO
      </UButton>
    </template>

    <div class="mb-6 flex flex-wrap gap-2">
      <AdminSearchInput
        v-model="search"
        placeholder="Code, supplier, invoice…"
        @enter="refresh()"
      />
      <USelect
        v-model="statusFilter"
        :items="[
          { label: 'All statuses', value: 'ALL' },
          { label: 'Draft', value: 'DRAFT' },
          { label: 'Ordered', value: 'ORDERED' },
          { label: 'Partial received', value: 'PARTIAL_RECEIVED' },
          { label: 'Received', value: 'RECEIVED' },
          { label: 'Cancelled', value: 'CANCELLED' },
          { label: 'Returned', value: 'RETURNED' }
        ]"
        class="w-44"
      />
      <USelect
        v-model="paymentFilter"
        :items="[
          { label: 'All payments', value: 'ALL' },
          { label: 'Unpaid', value: 'UNPAID' },
          { label: 'Paid', value: 'PAID' }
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

    <!-- Desktop table -->
    <div class="hidden overflow-x-auto md:block">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-gold-300 text-ink-muted">
          <tr>
            <th class="py-2 pr-3 font-medium">
              Code
            </th>
            <th class="py-2 pr-3 font-medium">
              Date
            </th>
            <th class="py-2 pr-3 font-medium">
              Supplier
            </th>
            <th class="py-2 pr-3 font-medium">
              Status
            </th>
            <th class="py-2 pr-3 font-medium">
              Payment
            </th>
            <th class="py-2 pr-3 text-right font-medium">
              Total
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="r in rows"
            :key="r.id"
            class="border-b border-gold-300/50"
          >
            <td class="py-3 pr-3">
              <NuxtLink
                :to="`/admin/purchase-orders/${r.id}`"
                class="font-medium text-gold-800 hover:underline"
              >
                {{ r.order_code }}
              </NuxtLink>
            </td>
            <td class="py-3 pr-3">
              {{ r.order_date }}
            </td>
            <td class="py-3 pr-3">
              {{ r.supplier_name || '—' }}
            </td>
            <td class="py-3 pr-3">
              {{ r.status }}
            </td>
            <td class="py-3 pr-3">
              {{ r.payment_status }}
            </td>
            <td class="py-3 text-right tabular-nums">
              ₹{{ Number(r.total_purchase_cost).toFixed(0) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Mobile cards -->
    <ul class="divide-y divide-gold-300/60 border-y border-gold-300/60 md:hidden">
      <li
        v-for="r in rows"
        :key="r.id"
        class="py-3"
      >
        <NuxtLink
          :to="`/admin/purchase-orders/${r.id}`"
          class="block"
        >
          <div class="flex justify-between gap-2">
            <span class="font-medium">{{ r.order_code }}</span>
            <span class="tabular-nums">₹{{ Number(r.total_purchase_cost).toFixed(0) }}</span>
          </div>
          <p class="mt-1 text-sm text-ink-muted">
            {{ r.order_date }} · {{ r.supplier_name || '—' }} · {{ r.status }} · {{ r.payment_status }}
          </p>
        </NuxtLink>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && total > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ total }} order{{ total === 1 ? '' : 's' }}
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
      No purchase orders match these filters.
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
