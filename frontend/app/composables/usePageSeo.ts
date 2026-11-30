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

/** Build absolute URL from site origin + path or relative media path. */
export function absoluteUrl(pathOrUrl?: string | null): string {
  const config = useRuntimeConfig()
  const origin = String(config.public.appUrl || '').replace(/\/$/, '')
  if (!pathOrUrl) return origin || ''
  if (/^https?:\/\//i.test(pathOrUrl)) return pathOrUrl
  const path = pathOrUrl.startsWith('/') ? pathOrUrl : `/${pathOrUrl}`
  return `${origin}${path}`
}

/** Page title, description, canonical, Open Graph, and optional robots. */
export function usePageSeo(opts: PageSeoOptions) {
  const route = useRoute()

  useSeoMeta({
    title: () => resolve(opts.title),
    description: () => resolve(opts.description),
    ogTitle: () => resolve(opts.title),
    ogDescription: () => resolve(opts.description),
    ogType: 'website',
    ogUrl: () => {
      const path = opts.path != null ? resolve(opts.path) : route.path
      return absoluteUrl(path)
    },
    ogImage: () => {
      const img = opts.image != null ? resolve(opts.image) : undefined
      return absoluteUrl(img || '/images/logo-180.png')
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
          return absoluteUrl(path)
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
