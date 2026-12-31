<template>
	<!-- One line of the registration checklist. Its form opens only when it is asked for. -->
	<li class="border-b border-line py-4 last:border-b-0">
		<div class="grid grid-cols-[32px_minmax(0,1fr)_auto] items-start gap-x-3">
			<svg viewBox="0 0 32 32" width="32" height="32" aria-hidden="true">
				<circle cx="16" cy="16" r="14.5" :class="bad ? 'fill-bad' : done ? 'fill-main' : 'fill-white stroke-edge'" stroke-width="2.5" :stroke-dasharray="bad || done ? undefined : '5 4'" />
				<path v-if="bad" d="M16 8.5v9M16 22.5v.5" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" />
				<path v-else-if="done" d="M9.5 16.5l4.5 4.5 8.5-9.5" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" />
			</svg>
			<div class="pt-0.5">
				<h2 class="!text-[21px]">{{ title }}</h2>
				<p class="mt-0.5 break-words" :class="bad ? 'font-semibold text-bad' : done ? '' : 'text-muted'">{{ text }}</p>
			</div>
			<button v-if="action" type="button" class="min-h-[44px] rounded-lg px-4 font-bold" :class="open || (done && !bad) ? 'border-2 border-main bg-white text-main' : 'bg-main text-white'" :aria-label="`${action} ${name}`" :aria-expanded="$slots.default ? open : undefined" @click="$emit('toggle')">{{ open ? 'Close' : action }}</button>
		</div>
		<div v-if="open" class="mt-4 flex flex-col gap-3"><slot /></div>
	</li>
</template>

<script setup>
defineProps({
	title: String,
	/** What the button is about, for screen readers. */
	name: String,
	text: String,
	action: String,
	done: Boolean,
	bad: Boolean,
	open: Boolean,
})
defineEmits(['toggle'])
</script>
