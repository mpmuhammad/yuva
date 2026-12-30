<template>
	<Button
		:loading="loading"
		:disabled="disabled"
		:type="type"
		class="!h-auto min-h-[48px] !rounded-lg !px-4 !text-[17px] !font-bold"
		:class="[LOOKS[look], disabled && '!bg-[#dde7dc] !text-muted !border-transparent']"
	>
		<slot />
	</Button>
</template>

<script setup>
import { Button } from 'frappe-ui'

defineProps({
	look: { type: String, default: 'main' },
	loading: Boolean,
	disabled: Boolean,
	type: { type: String, default: 'button' },
})
const LOOKS = {
	main: '!bg-main !text-white hover:!brightness-90',
	line: '!bg-white !text-main !border-2 !border-main hover:!bg-soft',
	bad: '!bg-white !text-bad !border-2 !border-bad hover:!bg-red-50',
	dark: '!bg-coal !text-white hover:!opacity-90',
}
</script>
