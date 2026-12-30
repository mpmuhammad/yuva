<template>
	<PhonePage :bar="offline ? 'No connection. Showing the last scores.' : 'Scores refresh by themselves.'">
		<template #top>
			<h1 v-if="!live.length" class="pt-3 text-main">{{ next ? 'Next match' : data?.length ? 'Results' : 'Matches come here soon' }}</h1>
			<p v-if="!data?.length && app.season" class="pt-2">{{ when }}</p>
			<router-link v-for="m in live.length ? live : next ? [next] : []" :key="m.name" :to="`/match/${m.name}`" class="pitch relative -mx-5 block overflow-hidden px-5 py-5 text-center">
				<span class="inline-block rounded-md bg-second px-3 py-1 font-bold text-coal">{{ m.state === 'Not started' ? matchLine(m) : ['Live', m.state, RUNNING.includes(m.state) && `${m.minute} min`].filter(Boolean).join(', ') }}</span>
				<span class="my-6 grid grid-cols-[minmax(0,1fr)_150px_minmax(0,1fr)] items-center gap-2">
					<span class="wide break-words text-[21px]"><ClubLogo :src="m.logo_a" :size="60" class="mx-auto mb-2" />{{ m.name_a }}</span>
					<span class="wide rounded-xl border-2 border-line bg-white pb-2 text-main pt-5 text-[78px] leading-none">{{ scoreLine(m) }}</span>
					<span class="wide break-words text-[21px]"><ClubLogo :src="m.logo_b" :size="60" class="mx-auto mb-2" />{{ m.name_b }}</span>
				</span>
				<span class="block">
					<template v-if="m.last_goal">Last goal: {{ m.last_goal.name }}, {{ m.last_goal.minute }} min. </template>
					<span class="font-bold text-main underline">Match details</span>
				</span>
			</router-link>
		</template>

		<p v-if="error" class="text-bad">{{ error }}</p>
		<router-link v-if="app.season?.show_table && app.season?.draw_confirmed" to="/table" class="flex min-h-[50px] items-center justify-center rounded-lg bg-main text-[17px] font-bold text-white">{{ app.season.format === 'Knockout' ? 'Knockout matches' : 'Groups and points table' }}</router-link>
		<template v-if="data?.length">
			<Field v-model="team" label="Show matches for" empty="All teams" :options="teams" />
			<Tabs v-model="tab" :tabs="[{ label: 'Results', value: 'done' }, { label: 'Next matches', value: 'next' }]" />
			<div>
				<MatchRow v-for="m in shown" :key="m.name" :match="m" stage />
				<p v-if="!shown.length" class="py-3 text-muted">No matches here yet.</p>
			</div>
		</template>
		<router-link v-if="app.season?.registration === 'open' && !app.me.unit" to="/register" class="mt-auto flex min-h-[52px] items-center justify-center rounded-lg border-2 border-main text-[18px] font-bold text-main">Register your unit's teams</router-link>
	</PhonePage>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { app, clock, day, get, isLive, matchLine, RUNNING, scoreLine } from '@/api'
import { usePoll } from '@/poll'
import ClubLogo from '@/components/ClubLogo.vue'
import Field from '@/components/Field.vue'
import MatchRow from '@/components/MatchRow.vue'
import PhonePage from '@/components/PhonePage.vue'
import Tabs from '@/components/Tabs.vue'

const { data, error, offline } = usePoll(() => (app.season ? get('public.live') : Promise.resolve([])))
const saved = 'yuva-team'
const team = ref('')
try {
	team.value = localStorage.getItem(saved) || ''
} catch {}
watch(team, (value) => {
	try {
		localStorage.setItem(saved, value)
	} catch {}
})
const tab = ref('done')
const live = computed(() => (data.value || []).filter(isLive))
const next = computed(() => (data.value || []).find((m) => m.state === 'Not started' && m.team_a && m.team_b))
const teams = computed(() => {
	const all = {}
	for (const m of data.value || []) for (const s of ['a', 'b']) if (m[`team_${s}`]) all[m[`team_${s}`]] = m[`name_${s}`]
	return Object.entries(all).map(([value, label]) => ({ value, label })).sort((a, b) => a.label.localeCompare(b.label))
})
// A team saved from an earlier season is not in the list any more.
watch(teams, (list) => list.length && team.value && !list.some((t) => t.value === team.value) && (team.value = ''))
const shown = computed(() => {
	const rows = (data.value || []).filter(
		(m) => (tab.value === 'done' ? m.state === 'Full time' : m.state === 'Not started') && (!team.value || [m.team_a, m.team_b].includes(team.value)),
	)
	return tab.value === 'done' ? rows.reverse() : rows
})
const when = computed(() => [day(app.season.match_date), clock(app.season.kickoff_time), app.season.ground].filter(Boolean).join(', ') || 'The date will be announced.')
</script>

<style scoped>
.pitch {
	background: repeating-linear-gradient(90deg, transparent 0 65px, rgb(255 255 255 / 0.55) 65px 130px);
}
.pitch::before {
	content: '';
	position: absolute;
	left: 50%;
	top: 50%;
	width: 190px;
	height: 190px;
	translate: -50% -50%;
	border: 2px solid #fff;
	border-radius: 50%;
}
.pitch > * {
	position: relative;
}
</style>
