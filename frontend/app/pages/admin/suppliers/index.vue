<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const auth = useAuthStore()
const { api } = useApi()
const showNew = ref(false)

const search = ref('')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type SuppliersListResponse = {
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
  return p.toString()
})

const { data, refresh, status } = await useAdminAsyncData(
  'admin-suppliers',
  () => api<SuppliersListResponse>(`/suppliers?${query.value}`),
  { watch: [query] }
)

const rows = computed(() => data.value?.data?.data || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)

watch(
  [search, pageSize],
  () => {
    if (page.value !== 1) page.value = 1
  }
)

const form = reactive({
  code: '',
  name: '',
  phone: '',
  email: '',
  gstin: '',
  contact_person: ''
})
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await api('/suppliers', { method: 'POST', body: { ...form } })
    Object.assign(form, { code: '', name: '', phone: '', email: '', gstin: '', contact_person: '' })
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
    title="Suppliers"
    description="Purchase vendors"
  >
    <template #actions>
      <UButton
        v-if="auth.hasPermission('suppliers.write')"
        @click="showNew = !showNew"
      >
        {{ showNew ? 'Cancel' : 'New supplier' }}
      </UButton>
    </template>

    <form
      v-if="showNew"
      class="mb-8 max-w-lg space-y-3 border-b border-gold-300/60 pb-8"
      @submit.prevent="submit"
    >
      <UFormField label="Code">
        <UInput
          v-model="form.code"
          required
          class="w-full"
        />
      </UFormField>
      <UFormField label="Name">
        <UInput
          v-model="form.name"
          required
          class="w-full"
        />
      </UFormField>
      <div class="grid grid-cols-2 gap-2">
        <UInput
          v-model="form.phone"
          placeholder="Phone"
        />
        <UInput
          v-model="form.email"
          placeholder="Email"
        />
      </div>
      <UInput
        v-model="form.gstin"
        placeholder="GSTIN"
        class="w-full"
      />
      <UInput
        v-model="form.contact_person"
        placeholder="Contact person"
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
        Create
      </UButton>
    </form>

    <div class="mb-6 flex flex-wrap gap-2">
      <AdminSearchInput
        v-model="search"
        placeholder="Search code, name, phone…"
        @enter="refresh()"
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
        <div class="flex justify-between gap-2">
          <span class="font-medium">{{ r.name }}</span>
          <span class="text-sm text-ink-muted">{{ r.code }}</span>
        </div>
        <p class="mt-1 text-sm text-ink-muted">
          {{ r.phone || '—' }} · {{ r.gstin || 'no GSTIN' }}
        </p>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && total > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ total }} supplier{{ total === 1 ? '' : 's' }}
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
      No suppliers match these filters.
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
