<template>
	<router-link :to="to || `/match/${match.name}`" class="block border-b border-line py-3">
		<span class="note block">{{ stage ? `${place}. ` : '' }}{{ matchLine(match) }}{{ match.ground ? `, ${match.ground}` : '' }}</span>
		<span class="grid grid-cols-[minmax(0,1fr)_76px_minmax(0,1fr)] items-center gap-2 text-[18px] font-bold leading-tight">
			<span class="flex min-w-0 items-center gap-2"><ClubLogo :src="match.logo_a" /><span class="min-w-0 break-words">{{ match.name_a }}</span></span>
			<span class="text-center text-[24px] font-extrabold text-main">{{ scoreLine(match) }}</span>
			<span class="flex min-w-0 items-center justify-end gap-2 text-right"><span class="min-w-0 break-words">{{ match.name_b }}</span><ClubLogo :src="match.logo_b" /></span>
		</span>
		<span v-if="penaltyLine(match)" class="note block text-center">{{ penaltyLine(match) }}</span>
	</router-link>
</template>

<script setup>
import { computed } from 'vue'
import ClubLogo from '@/components/ClubLogo.vue'
import { matchLine, penaltyLine, scoreLine } from '@/api'

const props = defineProps({ match: Object, to: String, stage: Boolean })
const place = computed(() => (props.match.stage === 'Group' ? `Group ${props.match.group_name}` : props.match.stage))
</script>
