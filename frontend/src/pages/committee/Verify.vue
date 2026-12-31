<template>
	<p v-if="error" class="text-bad">{{ error }}</p>
	<div v-if="rows" class="flex flex-wrap items-start gap-8">
		<section class="min-w-0 flex-[999_1_560px]">
			<h1 class="mb-4">{{ waiting === 0 ? 'No units waiting' : waiting === 1 ? '1 unit to check' : `${waiting} units to check` }}</h1>
			<div class="mb-3 flex flex-wrap gap-2"><button v-for="f in filters" :key="f.value" type="button" class="min-h-[44px] rounded-lg border border-main px-4 font-semibold" :class="filter === f.value ? 'bg-main text-white' : 'text-main'" :aria-pressed="filter === f.value" @click="filter = f.value">{{ f.label }}</button></div>
			<div class="relative overflow-x-auto">
				<table class="data min-w-[620px]">
					<thead><tr><th>Unit</th><th>Teams</th><th>Fee</th><th>Affidavit</th><th>Members</th><th><span class="sr-only">Open</span></th></tr></thead>
					<tbody><tr v-for="r in shown" :key="r.name" :class="r.name === open?.name && 'bg-soft'"><th scope="row" class="font-bold">{{ r.unit }}</th><td>{{ r.team_count }}</td><td>{{ word(r.fee_status, paid(r)) }}</td><td>{{ word(r.affidavit_status, r.affidavit) }}</td><td>{{ r.status === 'Approved' ? `${r.players} of ${r.players_needed}` : 'Locked' }}</td><td class="text-right"><button type="button" class="min-h-[44px] rounded-lg border-2 border-main px-4 font-bold text-main" :aria-label="`Check ${r.unit}`" @click="show(r)">Check</button></td></tr></tbody>
				</table>
			</div>
			<p v-if="!shown.length" class="py-3 text-muted">{{ rows.length ? 'Nothing here.' : 'No unit has shown interest yet.' }}</p>
		</section>
		<section v-if="open" ref="panel" class="flex min-w-0 flex-[1_1_360px] flex-col gap-4 rounded-lg bg-soft p-5">
			<div><h2>{{ open.unit }}</h2><p class="text-muted">{{ open.team_count }} {{ open.team_count === 1 ? 'team' : 'teams' }}. <template v-if="open.email">Signs in with <span class="[overflow-wrap:anywhere]">{{ open.email }}</span></template><template v-else>The login is made when you approve.</template></p><ul class="mt-2"><li class="border-t border-line py-1.5"><template v-if="open.contact_name">{{ open.contact_role }} <b>{{ open.contact_name }}</b>, <a class="textlink" :href="`tel:${open.contact_mobile}`">{{ open.contact_mobile }}</a><br /><a class="textlink [overflow-wrap:anywhere]" :href="`mailto:${open.contact_email}`">{{ open.contact_email }}</a></template><span v-else class="text-muted">No contact person given</span></li><li v-for="c in open.clubs" :key="c.club_name" class="border-t border-line py-1.5"><b>{{ c.club_name }}</b><br /><template v-if="c.manager_name">Manager {{ c.manager_name }}, <a class="textlink" :href="`tel:${c.manager_mobile}`">{{ c.manager_mobile }}</a><br /><span class="[overflow-wrap:anywhere]">{{ c.manager_email }}</span></template><span v-else class="text-muted">No team manager</span></li></ul><p v-if="open.team_code" class="font-semibold">Team code {{ open.team_code }}</p></div>
			<div v-for="c in checks" :key="c.key" class="flex flex-col gap-3 rounded-lg bg-white p-4">
				<h3>{{ c.title }}</h3><p>{{ c.detail }}</p>
				<a v-if="c.file" :href="c.file" target="_blank" rel="noopener" class="link">Open {{ c.title.toLowerCase() }} file</a><p v-else-if="!c.ready" class="text-muted">Not sent yet</p>
				<div class="grid grid-cols-2 gap-2.5"><button type="button" class="min-h-[46px] rounded-lg border-2 border-main font-bold disabled:opacity-40" :class="state[c.key] === 'Accepted' ? 'bg-main text-white' : 'text-main'" :aria-pressed="state[c.key] === 'Accepted'" :disabled="!c.ready" @click="state[c.key] = 'Accepted'">Accept</button><button type="button" class="min-h-[46px] rounded-lg border-2 border-bad font-bold" :class="state[c.key] === 'Correction' ? 'bg-bad text-white' : 'text-bad'" :aria-pressed="state[c.key] === 'Correction'" @click="state[c.key] = 'Correction'">Ask to correct</button></div>
			</div>
			<Field v-if="correcting" v-model="state.note" type="textarea" label="Note emailed to the unit" placeholder="Say what to correct" />
			<AppButton :disabled="!canSave" :loading="busy" :look="correcting ? 'bad' : 'main'" @click="save">{{ correcting ? 'Email the correction' : state.fee === 'Accepted' && state.affidavit === 'Accepted' ? 'Approve and email the unit' : 'Save' }}</AppButton>
			<router-link v-if="open.status !== 'Approved' && open.link_token" :to="`/register/${open.link_token}`" class="link min-h-[44px] self-start py-2">Open the unit's registration</router-link>
			<button v-if="open.status !== 'Approved'" type="button" class="link min-h-[44px] self-start !text-bad" @click="remove">Remove this interest</button>
		</section>
	</div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { confirm, get, message, rupees, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'

const rows = ref(null)
const error = ref('')
const filter = ref('all')
const open = ref(null)
const panel = ref(null)
const busy = ref(false)
const state = reactive({ fee: '', affidavit: '', note: '' })
const isCash = (r) => r.payment_mode === 'Cash'
const paid = (r) => !!(isCash(r) ? r.cash_given_to : r.payment_proof && r.upi_transaction_no)
const feeText = (r) => {
	const total = rupees(r.fee_total)
	if (!isCash(r)) return `${total}. UPI number ${r.upi_transaction_no || 'not sent'}. Match it with the bank account.`
	return r.cash_given_to ? `${total} in cash, given to ${r.cash_given_to}. Check with ${r.cash_given_to} before you accept.` : `${total} in cash. The unit has not written who received it.`
}
const word = (status, sent) => (status === 'Pending' ? (sent ? 'To check' : 'Not sent') : status)
const count = (status) => rows.value.filter((r) => r.status === status).length
const waiting = computed(() => count('Checking'))
const filters = computed(() => [
	{ value: 'all', label: `All ${rows.value.length}` },
	...[['Checking', 'To check'], ['Interest', 'Not complete'], ['Correction', 'Correction'], ['Approved', 'Approved']].map(([value, label]) => ({ value, label: `${label} ${count(value)}` })),
])
const shown = computed(() => rows.value.filter((r) => filter.value === 'all' || r.status === filter.value))
const checks = computed(() => [
	{ key: 'fee', title: 'Fee', file: isCash(open.value) ? null : open.value.payment_proof, ready: paid(open.value), detail: feeText(open.value) },
	{ key: 'affidavit', title: 'Affidavit', file: open.value.affidavit, ready: open.value.affidavit, detail: 'Look for the signatures of the president and the secretary, and the unit seal.' },
])
const correcting = computed(() => [state.fee, state.affidavit].includes('Correction'))
const canSave = computed(() => (state.fee !== open.value.fee_status || state.affidavit !== open.value.affidavit_status || (correcting.value && state.note !== open.value.correction_note)) && (!correcting.value || state.note.trim()))
async function show(r, move = true) {
	open.value = r
	Object.assign(state, { fee: r.fee_status, affidavit: r.affidavit_status, note: r.correction_note || '' })
	await nextTick()
	if (move && window.innerWidth < 1000) panel.value?.scrollIntoView({ block: 'start' })
}
function set(list) {
	rows.value = list
	const again = list.find((r) => r.name === open.value?.name)
	if (again) show(again, false)
}
onMounted(() => get('committee.registrations').then((list) => { set(list); const first = list.find((r) => r.status === 'Checking'); if (first) show(first, false) }).catch((e) => (error.value = message(e))))
async function remove() {
	const { name, unit } = open.value
	if (!(await confirm({ title: `Remove the interest of ${unit}?`, message: 'The details, payment proof and affidavit are deleted. The unit can then send the form again.', confirmLabel: 'Remove', theme: 'red' }))) return
	const out = await run('committee.remove_interest', { name }, 'Removed')
	if (!out) return
	open.value = null
	rows.value = out === true ? [] : out
}
async function save() {
	busy.value = true
	const out = await run('committee.verify', { name: open.value.name, fee_status: state.fee, affidavit_status: state.affidavit, note: correcting.value ? state.note : null }, 'Saved')
	if (out) set(out)
	busy.value = false
}
</script>
