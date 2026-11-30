<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const auth = useAuthStore()
const { api } = useApi()
const showNew = ref(false)
const editing = ref<Record<string, any> | null>(null)

const search = ref('')
const roleFilter = ref('ALL')
const statusFilter = ref('ALL')
const page = ref(1)
const pageSize = ref(ADMIN_DEFAULT_PAGE_SIZE)

type UsersListResponse = {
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
  if (roleFilter.value !== 'ALL') p.set('role', roleFilter.value)
  if (statusFilter.value !== 'ALL') p.set('status', statusFilter.value)
  return p.toString()
})

const { data, refresh, status } = await useAdminAsyncData(
  'admin-users',
  () => api<UsersListResponse>(`/users?${query.value}`),
  { watch: [query] }
)

const rows = computed(() => data.value?.data?.data || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)
const canWrite = computed(() => auth.hasPermission('users.write'))

watch(
  [search, roleFilter, statusFilter, pageSize],
  () => {
    if (page.value !== 1) page.value = 1
  }
)

const form = reactive({
  email: '',
  name: '',
  password: '',
  role: 'STAFF',
  phone: ''
})
const editForm = reactive({
  name: '',
  role: 'STAFF',
  phone: ''
})
const error = ref('')
const editError = ref('')
const actionMsg = ref('')
const loading = ref(false)
const editLoading = ref(false)
const actionId = ref<number | null>(null)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await api('/users', { method: 'POST', body: { ...form } })
    Object.assign(form, { email: '', name: '', password: '', role: 'STAFF', phone: '' })
    showNew.value = false
    await refresh()
  } catch (e: unknown) {
    error.value = (e as { data?: { message?: string } })?.data?.message || 'Failed'
  } finally {
    loading.value = false
  }
}

function openEdit(r: Record<string, any>) {
  editing.value = r
  editForm.name = r.name || ''
  editForm.role = r.role || 'STAFF'
  editForm.phone = r.phone || ''
  editError.value = ''
}

async function saveEdit() {
  if (!editing.value) return
  editError.value = ''
  editLoading.value = true
  try {
    await api(`/users/${editing.value.id}`, {
      method: 'PATCH',
      body: {
        name: editForm.name,
        role: editForm.role,
        phone: editForm.phone || null
      }
    })
    editing.value = null
    await refresh()
  } catch (e: unknown) {
    editError.value = (e as { data?: { message?: string } })?.data?.message || 'Update failed'
  } finally {
    editLoading.value = false
  }
}

async function setStatus(r: Record<string, any>, next: 'ACTIVE' | 'INACTIVE') {
  actionMsg.value = ''
  actionId.value = r.id
  try {
    await api(`/users/${r.id}`, {
      method: 'PATCH',
      body: { status: next }
    })
    actionMsg.value = next === 'ACTIVE' ? `${r.name} activated` : `${r.name} deactivated`
    await refresh()
  } catch (e: unknown) {
    actionMsg.value = (e as { data?: { message?: string } })?.data?.message || 'Status update failed'
  } finally {
    actionId.value = null
  }
}

async function sendReset(r: Record<string, any>) {
  actionMsg.value = ''
  actionId.value = r.id
  try {
    const res = await api<{ email: string }>(`/users/${r.id}/send-password-reset`, {
      method: 'POST'
    })
    actionMsg.value = `Reset email sent to ${res.data?.email || r.email}`
  } catch (e: unknown) {
    actionMsg.value = (e as { data?: { message?: string } })?.data?.message || 'Could not send reset email'
  } finally {
    actionId.value = null
  }
}
</script>

