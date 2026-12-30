<template>
	<p v-if="error" class="text-bad">{{ error }}</p>
	<template v-if="data">
		<div class="mb-5 flex flex-wrap items-center justify-between gap-4"><h1>Season settings</h1><AppButton look="line" @click="another">{{ v ? 'Start a new season' : 'Make the first season' }}</AppButton></div>
		<form v-if="v" class="flex flex-wrap items-start gap-9" @submit.prevent="save">
			<div class="flex min-w-0 flex-[999_1_580px] flex-col gap-8">
				<section><h2 class="mb-3">Name and look</h2><div class="grid grid-cols-[repeat(auto-fit,minmax(190px,1fr))] gap-4"><Field v-model="v.competition_name" label="Competition name" required /><Field v-model="v.main_color" label="Main colour" type="color" /><Field v-model="v.second_color" label="Second colour" type="color" /></div><FileBox class="mt-4" label="Logo" field="logo" :url="v.logo" method="committee.upload_setting" @done="(x) => setFile(x, 'logo')" /></section>
				<section><h2 class="mb-3">Dates and ground</h2><div class="grid grid-cols-[repeat(auto-fit,minmax(190px,1fr))] gap-4"><Field v-model="v.match_date" label="Match date" type="date" /><Field v-model="v.kickoff_time" label="First kick-off" type="time" /><Field v-model="v.ground" label="Ground" list="grounds" /><Field v-model="v.registration_opens" label="Registration opens" type="date" /><Field v-model="v.registration_closes" label="Last date to register" type="date" /><Field v-model="v.committee_contact" label="Committee contact" type="tel" /></div><datalist id="grounds"><option v-for="g in data.grounds" :key="g" :value="g" /></datalist></section>
				<section><h2 class="mb-3">Format and points</h2><p v-if="data.season.draw_confirmed" class="mb-3 rounded-lg bg-soft p-3">The draw is confirmed. Change the groups first if you need another format.</p>
					<div class="grid grid-cols-[repeat(auto-fit,minmax(190px,1fr))] gap-4">
						<Field v-model="v.format" label="Format" :options="[{ value: 'Groups then Knockout', label: 'Groups, then knockout' }, 'League', 'Knockout']" :disabled="!!data.season.draw_confirmed" />
						<template v-if="v.format === 'Groups then Knockout'"><Field v-model.number="v.number_of_groups" label="Number of groups" type="number" min="1" max="16" :disabled="!!data.season.draw_confirmed" /><Field v-model.number="v.teams_through" label="Teams through per group" type="number" min="1" :disabled="!!data.season.draw_confirmed" /></template>
						<template v-if="v.format !== 'Knockout'"><Field v-model.number="v.win_points" label="Points for a win" type="number" min="0" /><Field v-model.number="v.draw_points" label="Points for a draw" type="number" min="0" /><Field v-model="v.tie_breaker" label="If points are equal" :options="['Goal difference', 'Match between them']" /></template>
						<Field v-model.number="v.half_minutes" label="Minutes in each half" type="number" min="1" /><Field v-model.number="v.break_minutes" label="Half-time break (minutes)" type="number" min="0" />
						<Field v-if="v.format !== 'League'" v-model="v.knockout_level" label="If a knockout match is level" :options="['Penalties', 'Extra time, then penalties']" :disabled="!!data.season.draw_confirmed" />
					</div></section>
				<section><h2 class="mb-3">Teams and fee</h2><div class="grid grid-cols-[repeat(auto-fit,minmax(190px,1fr))] gap-4"><Field v-model.number="v.max_teams_per_branch" label="Most teams per branch" type="number" min="1" /><Field v-model.number="v.players_per_team" label="Players per team" type="number" min="1" /><Field v-model.number="v.fee_per_team" label="Fee per team (₹)" type="number" min="0" /><Field v-model="v.upi_id" label="UPI ID" placeholder="name@bank" /></div><FileBox class="mt-4" label="Affidavit format" field="affidavit_format" :url="v.affidavit_format" method="committee.upload_setting" @done="(x) => setFile(x, 'affidavit_format')" /></section>
				<section><h2 class="mb-1">Branches</h2><p class="mb-3 text-muted">{{ data.branches.length ? data.branches.map((b) => b.name).join(', ') : 'No branches yet. Branches can register only after you add them here.' }}</p><Field v-model="names" type="textarea" label="Add branches, one on each line" /><AppButton class="mt-3" look="line" :disabled="!names.trim()" @click="addBranches">Add branches</AppButton></section>
			</div>
			<aside class="flex min-w-0 flex-[1_1_330px] flex-col gap-4 rounded-lg bg-soft p-5 lg:sticky lg:top-4"><h2>How it will look</h2>
				<div class="overflow-hidden rounded-lg bg-white"><div class="px-4 py-2.5"><img :src="v.logo || '/assets/yuva/images/logo.png'" alt="" class="h-[70px] w-auto" /></div><div class="px-4 py-5 text-white" :style="{ background: v.main_color }"><div class="wide text-[34px]">{{ v.competition_name }}</div><div class="mt-2 text-[19px] font-semibold">Season {{ v.season_number }}</div><div class="mt-2">{{ [day(v.match_date), clock(v.kickoff_time)].filter(Boolean).join(', ') || 'Match date not set' }}<br />{{ v.ground || 'Ground not set' }}</div></div><div class="h-3" :style="{ background: v.second_color }"></div></div>
				<fieldset><legend class="mb-1 text-[19px] font-bold">Show to the public</legend><label v-for="[k, l] in SHOWS" :key="k" class="flex min-h-[46px] items-center justify-between border-b border-line">{{ l }}<input v-model="v[k]" type="checkbox" :true-value="1" :false-value="0" class="h-6 w-6 rounded text-main" /></label></fieldset>
				<AppButton type="submit" :loading="busy">Save season</AppButton>
			</aside>
		</form>
	</template>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { dialog } from 'frappe-ui'
