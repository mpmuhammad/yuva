<template>
	<p v-if="error" class="text-bad">{{ error }}</p>
	<template v-if="d">
		<div class="mb-4 flex flex-wrap items-center justify-between gap-4">
			<h1>{{ d.confirmed ? 'Matches' : grouped ? 'Make the groups' : 'Make the matches' }}</h1>
			<div class="flex flex-wrap gap-3">
				<AppButton v-if="!d.confirmed && grouped" look="line" :disabled="d.teams.length < 2" :loading="busy" @click="change('random_draw')">Draw at random</AppButton>
				<AppButton v-if="!d.confirmed" :disabled="d.teams.length < 2 || !!problem" :loading="busy" @click="make">{{ grouped ? 'Confirm groups' : 'Make the matches' }}</AppButton>
				<AppButton v-else-if="!started" look="line" :loading="busy" @click="reopen">Change groups</AppButton>
			</div>
		</div>
		<p v-if="!d.confirmed" class="mb-5 rounded-lg px-4 py-3 font-semibold" :class="problem ? 'bg-bad text-white' : 'bg-second'" role="status">{{ problem || `${d.teams.length} confirmed teams.${d.waiting ? ` ${d.waiting} more are not confirmed yet and will not be in the draw.` : ''}` }}</p>
		<section v-for="u in d.undecided" :key="u.group" class="mb-6 rounded-lg border-2 border-bad p-5">
			<h2>Group {{ u.group }}: draw lots</h2>
			<p class="my-2">These teams are level on points and goals. Draw lots, then put them in order. The first is above the others.</p>
			<div class="flex flex-wrap items-end gap-3"><Field v-for="(t, i) in u.teams" :key="t.name" v-model="lots[u.group][i]" :label="`Place ${i + 1}`" :options="u.teams.map((x) => ({ value: x.name, label: x.team_name }))" /><AppButton :disabled="new Set(lots[u.group]).size < u.teams.length" :loading="busy" @click="change('set_lots', { order: lots[u.group] })">Save order</AppButton></div>
		</section>
		<div v-if="!d.confirmed && grouped" class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
			<section v-for="g in columns" :key="g.name" class="rounded-xl border border-line p-4"><div class="flex items-baseline justify-between"><h2>{{ g.name ? `Group ${g.name}` : 'No group yet' }}</h2><span class="text-muted">{{ g.teams.length }} teams</span></div>
				<div v-for="t in g.teams" :key="t.name" class="flex items-center justify-between gap-3 border-b border-line py-2"><span class="min-w-0 break-words font-bold">{{ t.team_name }}</span><select class="field-input !w-auto" :value="t.group_name || ''" :aria-label="`Group for ${t.team_name}`" :disabled="busy" @change="change('set_group', { team: t.name, group: $event.target.value })"><option v-if="!t.group_name" value="" disabled>Choose</option><option v-for="n in d.group_names" :key="n" :value="n">Group {{ n }}</option></select></div></section>
		</div>
		<div v-if="d.confirmed" class="relative overflow-x-auto"><table class="data min-w-[900px]"><thead><tr><th>No.</th><th>Match</th><th>Stage</th><th>Kick-off</th><th>Ground</th><th>Referee</th><th></th></tr></thead><tbody>
			<tr v-for="m in d.matches" :key="m.name"><td class="font-extrabold text-main">{{ m.match_no }}</td><th scope="row" class="font-bold">{{ m.name_a }} {{ scoreLine(m) }} {{ m.name_b }}<span v-if="penaltyLine(m)" class="note block font-medium">{{ penaltyLine(m) }}</span></th><td>{{ m.stage === 'Group' ? `Group ${m.group_name}` : m.stage }}</td>
				<template v-if="edit?.name === m.name"><td><input v-model="edit.kickoff" type="datetime-local" class="field-input" aria-label="Kick-off" /></td><td><input v-model="edit.ground" list="grounds" class="field-input" aria-label="Ground" /></td><td><input v-model="edit.referee" class="field-input" aria-label="Referee" /></td><td><AppButton :loading="busy" @click="saveMatch">Save</AppButton></td></template>
				<template v-else><td>{{ kickoff(m.kickoff) || 'Not set' }}</td><td>{{ m.ground || 'Not set' }}</td><td>{{ m.referee || 'Not set' }}</td><td class="text-right"><button class="link min-h-[44px]" @click="edit = { name: m.name, kickoff: (m.kickoff || '').slice(0, 16).replace(' ', 'T'), ground: m.ground || '', referee: m.referee || '' }">Edit</button></td></template></tr>
		</tbody></table><datalist id="grounds"><option v-for="g in d.grounds" :key="g" :value="g" /></datalist></div>
		<p v-if="over" class="mt-8 border-t border-line pt-5"><b>The season is finished.</b> The players' ID files are not needed any more. <button class="link min-h-[44px] !text-bad" @click="wipe">Delete all ID files</button></p>
	</template>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { toast } from 'frappe-ui'
