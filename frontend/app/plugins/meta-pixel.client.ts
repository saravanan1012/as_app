declare global {
  interface Window {
    fbq?: Fbq
    _fbq?: Fbq
  }
}

type Fbq = ((...args: unknown[]) => void) & {
  callMethod?: (...args: unknown[]) => void
  queue: unknown[][]
  push: Fbq
  loaded: boolean
  version: string
}

function shouldTrackPath(path: string) {
  return !(
    path.startsWith('/admin')
    || path.startsWith('/platform')
    || path.startsWith('/b2b')
    || path.startsWith('/login')
    || path.startsWith('/reset-password')
  )
}

function ensureFbq() {
  if (window.fbq) return window.fbq

  const fbq = function (...args: unknown[]) {
    if (fbq.callMethod) {
      fbq.callMethod(...args)
    } else {
      fbq.queue.push(args)
    }
  } as Fbq

  fbq.queue = []
  fbq.loaded = true
  fbq.version = '2.0'
  fbq.push = fbq
  window.fbq = fbq
  if (!window._fbq) window._fbq = fbq

  const script = document.createElement('script')
  script.async = true
  script.src = 'https://connect.facebook.net/en_US/fbevents.js'
  const first = document.getElementsByTagName('script')[0]
  first?.parentNode?.insertBefore(script, first)

  return fbq
}

export default defineNuxtPlugin(() => {
  const config = useRuntimeConfig()
  const pixelId = String(config.public.metaPixelId || '').trim()
  if (!pixelId) return

  const fbq = ensureFbq()
  fbq('init', pixelId)

  useHead({
    noscript: [
      {
        children: `<img height="1" width="1" style="display:none" src="https://www.facebook.com/tr?id=${encodeURIComponent(pixelId)}&ev=PageView&noscript=1" alt="" />`
      }
    ]
  })

  const router = useRouter()

  const trackPageView = (path: string) => {
    if (!shouldTrackPath(path)) return
    fbq('track', 'PageView')
  }

  trackPageView(router.currentRoute.value.path)

  router.afterEach((to, from) => {
    if (to.path === from.path) return
    trackPageView(to.path)
  })
})
