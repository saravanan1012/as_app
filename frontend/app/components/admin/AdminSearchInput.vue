<script setup lang="ts">
const model = defineModel<string>({ default: '' })

withDefaults(
  defineProps<{
    placeholder?: string
    inputClass?: string
  }>(),
  {
    placeholder: 'Search',
    inputClass: 'w-56'
  }
)

const emit = defineEmits<{ enter: [] }>()

function clear() {
  model.value = ''
}
</script>

<template>
  <UInput
    v-model="model"
    :placeholder="placeholder"
    :class="inputClass"
    :ui="{ trailing: 'pe-1' }"
    @keyup.enter="emit('enter')"
  >
    <template
      v-if="model"
      #trailing
    >
      <UButton
        color="neutral"
        variant="link"
        size="sm"
        icon="i-lucide-x"
        aria-label="Clear search"
        @click="clear"
      />
    </template>
  </UInput>
</template>
