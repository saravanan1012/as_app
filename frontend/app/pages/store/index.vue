<script setup lang="ts">
definePageMeta({ middleware: ['store-enabled'] })

const { api } = useApi()
const cart = useCartStore()
const vendor = useVendorStore()
const { tryAddToCart } = useCartFeedback()

const search = ref('')
const debouncedSearch = ref('')
const category = ref('ALL')
const minRating = ref(0)
const minPrice = ref<number | null>(null)
const maxPrice = ref<number | null>(null)
const page = ref(1)
const pageSize = 50

let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(search, (v) => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    debouncedSearch.value = v.trim()
  }, 300)
})

watch(
  [debouncedSearch, category, minRating, minPrice, maxPrice],
  () => {
    if (page.value !== 1) page.value = 1
  }
)

type StoreProduct = {
  id: number
  name: string
  sale_price: number
  mrp?: number
  available_qty: number
  primary_image?: string | null
  description?: string
  category?: string
  avg_rating?: number | null
  review_count?: number
}

type StoreProductsResponse = {
  data: StoreProduct[]
  categories?: string[]
  pagination?: {
    page: number
    pageSize: number
    total: number
    totalPages: number
  }
}

function priceParam(v: number | null | '') {
  if (v === null || v === '' || v === undefined) return null
  const n = Number(v)
  return Number.isFinite(n) && n >= 0 ? n : null
}

const query = computed(() => {
  const p = new URLSearchParams()
  p.set('page', String(page.value))
  p.set('page_size', String(pageSize))
  if (debouncedSearch.value) p.set('search', debouncedSearch.value)
  if (category.value && category.value !== 'ALL') p.set('category', category.value)
  if (minRating.value > 0) p.set('min_rating', String(minRating.value))
  const minP = priceParam(minPrice.value as number | null | '')
  const maxP = priceParam(maxPrice.value as number | null | '')
  if (minP != null) p.set('min_price', String(minP))
  if (maxP != null) p.set('max_price', String(maxP))
  return p.toString()
})

const { data, status } = await useAsyncData(
  'store-products',
  () => api<StoreProductsResponse>(`/store/products?${query.value}`),
  { watch: [query] }
)

const products = computed(() => data.value?.data?.data || [])
const categories = computed(() => data.value?.data?.categories || [])
const pagination = computed(() => data.value?.data?.pagination)
const total = computed(() => pagination.value?.total ?? 0)
const totalPages = computed(() => pagination.value?.totalPages ?? 0)

const categoryOptions = computed(() => [
  { label: 'All categories', value: 'ALL' },
  ...categories.value.map(c => ({ label: c, value: c }))
])

const ratingOptions = [
  { label: 'Any rating', value: 0 },
  { label: '4★ & up', value: 4 },
  { label: '3★ & up', value: 3 },
  { label: '2★ & up', value: 2 },
  { label: '1★ & up', value: 1 }
]

function add(p: StoreProduct) {
  tryAddToCart({
    item_id: p.id,
    name: p.name,
    sale_price: Number(p.sale_price),
    primary_image: p.primary_image,
    available_qty: p.available_qty
  })
}

function isOutOfStock(p: { available_qty: number }) {
  return Number(p.available_qty) <= 0
}

const hasActiveFilters = computed(() =>
  Boolean(
    debouncedSearch.value
    || (category.value && category.value !== 'ALL')
    || minRating.value > 0
    || priceParam(minPrice.value as number | null | '') != null
    || priceParam(maxPrice.value as number | null | '') != null
  )
)

function clearFilters() {
  search.value = ''
  debouncedSearch.value = ''
  category.value = 'ALL'
  minRating.value = 0
  minPrice.value = null
  maxPrice.value = null
  page.value = 1
}

usePageSeo({
  title: () => `Shop online · ${vendor.brandName}`,
  description: () =>
    `Browse and buy ${vendor.brandName} products online — secure checkout, cart, and delivery.`,
  path: '/store',
  // Filter/query variants should not be indexed as separate pages
  robots: () => (hasActiveFilters.value || page.value > 1 ? 'noindex, follow' : 'index, follow')
})
</script>

