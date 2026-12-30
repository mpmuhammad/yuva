<template>
	<Field v-model="pay.payment_mode" label="Payment by" :options="['UPI', 'Cash']" />
	<Field v-if="pay.payment_mode === 'UPI'" v-model="pay.upi_transaction_no" label="UPI transaction number" inputmode="numeric" maxlength="12" placeholder="12 digits" :required="required" />
	<Field v-else v-model="pay.cash_given_to" label="Cash given to" maxlength="60" placeholder="Full name" help="The person who received the money. The committee checks with this person." :required="required" />
</template>

<script setup>
import Field from './Field.vue'

defineProps({ required: Boolean })
/** { payment_mode, upi_transaction_no, cash_given_to } */
const pay = defineModel()
</script>