import { app, applySeason, clock, day, get, message, post, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import FileBox from '@/components/FileBox.vue'

const SHOWS = [['show_live', 'Live scores'], ['show_timeline', 'Match timeline'], ['show_lineups', 'Team line-ups'], ['show_table', 'Groups and points table']]
const data = ref(null)
const v = ref(null)
const error = ref('')
const busy = ref(false)
const names = ref('')
async function set(value) {
	data.value = value
	v.value = value.season && { ...value.season }
	if (v.value?.kickoff_time) v.value.kickoff_time = String(v.value.kickoff_time).split(':').slice(0, 2).map((x) => x.padStart(2, '0')).join(':')
	app.season = await get('public.season')
	applySeason()
}
/** Keep what is typed but not saved yet. */
function setFile(value, field) {
	data.value = value
	v.value[field] = value.season[field]
	if (field === 'logo') app.season.logo = value.season.logo
}
onMounted(() => get('committee.settings').then(set).catch((e) => (error.value = message(e))))
async function save() {
	busy.value = true
	const out = await run('committee.save_settings', { values: v.value }, 'Season saved')
	if (out) await set(out)
	busy.value = false
}
async function addBranches() {
	const out = await run('committee.save_branches', { names: names.value.split('\n').map((n) => n.trim()).filter(Boolean) }, 'Branches added')
	if (out) {
		data.value = out
		names.value = ''
	}
}
function another() {
	dialog.prompt({
		title: v.value ? 'Start a new season?' : 'Make the first season',
		message: v.value ? 'The new season becomes the active one, with these settings and no teams. This season stays saved.' : '',
		confirmLabel: 'Make season',
		fields: [{ name: 'number', label: 'Season number', required: true }],
		onConfirm: async ({ values }) => set(await post('committee.new_season', { season_number: Number(values.number) })),
	})
}
</script>