<template>
  <AdminPage
    title="Users"
    description="Vendor staff only (Admin / Manager / Staff). Deactivate instead of delete. Password resets are emailed to the user."
  >
    <template #actions>
      <UButton
        v-if="canWrite"
        @click="showNew = !showNew"
      >
        {{ showNew ? 'Cancel' : 'Invite' }}
      </UButton>
    </template>

    <form
      v-if="showNew"
      class="mb-8 max-w-lg space-y-3 border-b border-gold-300/60 pb-8"
      @submit.prevent="submit"
    >
      <UFormField label="Name">
        <UInput
          v-model="form.name"
          required
          class="w-full"
        />
      </UFormField>
      <UFormField label="Email">
        <UInput
          v-model="form.email"
          type="email"
          required
          class="w-full"
        />
      </UFormField>
      <UFormField label="Password">
        <UInput
          v-model="form.password"
          type="password"
          required
          minlength="8"
          class="w-full"
        />
      </UFormField>
      <UFormField label="Role">
        <USelect
          v-model="form.role"
          :items="[
            { label: 'Admin', value: 'ADMIN' },
            { label: 'Manager', value: 'MANAGER' },
            { label: 'Staff', value: 'STAFF' }
          ]"
          class="w-full"
        />
      </UFormField>
      <UInput
        v-model="form.phone"
        placeholder="Phone"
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
        placeholder="Search name, email, phone"
        @enter="refresh()"
      />
      <USelect
        v-model="roleFilter"
        :items="[
          { label: 'All roles', value: 'ALL' },
          { label: 'Admin', value: 'ADMIN' },
          { label: 'Manager', value: 'MANAGER' },
          { label: 'Staff', value: 'STAFF' }
        ]"
        class="w-36"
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
        v-model="pageSize"
        :items="[...ADMIN_PAGE_SIZE_OPTIONS]"
        class="w-32"
      />
    </div>

    <p
      v-if="actionMsg"
      class="mb-4 text-sm text-ink-muted"
    >
      {{ actionMsg }}
    </p>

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
        class="flex flex-wrap items-start justify-between gap-3 py-3"
      >
        <div>
          <p class="font-medium">
            {{ r.name }}
          </p>
          <p class="mt-1 text-sm text-ink-muted">
            {{ r.email }} · {{ r.role }}
            <span
              v-if="r.phone"
              class="ml-1"
            >· {{ r.phone }}</span>
          </p>
          <p class="mt-1 text-xs uppercase tracking-wide text-ink-muted">
            {{ r.status }}
          </p>
        </div>
        <div
          v-if="canWrite"
          class="flex flex-wrap gap-2"
        >
          <UButton
            size="sm"
            variant="outline"
            :disabled="actionId === r.id"
            @click="openEdit(r)"
          >
            Edit
          </UButton>
          <UButton
            v-if="r.status === 'ACTIVE'"
            size="sm"
            color="neutral"
            variant="soft"
            :loading="actionId === r.id"
            @click="setStatus(r, 'INACTIVE')"
          >
            Deactivate
          </UButton>
          <UButton
            v-else
            size="sm"
            variant="soft"
            :loading="actionId === r.id"
            @click="setStatus(r, 'ACTIVE')"
          >
            Activate
          </UButton>
          <UButton
            size="sm"
            variant="outline"
            :disabled="r.status !== 'ACTIVE'"
            :loading="actionId === r.id"
            @click="sendReset(r)"
          >
            Email reset
          </UButton>
        </div>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && total > 0"
      class="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm"
    >
      <p class="text-ink-muted">
        {{ total }} user{{ total === 1 ? '' : 's' }}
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
      No users match these filters.
      <button
        class="text-gold-800 underline"
        type="button"
        @click="refresh()"
      >
        Refresh
      </button>
    </p>

    <UModal
      :open="!!editing"
      title="Edit user"
      :description="editing?.email || ''"
      @update:open="(v: boolean) => { if (!v) editing = null }"
    >
      <template #body>
        <form
          class="space-y-4"
          @submit.prevent="saveEdit"
        >
          <UFormField label="Name">
            <UInput
              v-model="editForm.name"
              required
              class="w-full"
            />
          </UFormField>
          <UFormField label="Role">
            <USelect
              v-model="editForm.role"
              :items="[
                { label: 'Admin', value: 'ADMIN' },
                { label: 'Manager', value: 'MANAGER' },
                { label: 'Staff', value: 'STAFF' }
              ]"
              class="w-full"
            />
          </UFormField>
          <UFormField label="Phone">
            <UInput
              v-model="editForm.phone"
              class="w-full"
            />
          </UFormField>
          <p
            v-if="editError"
            class="text-sm text-red-700"
          >
            {{ editError }}
          </p>
        </form>
      </template>
      <template #footer="{ close }">
        <div class="flex justify-end gap-2">
          <UButton
            color="neutral"
            variant="ghost"
            @click="close()"
          >
            Cancel
          </UButton>
          <UButton
            :loading="editLoading"
            @click="saveEdit"
          >
            Save
          </UButton>
        </div>
      </template>
    </UModal>
  </AdminPage>
</template>
