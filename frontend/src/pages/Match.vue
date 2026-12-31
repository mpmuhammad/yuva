<template>
	<PhonePage back="/live" back-label="All matches" :bar="offline ? 'No connection. Showing the last score.' : ''">
		<template #top>
			<template v-if="m">
				<h1 class="!text-[18px] !font-semibold [font-stretch:100%]">{{ matchLine(m) }}</h1>
				<div v-for="s in ['a', 'b']" :key="s" class="wide mt-1 flex items-center justify-between gap-3 text-[32px]"><span class="flex min-w-0 items-center gap-3"><ClubLogo :src="m[`logo_${s}`]" :size="44" /><span class="min-w-0 break-words">{{ m[`name_${s}`] }}</span></span><span v-if="m.state !== 'Not started'" class="text-[42px] text-main">{{ m[`score_${s}`] }}</span></div>
				<div v-if="penaltyLine(m)" class="font-semibold">{{ penaltyLine(m) }}</div>
			</template>
		</template>
		<p v-if="error" class="text-bad">{{ error }}</p>
		<template v-if="m">
			<Tabs v-model="tab" :tabs="tabs" />
			<ol v-if="tab === 'events'">
				<li v-for="e in [...m.events].reverse()" :key="e.name" class="grid grid-cols-[70px_30px_minmax(0,1fr)] items-center gap-2.5 border-b border-line py-3">
					<span class="text-[20px] font-extrabold text-main">{{ e.minute }} min</span>
					<svg aria-hidden="true" width="28" height="28" viewBox="0 0 28 28">
						<template v-if="e.score"><circle cx="14" cy="14" r="11" fill="#fff" stroke="#241a22" stroke-width="2" /><circle cx="14" cy="14" r="4" fill="#241a22" /></template>
						<rect v-else x="8" y="4" width="13" height="20" rx="2" :fill="e.type === 'Red Card' ? '#b3261e' : '#e8b500'" stroke="#241a22" stroke-width="1.5" />
					</svg>
					<span><span class="block text-[18px] font-bold">{{ e.score ? `${e.type === 'Goal' ? 'Goal' : 'Own goal'}, ${e.score[0]} : ${e.score[1]}` : e.type === 'Red Card' ? 'Red card' : 'Yellow card' }}</span><span class="text-muted">{{ [e.player, m[`name_${e.side}`]].filter(Boolean).join(', ') }}</span></span>
				</li>
				<li v-if="!m.events.length" class="py-3 text-muted">Goals and cards come here.</li>
			</ol>
			<div v-else-if="tab === 'teams'" class="grid grid-cols-2 gap-5">
				<div v-for="s in ['a', 'b']" :key="s">
					<h2 class="mb-1 !text-[21px]">{{ m[`name_${s}`] }}</h2>
					<div v-for="p in m.lineups[s]" :key="p.no" class="grid min-h-[44px] grid-cols-[32px_minmax(0,1fr)] items-center border-t border-line"><span class="font-extrabold text-main">{{ p.no }}</span><span class="py-1.5"><span class="block break-words font-semibold leading-tight">{{ p.name }}</span><span v-if="p.captain || p.position" class="block text-[14px] text-muted">{{ [p.captain && 'Captain', p.position].filter(Boolean).join(', ') }}</span></span></div>
				</div>
			</div>
			<dl v-else class="grid grid-cols-[110px_minmax(0,1fr)] gap-y-4">
				<template v-for="[k, v] in info" :key="k"><dt class="text-muted">{{ k }}</dt><dd class="font-bold">{{ v }}</dd></template>
			</dl>
			<AppButton class="mt-auto w-full" @click="share">Share this match</AppButton>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed, ref } from 'vue'
import { toast } from 'frappe-ui'
import { get, kickoff, matchLine, penaltyLine } from '@/api'
import { usePoll } from '@/poll'
import AppButton from '@/components/AppButton.vue'
import ClubLogo from '@/components/ClubLogo.vue'
import PhonePage from '@/components/PhonePage.vue'
import Tabs from '@/components/Tabs.vue'

const props = defineProps({ name: String })
const { data: m, error, offline } = usePoll(() => get('public.match', { name: props.name }))
const chosen = ref('')
const tabs = computed(() =>
	[
		m.value?.events && { label: 'Timeline', value: 'events' },
		m.value?.lineups && { label: 'Teams', value: 'teams' },
		{ label: 'Match info', value: 'info' },
	].filter(Boolean),
)
const tab = computed({ get: () => (tabs.value.some((t) => t.value === chosen.value) ? chosen.value : tabs.value[0].value), set: (v) => (chosen.value = v) })
const info = computed(() =>
	[
		['Kick-off', kickoff(m.value.kickoff) || 'To be announced'],
		['Ground', m.value.ground || 'To be announced'],
		['Round', m.value.stage === 'Group' ? `Group ${m.value.group_name}` : m.value.stage],
		['Referee', m.value.referee],
		['Length', m.value.half_minutes && `Two halves of ${m.value.half_minutes} minutes${m.value.break_minutes ? `, ${m.value.break_minutes} minutes break` : ''}`],
	].filter(([, v]) => v),
)
async function share() {
	const data = { title: `${m.value.name_a} v ${m.value.name_b}`, url: window.location.href }
	try {
		if (navigator.share) await navigator.share(data)
		else {
			await navigator.clipboard.writeText(data.url)
			toast.success('Link copied')
		}
	} catch {}
}
</script>
