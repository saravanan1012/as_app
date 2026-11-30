<script setup lang="ts">
definePageMeta({ layout: 'admin', middleware: ['admin'] })

const route = useRoute()
const { api } = useApi()
const auth = useAuthStore()
const id = computed(() => Number(route.params.id))
const { data, refresh } = await useAdminAsyncData(() => `po-${id.value}`, () =>
  api<Record<string, any>>(`/purchase-orders/${id.value}`)
)
const po = computed(() => data.value?.data)
const qty = ref(1)
const error = ref('')
const payError = ref('')
const paying = ref(false)
const payForm = reactive({
  payment_method: 'CASH',
  reference_number: '',
  notes: ''
})

async function receive(detailId: number) {
  error.value = ''
  try {
    await api(`/purchase-orders/${id.value}/receive`, {
      method: 'POST',
      body: {
        receipt_code: `GRN-${Date.now()}`,
        lines: [{ purchase_order_detail_id: detailId, quantity: qty.value }]
      }
    })
    await refresh()
  } catch (e: unknown) {
    error.value = (e as { data?: { message?: string } })?.data?.message || 'Receive failed'
  }
}

async function markPaid() {
  payError.value = ''
  paying.value = true
  try {
    await api(`/purchase-orders/${id.value}/pay`, {
      method: 'POST',
      body: {
        payment_method: payForm.payment_method,
        reference_number: payForm.reference_number || null,
        notes: payForm.notes || null
      }
    })
    payForm.reference_number = ''
    payForm.notes = ''
    await refresh()
  } catch (e: unknown) {
    payError.value = (e as { data?: { message?: string } })?.data?.message || 'Payment failed'
  } finally {
    paying.value = false
  }
}
</script>

<template>
  <AdminPage
    v-if="po"
    :title="po.order_code"
    :description="`${po.status} · ₹${Number(po.total_purchase_cost).toFixed(2)}`"
  >
    <dl class="mb-8 grid gap-3 text-sm sm:grid-cols-2">
      <div>
        <dt class="text-ink-muted">
          Payment
        </dt>
        <dd>{{ po.payment_status }}</dd>
      </div>
      <div>
        <dt class="text-ink-muted">
          Order date
        </dt>
        <dd>{{ po.order_date }}</dd>
      </div>
      <div v-if="po.supplier_invoice_number">
        <dt class="text-ink-muted">
          Supplier invoice
        </dt>
        <dd>{{ po.supplier_invoice_number }}</dd>
      </div>
      <div>
        <dt class="text-ink-muted">
          Total
        </dt>
        <dd class="font-semibold">
          ₹{{ Number(po.total_purchase_cost).toFixed(2) }}
        </dd>
      </div>
    </dl>

    <section
      v-if="auth.hasPermission('purchase.orders.write') && po.payment_status !== 'PAID' && po.status !== 'CANCELLED'"
      class="mb-8 max-w-md space-y-3 rounded-lg border border-gold-300/60 p-4"
    >
      <h2 class="font-display text-lg">
        Record payment
      </h2>
      <p class="text-sm text-ink-muted">
        Marks this PO paid and creates an outbound transaction linked here.
      </p>
      <UFormField label="Method">
        <USelect
          v-model="payForm.payment_method"
          :items="[
            { label: 'Cash', value: 'CASH' },
            { label: 'UPI', value: 'UPI' },
            { label: 'Bank', value: 'BANK' },
            { label: 'Card', value: 'CARD' }
          ]"
          class="w-full"
        />
      </UFormField>
      <UFormField label="Payment ref (optional)">
        <UInput
          v-model="payForm.reference_number"
          class="w-full"
          placeholder="UTR / cheque no."
        />
      </UFormField>
      <UFormField label="Notes">
        <UInput
          v-model="payForm.notes"
          class="w-full"
        />
      </UFormField>
      <p
        v-if="payError"
        class="text-sm text-red-700"
      >
        {{ payError }}
      </p>
      <UButton
        :loading="paying"
        @click="markPaid"
      >
        Mark paid · ₹{{ Number(po.total_purchase_cost).toFixed(0) }}
      </UButton>
    </section>

    <p
      v-if="error"
      class="mb-4 text-sm text-red-700"
    >
      {{ error }}
    </p>

    <h2 class="font-display text-xl">
      Lines
    </h2>
    <ul class="mt-3 divide-y divide-gold-300/60 border-y border-gold-300/60">
      <li
        v-for="line in po.items || []"
        :key="line.id"
        class="space-y-2 py-4"
      >
        <div class="flex justify-between text-sm">
          <div>
            <p class="font-medium">
              Item #{{ line.item_id }}
            </p>
            <p class="text-ink-muted">
              {{ line.quantity_ordered }} × ₹{{ Number(line.cost_price).toFixed(2) }}
              · GST {{ line.gst_rate }}%
            </p>
          </div>
          <div class="text-right">
            <p class="tabular-nums">
              ₹{{ Number(line.net_line_total).toFixed(2) }}
            </p>
            <p class="text-ink-muted">
              {{ line.quantity_received }}/{{ line.quantity_ordered }} recv
            </p>
          </div>
        </div>
        <div
          v-if="line.quantity_received < line.quantity_ordered"
          class="flex flex-wrap items-end gap-2"
        >
          <UFormField label="Receive qty">
            <UInput
              v-model.number="qty"
              type="number"
              min="1"
              class="w-24"
            />
          </UFormField>
          <UButton @click="receive(line.id)">
            Receive GRN
          </UButton>
        </div>
      </li>
    </ul>
  </AdminPage>
</template>