import { app, confirm, get, kickoff, message, penaltyLine, run, scoreLine } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'

const d = ref(null)
const error = ref('')
const busy = ref(false)
const edit = ref(null)
const lots = reactive({})
const grouped = computed(() => d.value.format === 'Groups then Knockout')
const started = computed(() => d.value.matches.some((m) => m.state !== 'Not started'))
const over = computed(() => d.value.matches.length && d.value.matches.every((m) => m.state === 'Full time'))
const columns = computed(() => {
	const free = d.value.teams.filter((t) => !d.value.group_names.includes(t.group_name))
	return [...(free.length ? [{ name: '', teams: free }] : []), ...d.value.group_names.map((name) => ({ name, teams: d.value.teams.filter((t) => t.group_name === name) }))]
})
const problem = computed(() => {
	if (!grouped.value || !d.value.teams.length) return ''
	if (!columns.value[0].name) return 'Put every team in a group, or draw at random.'
	for (const g of columns.value) {
		if (g.teams.length < 2) return `Group ${g.name} needs at least 2 teams.`
		for (const t of g.teams) {
			const all = d.value.teams.filter((x) => x.branch === t.branch).length
			if (all <= d.value.group_names.length && g.teams.filter((x) => x.branch === t.branch).length > 1) return `${t.branch} has more than one team in Group ${g.name}. Move one to continue.`
		}
	}
	return ''
})
function set(value) {
	d.value = value
	for (const u of value.undecided) lots[u.group] = u.teams.map((t) => t.name)
	if (app.season) app.season.draw_confirmed = value.confirmed
}
onMounted(() => get('committee.draw').then(set).catch((e) => (error.value = message(e))))
async function change(method, params, done) {
	busy.value = true
	const out = await run(`committee.${method}`, params, done)
	if (out) set(out)
	busy.value = false
	return out
}
async function make() {
	const text = grouped.value ? 'This makes all matches and points tables, and emails every branch its group.' : 'This makes all matches of the season.'
	if (await confirm({ title: 'Confirm the draw?', message: text, confirmLabel: 'Confirm' })) change('confirm_draw', {}, 'Matches are ready')
}
async function reopen() {
	if (await confirm({ title: 'Change the groups?', message: 'All matches are removed, with their times and grounds. You can confirm the groups again.', confirmLabel: 'Remove matches', theme: 'red' })) change('reopen_draw')
}
async function saveMatch() {
	const v = edit.value
	if (await change('save_match', { ...v, kickoff: v.kickoff ? v.kickoff.replace('T', ' ') + ':00' : null }, 'Match saved')) edit.value = null
}
async function wipe() {
	if (!(await confirm({ title: 'Delete all ID files?', message: 'The ID proof files of every player in this season are deleted. This cannot be undone.', confirmLabel: 'Delete files', theme: 'red' }))) return
	const out = await run('committee.delete_id_files')
	if (out) toast.success(`${out.deleted} files deleted`)
}
</script>
