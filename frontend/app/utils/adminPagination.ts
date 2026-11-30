/** Shared admin list page-size options (server-side `page_size`). */
export const ADMIN_DEFAULT_PAGE_SIZE = '50'

export const ADMIN_PAGE_SIZE_OPTIONS = [
  { label: '50 / page', value: '50' },
  { label: '100 / page', value: '100' },
  { label: '200 / page', value: '200' },
  { label: 'All', value: 'all' }
] as const
