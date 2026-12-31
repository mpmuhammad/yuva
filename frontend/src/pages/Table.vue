<template>
	<PhonePage back="/live" back-label="Live scores" :title="group ? group.label : 'Knockout'" :bar="group && app.season.format === 'Groups then Knockout' ? `The first ${app.season.teams_through} in each group go to the knockout` : ''">
		<p v-if="error" class="text-bad">{{ error }}</p>
		<template v-if="data">
			<Tabs v-if="tabs.length > 1" v-model="tab" :tabs="tabs" />
			<p v-if="!tabs.length" class="text-muted">The groups are not ready yet.</p>
			<template v-if="group">
				<table class="data text-center">
					<thead><tr><th scope="col" class="!text-left">Team</th><th v-for="[k, full] in COLS" :key="k" scope="col" class="!px-1 text-center"><abbr :title="full" class="no-underline">{{ k }}</abbr></th><th scope="col" class="!px-1 text-center">Points</th></tr></thead>
					<tbody>
						<tr v-for="r in group.rows" :key="r.team" :class="r.through && r.played && 'bg-soft'">
							<th scope="row" class="text-left font-bold"><span class="flex items-center gap-2"><ClubLogo :src="r.logo" /><span class="min-w-0 break-words">{{ r.team_name }}</span></span></th>
							<td v-for="k in ['played', 'won', 'drawn', 'lost']" :key="k" class="!px-1">{{ r[k] }}</td>
							<td class="!px-1">{{ r.gd > 0 ? '+' : r.gd < 0 ? '−' : '' }}{{ Math.abs(r.gd) }}</td>
							<td class="!px-1 text-[21px] font-extrabold">{{ r.points }}</td>
						</tr>
					</tbody>
				</table>
				<p class="note">P played, W won, D drawn, L lost, GD goal difference. A match counts here after full time.</p>
				<div><h2>Matches in this group</h2><MatchRow v-for="m in group.matches" :key="m.name" :match="m" /></div>
			</template>
			<div v-else><MatchRow v-for="m in data.knockout" :key="m.name" :match="m" stage /></div>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed, ref } from 'vue'
import { app, get } from '@/api'
import { usePoll } from '@/poll'
import ClubLogo from '@/components/ClubLogo.vue'
import MatchRow from '@/components/MatchRow.vue'
import PhonePage from '@/components/PhonePage.vue'
import Tabs from '@/components/Tabs.vue'

const COLS = [['P', 'Played'], ['W', 'Won'], ['D', 'Drawn'], ['L', 'Lost'], ['GD', 'Goal difference']]
const { data, error } = usePoll(() => get('public.table'), 20)
const chosen = ref('')
const tabs = computed(() => [
	...(data.value?.groups || []).map((g) => ({ label: data.value.groups.length > 3 ? g.name : g.label, value: g.name })),
	...(data.value?.knockout.length ? [{ label: 'Knockout', value: 'knockout' }] : []),
])
const tab = computed({ get: () => chosen.value || tabs.value[0]?.value, set: (v) => (chosen.value = v) })
const group = computed(() => data.value?.groups.find((g) => g.name === tab.value))
</script>
