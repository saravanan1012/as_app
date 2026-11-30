type ProductRow = { id: number }

type ProductsEnvelope = {
  success?: boolean
  data?: {
    data?: ProductRow[]
    pagination?: { totalPages?: number }
  }
}

function escapeXml(s: string) {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;')
}

async function fetchAllProductIds(apiOrigin: string, vendorSlug: string): Promise<number[]> {
  const ids: number[] = []
  let page = 1
  let totalPages = 1
  const pageSize = 100

  while (page <= totalPages && page <= 50) {
    const url = `${apiOrigin}/api/public/products?page=${page}&page_size=${pageSize}`
    const res = await $fetch<ProductsEnvelope>(url, {
      headers: { 'x-vendor-slug': vendorSlug },
      timeout: 15000
    }).catch(() => null)

    const rows = res?.data?.data || []
    for (const row of rows) {
      if (row?.id != null) ids.push(Number(row.id))
    }
    totalPages = Math.max(1, Number(res?.data?.pagination?.totalPages || 1))
    if (!rows.length) break
    page += 1
  }

  return ids
}

export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig()
  const site = String(config.public.appUrl || 'https://www.assignature.in').replace(/\/$/, '')
  const vendorSlug = String(config.public.vendorSlug || 'as-demo')
  // Prefer internal Docker API; fall back to same-origin (Nitro proxy) in other setups.
  const apiOrigin = (
    process.env.NUXT_API_PROXY
    || process.env.API_INTERNAL_URL
    || 'http://127.0.0.1:8000'
  ).replace(/\/$/, '')

  const staticPaths = [
    { loc: '/', priority: '1.0', changefreq: 'weekly' },
    { loc: '/products', priority: '0.9', changefreq: 'weekly' },
    { loc: '/store', priority: '0.9', changefreq: 'daily' },
    { loc: '/contact', priority: '0.7', changefreq: 'monthly' },
    { loc: '/privacy', priority: '0.3', changefreq: 'yearly' },
    { loc: '/terms', priority: '0.3', changefreq: 'yearly' },
    { loc: '/refund', priority: '0.3', changefreq: 'yearly' }
  ]

  let productIds: number[] = []
  try {
    productIds = await fetchAllProductIds(apiOrigin, vendorSlug)
  } catch {
    productIds = []
  }

  const today = new Date().toISOString().slice(0, 10)
  const urls = [
    ...staticPaths.map(p => ({
      loc: `${site}${p.loc === '/' ? '/' : p.loc}`,
      lastmod: today,
      changefreq: p.changefreq,
      priority: p.priority
    })),
    ...productIds.map(id => ({
      loc: `${site}/products/${id}`,
      lastmod: today,
      changefreq: 'weekly',
      priority: '0.8'
    }))
  ]

  const body = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.map(u => `  <url>
    <loc>${escapeXml(u.loc)}</loc>
    <lastmod>${u.lastmod}</lastmod>
    <changefreq>${u.changefreq}</changefreq>
    <priority>${u.priority}</priority>
  </url>`).join('\n')}
</urlset>
`

  setHeader(event, 'Content-Type', 'application/xml; charset=utf-8')
  setHeader(event, 'Cache-Control', 'public, max-age=3600, s-maxage=3600')
  return body
})
