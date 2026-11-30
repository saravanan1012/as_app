// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  modules: [
    '@nuxt/eslint',
    '@nuxt/ui',
    '@pinia/nuxt'
  ],

  // DevTools can aggravate RouterView DOM races during HMR; re-enable if needed
  devtools: { enabled: false },

  css: ['~/assets/css/main.css'],

  colorMode: {
    preference: 'light',
    fallback: 'light'
  },

  runtimeConfig: {
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || '/api',
      vendorSlug: process.env.NUXT_PUBLIC_VENDOR_SLUG || 'as-demo',
      appUrl: process.env.NUXT_PUBLIC_APP_URL || 'http://localhost:3000',
      metaPixelId: process.env.NUXT_PUBLIC_META_PIXEL_ID || '908667085606604'
    }
  },

  nitro: {
    routeRules: {
      '/api/**': {
        proxy: `${process.env.NUXT_API_PROXY || 'http://localhost:8000'}/api/**`
      },
      '/admin/**': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/platform/**': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/b2b/**': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/login': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/reset-password': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/store/cart': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/store/checkout': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/store/orders': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/store/register': { headers: { 'X-Robots-Tag': 'noindex, nofollow' } },
      '/sitemap.xml': { headers: { 'Cache-Control': 'public, max-age=3600, s-maxage=3600' } }
    }
  },

  app: {
    head: {
      htmlAttrs: { lang: 'en' },
      title: 'AS Signature',
      titleTemplate: '%s',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#1a1510' }
      ],
      link: [
        { rel: 'icon', type: 'image/x-icon', href: '/favicon.ico' },
        { rel: 'icon', type: 'image/png', sizes: '32x32', href: '/favicon-32x32.png' },
        { rel: 'apple-touch-icon', sizes: '180x180', href: '/apple-touch-icon.png' }
      ]
    },
    // Explicitly off — transitions + Nuxt UI Teleports break admin RouterView updates
    pageTransition: false,
    layoutTransition: false
  },

  compatibilityDate: '2026-06-30',

  eslint: {
    config: {
      stylistic: {
        commaDangle: 'never',
        braceStyle: '1tbs'
      }
    }
  }
})
