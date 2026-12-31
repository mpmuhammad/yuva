<template>
	<svg aria-hidden="true" width="58" height="62" viewBox="0 0 58 62">
		<path d="M19 4 L4 12 L9 27 L15 24 L15 58 L43 58 L43 24 L49 27 L54 12 L39 4 C36 11 22 11 19 4 Z" :fill="look.fill" :stroke="look.line" stroke-width="2" stroke-linejoin="round" :stroke-dasharray="look.dash" />
		<text x="29" y="43" text-anchor="middle" font-size="24" font-weight="800" :fill="look.ink">{{ no }}</text>
	</svg>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ no: [Number, String], state: String })
const look = computed(
	() =>
		({
			ready: { fill: 'var(--main)', line: 'var(--main)', dash: '0', ink: '#fff' },
			missing: { fill: 'var(--second)', line: '#241a22', dash: '0', ink: '#241a22' },
			empty: { fill: '#fff', line: '#8a7a8a', dash: '4 4', ink: '#5f5360' },
		})[props.state],
)
</script>