<template>
  <div class="mx-auto max-w-6xl px-4 py-10 sm:px-6">
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="text-sm uppercase tracking-[0.2em] text-gold-800">
          Store
        </p>
        <h1 class="font-display mt-1 text-4xl text-ink">
          {{ vendor.brandName }}
        </h1>
        <p class="mt-2 text-ink-muted">
          Online catalog — cart & checkout
        </p>
      </div>
      <UButton
        to="/store/cart"
        size="lg"
        trailing-icon="i-lucide-arrow-right"
        class="cursor-pointer"
      >
        Cart ({{ cart.count }})
      </UButton>
    </div>

    <div class="mt-8 flex flex-wrap items-end gap-2">
      <UFormField label="Search">
        <UInput
          v-model="search"
          placeholder="Search products…"
          class="w-48 sm:w-56"
          :ui="{ trailing: 'pe-1' }"
        >
          <template
            v-if="search"
            #trailing
          >
            <UButton
              color="neutral"
              variant="link"
              size="sm"
              icon="i-lucide-x"
              aria-label="Clear search"
              @click="search = ''"
            />
          </template>
        </UInput>
      </UFormField>
      <UFormField label="Category">
        <USelect
          v-model="category"
          :items="categoryOptions"
          class="w-40"
        />
      </UFormField>
      <UFormField label="Rating">
        <USelect
          v-model="minRating"
          :items="ratingOptions"
          class="w-36"
        />
      </UFormField>
      <UFormField label="Min price">
        <UInput
          v-model.number="minPrice"
          type="number"
          min="0"
          step="0.01"
          placeholder="0"
          class="w-28"
        />
      </UFormField>
      <UFormField label="Max price">
        <UInput
          v-model.number="maxPrice"
          type="number"
          min="0"
          step="0.01"
          placeholder="Any"
          class="w-28"
        />
      </UFormField>
      <UButton
        v-if="hasActiveFilters"
        variant="outline"
        color="neutral"
        class="mb-0.5"
        @click="clearFilters"
      >
        Clear
      </UButton>
    </div>

    <p
      v-if="status === 'pending'"
      class="mt-10 text-ink-muted"
    >
      Loading store…
    </p>

    <ul
      v-else
      class="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-3"
    >
      <li
        v-for="p in products"
        :key="p.id"
        class="flex flex-col"
      >
        <NuxtLink
          :to="`/products/${p.id}`"
          class="block w-full aspect-[4/3] overflow-hidden cursor-pointer bg-gradient-to-br from-gold-300 to-gold-600"
        >
          <img
            v-if="p.primary_image"
            :src="p.primary_image"
            :alt="p.name"
            class="h-full w-full object-cover"
          >
        </NuxtLink>
        <h2 class="font-display mt-3 text-xl text-ink">
          {{ p.name }}
        </h2>
        <p
          v-if="p.category"
          class="mt-0.5 text-xs uppercase tracking-wide text-ink-muted"
        >
          {{ p.category }}
        </p>
        <p
          v-if="p.avg_rating != null"
          class="mt-0.5 text-sm text-ink-muted"
        >
          {{ p.avg_rating.toFixed(1) }}★
          <span v-if="p.review_count">({{ p.review_count }})</span>
        </p>
        <p class="mt-1 text-sm text-ink-muted">
          <StorePrice
            :sale-price="p.sale_price"
            :mrp="p.mrp"
          />
          <span
            v-if="isOutOfStock(p)"
            class="text-red-700"
          > · Out of stock</span>
        </p>
        <UButton
          class="mt-3 self-start cursor-pointer disabled:cursor-not-allowed"
          size="md"
          :disabled="isOutOfStock(p)"
          :color="isOutOfStock(p) ? 'neutral' : undefined"
          :variant="isOutOfStock(p) ? 'soft' : undefined"
          @click="add(p)"
        >
          {{ isOutOfStock(p) ? 'Out of stock' : 'Add to cart' }}
        </UButton>
      </li>
    </ul>

    <div
      v-if="status !== 'pending' && products.length"
      class="mt-10 flex flex-wrap items-center justify-between gap-3 text-sm text-ink-muted"
    >
      <p>
        {{ total }} product{{ total === 1 ? '' : 's' }}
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
      v-if="status !== 'pending' && !products.length"
      class="mt-12 text-ink-muted"
    >
      <template v-if="hasActiveFilters">
        No products match these filters.
        <button
          type="button"
          class="text-gold-800 underline"
          @click="clearFilters"
        >
          Clear filters
        </button>
      </template>
      <template v-else>
        No online products yet. Mark items as online sale in admin.
      </template>
    </p>
  </div>
</template>
