<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const auth = useAuthStore()
const { api } = useApi()

const partyType = ref('ALL')
const acquisition = ref('ALL')
const search = ref('')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type CustomersListResponse = {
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
  if (partyType.value && partyType.value !== 'ALL') p.set('party_type', partyType.value)
  if (acquisition.value && acquisition.value !== 'ALL') p.set('acquisition_source', acquisition.value)
  if (search.value.trim()) p.set('search', search.value.trim())
  return p.toString()
})

const { data, refresh, status } = await useAdminAsyncData(
  'admin-customers',
  () => api<CustomersListResponse>(`/customers?${query.value}`),
  { watch: [query] }
)

const rows = computed(() => data.value?.data?.data || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)

watch(
  [search, partyType, acquisition, pageSize],
  () => {
    if (page.value !== 1) page.value = 1
  }
)
</script>

<template>
  <AdminPage
    title="Customers"
    description="Map distributors, dealers, retailers, and customers (with parent links). No self-registration required — use Users only for vendor staff."
  >
    <template #actions>
      <UButton
        v-if="auth.hasPermission('customers.write')"
        to="/admin/customers/new"
      >
        New party
      </UButton>
    </template>

    <div class="mb-6 flex flex-wrap gap-2">
      <AdminSearchInput
        v-model="search"
        placeholder="Search name, phone, email"
        @enter="refresh()"
      />
      <USelect
        v-model="partyType"
        :items="[
          { label: 'All types', value: 'ALL' },
          { label: 'Distributor', value: 'DISTRIBUTOR' },
          { label: 'Dealer', value: 'DEALER' },
          { label: 'Retailer', value: 'RETAILER' },
          { label: 'Customer', value: 'CUSTOMER' }
        ]"
        class="w-40"
      />
      <USelect
        v-model="acquisition"
        :items="[
          { label: 'All sources', value: 'ALL' },
          { label: 'Online', value: 'ONLINE' },
          { label: 'Walk-in', value: 'WALK_IN' },
          { label: 'FB lead', value: 'FB_LEAD' },
          { label: 'Referral', value: 'REFERRAL' },
          { label: 'Phone', value: 'PHONE' },
          { label: 'Other', value: 'OTHER' }
        ]"
        class="w-40"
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
        class="py-3"
      >
        <NuxtLink
          :to="`/admin/customers/${r.id}`"
          class="block"
        >
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <span class="font-display text-lg">{{ r.name }}</span>
            <span class="text-xs uppercase tracking-wide text-gold-800">{{ r.party_type }}</span>
          </div>
          <p class="mt-1 text-sm text-ink-muted">
            {{ r.acquisition_source || '—' }}
            <span v-if="r.parent_name"> · under {{ r.parent_name }}</span>
            <span v-else-if="r.parent_id"> · parent #{{ r.parent_id }}</span>
            <span v-if="r.user_id"> · portal login</span>
            <span v-if="r.phone"> · {{ r.phone }}</span>
          </p>
        </NuxtLink>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && total > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ total }} part{{ total === 1 ? 'y' : 'ies' }}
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
      No parties match these filters.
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
