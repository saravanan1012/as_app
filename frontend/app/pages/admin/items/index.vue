<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const auth = useAuthStore()
const { api } = useApi()

const search = ref('')
const statusFilter = ref('ALL')
const onlineFilter = ref('ALL')
const sellableFilter = ref('ALL')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type ItemsListResponse = {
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
  if (onlineFilter.value === 'YES') p.set('is_online_sale', 'true')
  if (onlineFilter.value === 'NO') p.set('is_online_sale', 'false')
  if (sellableFilter.value === 'YES') p.set('is_sellable', 'true')
  if (sellableFilter.value === 'NO') p.set('is_sellable', 'false')
  return p.toString()
})

const { data, refresh, status } = await useAdminAsyncData(
  'admin-items',
  () => api<ItemsListResponse>(`/items?${query.value}`),
  { watch: [query] }
)

const rows = computed(() => data.value?.data?.data || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)

watch(
  [search, statusFilter, onlineFilter, sellableFilter, pageSize],
  () => {
    if (page.value !== 1) page.value = 1
  }
)
</script>

<template>
  <AdminPage
    title="Items"
    description="Catalog products and pricing"
  >
    <template #actions>
      <UButton
        v-if="auth.hasPermission('catalog.items.write')"
        to="/admin/items/new"
      >
        New item
      </UButton>
    </template>

    <div class="mb-6 flex flex-wrap gap-2">
      <AdminSearchInput
        v-model="search"
        placeholder="Search code or name"
        @enter="refresh()"
      />
      <USelect
        v-model="statusFilter"
        :items="[
          { label: 'All statuses', value: 'ALL' },
          { label: 'Active', value: 'ACTIVE' },
          { label: 'Inactive', value: 'INACTIVE' }
        ]"
        class="w-36"
      />
      <USelect
        v-model="onlineFilter"
        :items="[
          { label: 'All online', value: 'ALL' },
          { label: 'Online yes', value: 'YES' },
          { label: 'Online no', value: 'NO' }
        ]"
        class="w-36"
      />
      <USelect
        v-model="sellableFilter"
        :items="[
          { label: 'All sellable', value: 'ALL' },
          { label: 'Sellable', value: 'YES' },
          { label: 'Not sellable', value: 'NO' }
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

    <div class="hidden overflow-x-auto md:block">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-gold-300 text-ink-muted">
          <tr>
            <th class="py-2 pr-3 font-medium">
              Code
            </th>
            <th class="py-2 pr-3 font-medium">
              Name
            </th>
            <th class="py-2 pr-3 font-medium">
              Sale
            </th>
            <th class="py-2 pr-3 font-medium">
              Online
            </th>
            <th class="py-2 pr-3 font-medium">
              Status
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
                :to="`/admin/items/${r.id}`"
                class="font-medium text-gold-800 hover:underline"
              >
                {{ r.code }}
              </NuxtLink>
            </td>
            <td class="py-3 pr-3">
              {{ r.name }}
            </td>
            <td class="py-3 pr-3 tabular-nums">
              ₹{{ Number(r.sale_price).toFixed(0) }}
            </td>
            <td class="py-3 pr-3">
              {{ r.is_online_sale ? 'Yes' : 'No' }}
            </td>
            <td class="py-3 pr-3">
              {{ r.status }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <ul class="divide-y divide-gold-300/60 border-y border-gold-300/60 md:hidden">
      <li
        v-for="r in rows"
        :key="r.id"
        class="py-3"
      >
        <NuxtLink
          :to="`/admin/items/${r.id}`"
          class="block"
        >
          <div class="flex justify-between gap-2">
            <span class="font-medium">{{ r.name }}</span>
            <span>₹{{ Number(r.sale_price).toFixed(0) }}</span>
          </div>
          <p class="mt-1 text-sm text-ink-muted">
            {{ r.code }} · {{ r.status }} · {{ r.is_online_sale ? 'Online' : 'Offline' }}
          </p>
        </NuxtLink>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && total > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ total }} item{{ total === 1 ? '' : 's' }}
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
      No items match these filters.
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
