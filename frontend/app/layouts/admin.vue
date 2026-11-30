<script setup lang="ts">
useNoIndex(() => 'Admin · AS Signature')

const { visible } = useAdminNav()
const open = ref(false)
const collapsed = ref(false)
const route = useRoute()

onMounted(() => {
  collapsed.value = localStorage.getItem('admin-sidebar-collapsed') === '1'
})

watch(collapsed, (value) => {
  localStorage.setItem('admin-sidebar-collapsed', value ? '1' : '0')
})

watch(() => route.fullPath, () => {
  open.value = false
})
</script>

<template>
  <div class="min-h-dvh bg-gold-100 text-ink">
    <header class="sticky top-0 z-40 flex h-14 items-center justify-between border-b border-gold-300/70 bg-gold-100/95 px-3 md:px-4">
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="rounded-md px-2 py-1.5 text-sm text-ink md:hidden"
          aria-label="Menu"
          @click="open = !open"
        >
          Menu
        </button>
        <UButton
          class="hidden md:inline-flex"
          :icon="collapsed ? 'i-lucide-panel-left-open' : 'i-lucide-panel-left-close'"
          size="sm"
          color="neutral"
          variant="ghost"
          :aria-label="collapsed ? 'Expand side menu' : 'Collapse side menu'"
          :aria-expanded="!collapsed"
          @click="collapsed = !collapsed"
        />
        <NuxtLink
          to="/admin"
          class="font-display text-lg"
        >
          Admin
        </NuxtLink>
      </div>
      <div class="flex items-center gap-2 text-sm">
        <NuxtLink
          to="/"
          class="rounded-md px-2 py-1.5 text-ink-muted hover:text-ink"
        >
          Site
        </NuxtLink>
        <UserProfileMenu />
      </div>
    </header>

    <div class="mx-auto flex max-w-7xl">
      <aside
        class="fixed inset-y-14 left-0 z-30 overflow-y-auto border-r border-gold-300/60 bg-gold-50 p-3 transition-all duration-200 md:static md:translate-x-0"
        :class="[
          open ? 'translate-x-0' : '-translate-x-full md:translate-x-0',
          collapsed ? 'w-60 md:w-16' : 'w-60'
        ]"
      >
        <nav class="flex flex-col gap-0.5">
          <NuxtLink
            v-for="item in visible"
            :key="item.to"
            :to="item.to"
            class="flex items-center gap-2.5 rounded-md px-3 py-2.5 text-sm text-ink-muted hover:bg-gold-300/40 hover:text-ink"
            :class="collapsed ? 'md:justify-center md:px-2' : ''"
            active-class="bg-gold-300/60 text-ink font-medium"
            :title="item.label"
          >
            <UIcon
              :name="item.icon"
              class="size-4 shrink-0"
            />
            <span :class="collapsed ? 'md:hidden' : ''">{{ item.label }}</span>
          </NuxtLink>
        </nav>
      </aside>
      <button
        v-if="open"
        type="button"
        class="fixed inset-0 z-20 bg-ink/30 md:hidden"
        aria-label="Close menu"
        @click="open = false"
      />
      <main class="min-w-0 flex-1 px-3 py-5 sm:px-6 sm:py-8">
        <slot />
      </main>
    </div>
  </div>
</template>
