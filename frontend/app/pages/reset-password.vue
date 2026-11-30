<script setup lang="ts">
definePageMeta({ layout: 'default' })
useNoIndex(() => 'Reset password · AS Signature')

const route = useRoute()
const { api } = useApi()

const token = computed(() => String(route.query.token || '').trim())
const newPassword = ref('')
const confirmPassword = ref('')
const error = ref('')
const done = ref(false)
const loading = ref(false)

async function submit() {
  error.value = ''
  if (!token.value) {
    error.value = 'Missing or invalid reset link'
    return
  }
  if (newPassword.value.length < 8) {
    error.value = 'Password must be at least 8 characters'
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    error.value = 'Password and confirmation do not match'
    return
  }
  loading.value = true
  try {
    await api('/auth/reset-password', {
      method: 'POST',
      body: { token: token.value, new_password: newPassword.value }
    })
    done.value = true
  } catch (e: unknown) {
    error.value = (e as { data?: { message?: string } })?.data?.message || 'Reset failed'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="mx-auto flex min-h-[70dvh] max-w-md flex-col justify-center px-4 py-12">
    <h1 class="font-display text-4xl text-ink">
      Reset password
    </h1>
    <p class="mt-2 text-ink-muted">
      Choose a new password for your account.
    </p>

    <div
      v-if="done"
      class="mt-8 space-y-4"
    >
      <p class="text-sm text-emerald-800">
        Password updated. You can sign in with your new password.
      </p>
      <UButton to="/login">
        Go to login
      </UButton>
    </div>

    <form
      v-else
      class="mt-8 space-y-4"
      @submit.prevent="submit"
    >
      <p
        v-if="!token"
        class="text-sm text-red-700"
      >
        This reset link is missing a token. Request a new link from an admin.
      </p>
      <template v-else>
        <UFormField label="New password">
          <UInput
            v-model="newPassword"
            type="password"
            required
            minlength="8"
            autocomplete="new-password"
            class="w-full"
          />
        </UFormField>
        <UFormField label="Confirm password">
          <UInput
            v-model="confirmPassword"
            type="password"
            required
            minlength="8"
            autocomplete="new-password"
            class="w-full"
          />
        </UFormField>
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
          Set new password
        </UButton>
      </template>
    </form>
  </div>
</template>
