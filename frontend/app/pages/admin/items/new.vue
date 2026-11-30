<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const { api } = useApi()
const form = reactive({
  code: '',
  name: '',
  description: '',
  sale_price: 0,
  mrp: 0,
  cost_price: 0,
  unit_of_measure: 'PCS',
  category: 'GENERAL',
  is_sellable: true,
  is_online_sale: false,
  sale_price_includes_gst: true,
  tax_category_id: null as number | null,
  status: 'ACTIVE'
})
const error = ref('')
const loading = ref(false)
const mrpTouched = ref(false)

watch(
  () => form.sale_price,
  (sale) => {
    if (!mrpTouched.value || Number(form.mrp) <= 0 || Number(form.mrp) === Number(sale)) {
      form.mrp = Number(sale) || 0
      mrpTouched.value = false
    }
  }
)

const { data: taxCatsRes } = await useAdminAsyncData('new-item-tax-categories', () =>
  api<Array<Record<string, any>>>('/tax-categories')
)
const taxOptions = computed(() => {
  const rows = Array.isArray(taxCatsRes.value?.data) ? taxCatsRes.value!.data : []
  return [
    { label: 'None (0%)', value: null as number | null },
    ...rows.map((t: any) => ({
      label: `${t.code} — ${t.gst_rate}%`,
      value: t.id as number
    }))
  ]
})

const { data: catsRes } = await useAdminAsyncData('new-item-categories', () =>
  api<string[]>('/items/categories')
)
const categoryOptions = ref<string[]>([])
watch(
  catsRes,
  (res) => {
    const rows = Array.isArray(res?.data) ? res.data : []
    const set = new Set(rows.map(c => String(c).trim().toUpperCase()).filter(Boolean))
    if (form.category) set.add(form.category.trim().toUpperCase())
    categoryOptions.value = [...set].sort()
  },
  { immediate: true }
)

function onCreateCategory(item: string) {
  const v = item.trim().toUpperCase()
  if (!v) return
  if (!categoryOptions.value.includes(v)) {
    categoryOptions.value = [...categoryOptions.value, v].sort()
  }
  form.category = v
}

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const body = {
      ...form,
      category: (form.category || 'GENERAL').trim().toUpperCase() || 'GENERAL'
    }
    const res = await api<{ id: number }>('/items', { method: 'POST', body })
    await navigateTo(`/admin/items/${res.data.id}`)
  } catch (e: unknown) {
    error.value = (e as { data?: { message?: string } })?.data?.message || 'Failed'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AdminPage
    title="New item"
    description="Add a catalog product"
  >
    <form
      class="max-w-lg space-y-4"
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
      <UFormField label="Description">
        <UTextarea
          v-model="form.description"
          class="w-full"
        />
      </UFormField>
      <div class="grid grid-cols-2 gap-3">
        <UFormField label="Sale price">
          <UInput
            v-model.number="form.sale_price"
            type="number"
            step="0.01"
            min="0"
            class="w-full"
          />
        </UFormField>
        <UFormField
          label="MRP"
          hint="Shown struck through when higher than sale price"
        >
          <UInput
            v-model.number="form.mrp"
            type="number"
            step="0.01"
            min="0"
            class="w-full"
            @input="mrpTouched = true"
          />
        </UFormField>
      </div>
      <UFormField label="Cost price">
        <UInput
          v-model.number="form.cost_price"
          type="number"
          step="0.01"
          class="w-full"
        />
      </UFormField>
      <UFormField label="Unit">
        <UInput
          v-model="form.unit_of_measure"
          class="w-full"
        />
      </UFormField>
      <UFormField
        label="Category"
        hint="Pick an existing category or type a new one"
      >
        <UInputMenu
          v-model="form.category"
          :items="categoryOptions"
          create-item
          placeholder="e.g. NAPKINS"
          class="w-full"
          @create="onCreateCategory"
        />
      </UFormField>
      <UFormField label="Tax category (GST %)">
        <USelect
          v-model="form.tax_category_id"
          :items="taxOptions"
          class="w-full"
        />
      </UFormField>
      <div class="flex flex-wrap gap-4 text-sm">
        <label class="flex items-center gap-2">
          <input
            v-model="form.is_sellable"
            type="checkbox"
          >
          Sellable
        </label>
        <label class="flex items-center gap-2">
          <input
            v-model="form.is_online_sale"
            type="checkbox"
          >
          Online (Store)
        </label>
        <label class="flex items-center gap-2">
          <input
            v-model="form.sale_price_includes_gst"
            type="checkbox"
          >
          Price includes GST
        </label>
      </div>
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
  </AdminPage>
</template>
