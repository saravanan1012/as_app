<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const { api } = useApi()

const search = ref('')
const actionFilter = ref('ALL')
const entityFilter = ref('ALL')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type AuditListResponse = {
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
  if (actionFilter.value !== 'ALL') p.set('action', actionFilter.value)
  if (entityFilter.value !== 'ALL') p.set('entity_type', entityFilter.value)
  return p.toString()
})

const { data, refresh, status } = await useAdminAsyncData(
  'admin-audit',
  () => api<AuditListResponse>(`/audit-logs?${query.value}`),
  { watch: [query] }
)

const rows = computed(() => data.value?.data?.data || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)

watch(
  [search, actionFilter, entityFilter, pageSize],
  () => {
    if (page.value !== 1) page.value = 1
  }
)
</script>

<template>
  <AdminPage
    title="Audit"
    description="Change history for this vendor"
  >
    <div class="mb-6 flex flex-wrap gap-2">
      <AdminSearchInput
        v-model="search"
        placeholder="Search action, entity, user"
        @enter="refresh()"
      />
      <USelect
        v-model="actionFilter"
        :items="[
          { label: 'All actions', value: 'ALL' },
          { label: 'Create', value: 'CREATE' },
          { label: 'Update', value: 'UPDATE' },
          { label: 'Delete', value: 'DELETE' }
        ]"
        class="w-36"
      />
      <USelect
        v-model="entityFilter"
        :items="[
          { label: 'All entities', value: 'ALL' },
          { label: 'Item', value: 'item' },
          { label: 'Customer', value: 'customer' },
          { label: 'Sale order', value: 'SALE_ORDER' },
          { label: 'Purchase order', value: 'PURCHASE_ORDER' },
          { label: 'Stock adjustment', value: 'STOCK_ADJUSTMENT' },
          { label: 'Goods receipt', value: 'GOODS_RECEIPT' },
          { label: 'Sale return', value: 'SALE_RETURN' }
        ]"
        class="w-44"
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
        class="py-3 text-sm"
      >
        <div class="flex flex-wrap justify-between gap-2">
          <span class="font-medium">{{ r.action }} · {{ r.entity_type }} #{{ r.entity_id }}</span>
          <span class="text-ink-muted">{{ r.created_at }}</span>
        </div>
        <p class="mt-1 text-ink-muted">
          {{ r.user_name || 'system' }}
        </p>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && total > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ total }} entr{{ total === 1 ? 'y' : 'ies' }}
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
      No audit entries match these filters.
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
