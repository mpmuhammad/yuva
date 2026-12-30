<template>
	<router-link :to="to || `/match/${match.name}`" class="block border-b border-line py-3">
		<span class="note block">{{ stage ? `${place}. ` : '' }}{{ matchLine(match) }}{{ match.ground ? `, ${match.ground}` : '' }}</span>
		<span class="grid grid-cols-[minmax(0,1fr)_76px_minmax(0,1fr)] items-center gap-2 text-[18px] font-bold leading-tight">
			<span class="break-words">{{ match.name_a }}</span>
			<span class="text-center text-[24px] font-extrabold text-main">{{ scoreLine(match) }}</span>
			<span class="break-words text-right">{{ match.name_b }}</span>
		</span>
		<span v-if="penaltyLine(match)" class="note block text-center">{{ penaltyLine(match) }}</span>
	</router-link>
</template>

<script setup>
import { computed } from 'vue'
import { matchLine, penaltyLine, scoreLine } from '@/api'

const props = defineProps({ match: Object, to: String, stage: Boolean })
const place = computed(() => (props.match.stage === 'Group' ? `Group ${props.match.group_name}` : props.match.stage))
</script>
