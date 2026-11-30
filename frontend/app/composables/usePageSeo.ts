type PageSeoOptions = {
  title: string | (() => string)
  description: string | (() => string)
  path?: string | (() => string)
  image?: string | (() => string | undefined | null)
  robots?: string | (() => string | undefined)
}

function resolve<T>(v: T | (() => T)): T {
  return typeof v === 'function' ? (v as () => T)() : v
}

/** Site origin from runtime config — call only inside setup / plugin / middleware. */
export function useSiteOrigin(): string {
  const config = useRuntimeConfig()
  return String(config.public.appUrl || '').replace(/\/$/, '')
}

/**
 * Build absolute URL from origin + path.
 * Prefer useAbsoluteUrl() in setup so Unhead resolvers never call useRuntimeConfig().
 */
export function absoluteUrl(pathOrUrl?: string | null, origin = ''): string {
  const base = String(origin || '').replace(/\/$/, '')
  if (!pathOrUrl) return base || ''
  if (/^https?:\/\//i.test(pathOrUrl)) return pathOrUrl
  const path = pathOrUrl.startsWith('/') ? pathOrUrl : `/${pathOrUrl}`
  return `${base}${path}`
}

/** Capture origin once in setup; safe to call from Unhead / async callbacks. */
export function useAbsoluteUrl() {
  const origin = useSiteOrigin()
  return (pathOrUrl?: string | null) => absoluteUrl(pathOrUrl, origin)
}

/** Page title, description, canonical, Open Graph, and optional robots. */
export function usePageSeo(opts: PageSeoOptions) {
  const route = useRoute()
  const abs = useAbsoluteUrl()

  useSeoMeta({
    title: () => resolve(opts.title),
    description: () => resolve(opts.description),
    ogTitle: () => resolve(opts.title),
    ogDescription: () => resolve(opts.description),
    ogType: 'website',
    ogUrl: () => {
      const path = opts.path != null ? resolve(opts.path) : route.path
      return abs(path)
    },
    ogImage: () => {
      const img = opts.image != null ? resolve(opts.image) : undefined
      return abs(img || '/images/logo-180.png')
    },
    twitterCard: 'summary_large_image',
    robots: () => (opts.robots != null ? resolve(opts.robots) : 'index, follow')
  })

  useHead({
    link: [
      {
        rel: 'canonical',
        href: () => {
          const path = opts.path != null ? resolve(opts.path) : route.path
          return abs(path)
        }
      }
    ]
  })
}

/** Mark private / transactional pages so crawlers skip them. */
export function useNoIndex(title?: string | (() => string)) {
  usePageSeo({
    title: title || 'AS Signature',
    description: 'Private page',
    robots: 'noindex, nofollow'
  })
}
