<template>
	<PhonePage :title="title" :bar="bar">
		<template v-if="d" #top><p class="mt-2">{{ d.unit }}{{ d.status ? `, ${d.team_count} ${d.team_count === 1 ? 'team' : 'teams'}` : '' }}</p></template>
		<template v-if="error">
			<p class="text-[18px]">{{ error }}</p>
			<p>You are signed in as {{ app.me.user }}.</p>
			<AppButton @click="signOut">Sign out</AppButton>
			<p v-if="app.season?.committee_contact" class="note">Is your unit's email wrong? Contact the committee: {{ app.season.committee_contact }}</p>
		</template>
		<template v-if="d">
			<p v-if="d.status === 'Correction'" class="rounded-lg border-2 border-bad p-4" role="alert"><b class="block text-bad">The committee asks you to correct this</b>{{ d.correction_note }}</p>

			<template v-if="editing && d.registration !== 'open'"><p class="text-[18px]">{{ d.registration === 'soon' ? `Registration has not opened yet.${d.opens ? ` It opens on ${day(d.opens)}.` : ''}` : `Registration is closed.${d.contact ? ` Contact the committee: ${d.contact}` : ''}` }}</p></template>
			<form v-else-if="editing" class="flex flex-1 flex-col gap-5" @submit.prevent="saveInterest">
				<fieldset v-for="[who, label] in OFFICERS" :key="who" class="flex flex-col gap-3 rounded-lg border border-line p-4">
					<legend class="wide px-1 text-[23px]">{{ label }}</legend>
					<Field v-model="officers[`${who}_name`]" :label="`${label}'s name`" maxlength="60" placeholder="Full name" required />
					<Field v-model="officers[`${who}_mobile`]" :label="`${label}'s phone number`" type="tel" inputmode="numeric" placeholder="10 digits" required />
					<Field v-model="officers[`${who}_email`]" :label="`${label}'s email`" type="email" required />
				</fieldset>
				<p class="note">After approval, we email the team links to the president and the secretary.</p>
				<fieldset v-for="(t, i) in clubs" :key="i" class="flex flex-col gap-3 rounded-lg border border-line p-4">
					<legend class="wide px-1 text-[23px]">Team {{ i + 1 }}</legend>
					<Field v-model="t.club_name" label="Club name" maxlength="40" required />
					<Field v-model="t.manager_name" label="Team manager, if any" maxlength="60" placeholder="Full name" :required="hasManager(t)" />
					<Field v-model="t.manager_mobile" label="Manager's phone number" type="tel" inputmode="numeric" placeholder="10 digits" :required="hasManager(t)" />
					<Field v-model="t.manager_email" label="Manager's email" type="email" help="The team's registration link also goes to this email. Without a manager, leave all three empty." :required="hasManager(t)" />
					<button v-if="canResize && clubs.length > 1" type="button" class="link min-h-[44px] self-start !text-bad" @click="clubs.splice(i, 1)">Remove this team</button>
				</fieldset>
				<AppButton v-if="canResize && clubs.length < d.max_teams" look="line" @click="clubs.push({ ...EMPTY })">Add another team</AppButton>
				<p v-if="canResize" class="note">A unit can enter {{ d.max_teams }} {{ d.max_teams === 1 ? 'team' : 'teams' }} at most.</p>
				<template v-if="!d.status">
					<section class="flex flex-col gap-3">
						<h2>Registration fee</h2>
						<dl class="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1 rounded-lg bg-soft px-4 py-3"><dt>{{ clubs.length }} × {{ rupees(d.fee_per_team) }}</dt><dd class="text-right text-[20px] font-bold">{{ rupees(d.fee_per_team * clubs.length) }}</dd><template v-if="d.upi_id"><dt>Pay by UPI to</dt><dd class="break-all text-right font-semibold">{{ d.upi_id }}</dd></template></dl>
						<Field v-model="utr" label="UPI transaction number" inputmode="numeric" maxlength="12" placeholder="12 digits" />
						<FileBox v-model="papers.payment_proof" label="Payment screenshot" field="payment_proof" hold />
					</section>
					<section class="flex flex-col gap-3">
						<h2>Unit committee affidavit</h2>
						<ol class="list-decimal pl-5"><li>Print the affidavit format.</li><li>Unit president and secretary sign it, with the unit seal.</li><li>Scan it or take a clear photo, then add it here.</li></ol>
						<a v-if="d.affidavit_format" :href="d.affidavit_format" class="link" download>Download affidavit format</a>
						<FileBox v-model="papers.affidavit" label="Signed affidavit" field="affidavit" hold />
					</section>
				</template>
				<p v-if="problem" class="font-semibold text-bad" role="alert">{{ problem }}</p>
				<p v-if="!d.status && missing.length" class="note">Not added yet: {{ missing.join(', ') }}. You can send now and add this later. The committee checks only when everything is here.</p>
				<AppButton type="submit" class="mt-auto w-full" :loading="busy">{{ d.status ? 'Save' : 'Send interest' }}</AppButton>
				<button v-if="d.status" type="button" class="link min-h-[44px]" @click="change = false">Cancel</button>
			</form>

			<template v-else-if="d.status === 'Approved'">
				<p>Each team adds its own members with its link or QR code. We emailed the links to the president, the secretary and the team managers. Share each link only with that team.</p>
				<section v-for="t in d.teams" :key="t.name" class="flex flex-col gap-3 rounded-lg border-2 border-main p-4">
					<div class="flex items-center gap-3"><ClubLogo :src="t.club_logo" :size="56" /><div class="min-w-0"><h2 class="break-words">{{ t.club_name }}</h2><p class="font-semibold" :class="t.status === 'Correction' ? 'text-bad' : 'text-main'">{{ stateOf(t) }}</p></div></div>
					<p v-if="t.status === 'Correction'">{{ t.note }}</p>
					<TeamLink v-if="['Draft', 'Correction'].includes(t.status) && d.registration === 'open'" :link="t.link" :name="t.club_name" />
					<details v-if="t.members.length"><summary class="min-h-[44px] cursor-pointer py-2 font-semibold">Members added: {{ t.members.length }}</summary><ol class="list-decimal pl-6"><li v-for="m in t.members" :key="m">{{ m }}</li></ol></details>
					<div class="border-t border-line pt-3">
						<form v-if="manager?.team === t.name" class="flex flex-col gap-3" @submit.prevent="saveManager"><Field v-model="manager.manager_name" label="Team manager" required /><Field v-model="manager.manager_mobile" label="Phone number" type="tel" inputmode="numeric" required /><Field v-model="manager.manager_email" label="Email" type="email" :help="t.manager_email ? 'A new email gets a new link. The old link and QR code stop working.' : 'We email the team link to the manager.'" required /><div class="grid grid-cols-2 gap-2.5"><AppButton type="submit" :loading="busy">Save</AppButton><AppButton look="line" @click="manager = null">Cancel</AppButton></div></form>
						<template v-else><p v-if="t.manager_name">Manager: <b>{{ t.manager_name }}</b>, {{ t.manager_mobile }}<br /><span class="break-all">{{ t.manager_email }}</span></p><p v-else>No team manager.</p><div class="flex flex-wrap gap-x-5"><button class="link min-h-[44px]" @click="edit(t)">{{ t.manager_name ? 'Change manager' : 'Add a manager' }}</button><template v-if="['Draft', 'Correction'].includes(t.status)"><button class="link min-h-[44px]" @click="emailLink(t)">Email the link again</button><button class="link min-h-[44px] !text-bad" @click="renew(t)">Make a new link</button></template></div></template>
					</div>
				</section>
				<p v-if="d.last_date" class="note">The teams must finish before the end of {{ day(d.last_date) }}.</p>
				<p class="note">Team code {{ d.team_code }}. Give it when you contact the committee.</p>
			</template>

			<template v-else>
				<section class="rounded-lg bg-soft p-4"><p v-if="d.officers_missing" class="mb-2 font-semibold text-bad">Add the president and the secretary. Tap Change details.</p><ul><li v-for="[who, label] in d.officers_missing ? [] : OFFICERS" :key="who" class="py-1">{{ label }}: <b>{{ d.officers[`${who}_name`] }}</b></li><li v-for="t in d.interest" :key="t.club_name" class="py-1"><b>{{ t.club_name }}</b>{{ t.manager_name ? `, manager ${t.manager_name}` : '' }}</li></ul><button v-if="d.can_change && d.registration === 'open'" class="link min-h-[44px]" @click="startEdit">Change details</button></section>
				<p v-if="d.registration === 'closed'" class="font-semibold text-bad">Registration is closed. Contact the committee{{ d.contact ? `: ${d.contact}` : '.' }}</p>
				<section class="flex flex-col gap-3">
					<div class="flex items-baseline justify-between"><h2>Registration fee</h2><b :class="d.fee_status === 'Correction' ? 'text-bad' : 'text-main'">{{ STATE[d.fee_status] }}</b></div>
					<dl class="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1 rounded-lg bg-soft px-4 py-3"><dt>{{ d.team_count }} × {{ rupees(d.fee_per_team) }}</dt><dd class="text-right text-[20px] font-bold">{{ rupees(d.fee_total) }}</dd><template v-if="d.upi_id"><dt>Pay by UPI to</dt><dd class="break-all text-right font-semibold">{{ d.upi_id }}</dd></template></dl>
					<form v-if="d.fee_status !== 'Accepted'" class="flex items-end gap-2" @submit.prevent="saveNumber"><Field v-model="utr" class="flex-1" label="UPI transaction number" inputmode="numeric" maxlength="12" placeholder="12 digits" required /><AppButton type="submit" look="line" :disabled="!utr || utr === d.upi_transaction_no">{{ utr && utr === d.upi_transaction_no ? 'Saved' : 'Save' }}</AppButton></form>
					<FileBox label="Payment screenshot" field="payment_proof" :url="d.payment_proof" method="unit.upload_paper" :locked="d.fee_status === 'Accepted'" @done="set" />
				</section>
				<section class="flex flex-col gap-3">
					<div class="flex items-baseline justify-between"><h2>Unit committee affidavit</h2><b :class="d.affidavit_status === 'Correction' ? 'text-bad' : 'text-main'">{{ STATE[d.affidavit_status] }}</b></div>
					<ol class="list-decimal pl-5"><li>Print the affidavit format.</li><li>Unit president and secretary sign it, with the unit seal.</li><li>Scan it or take a clear photo, then upload.</li></ol>
					<a v-if="d.affidavit_format" :href="d.affidavit_format" class="link" download>Download affidavit format</a>
					<FileBox label="Signed affidavit" field="affidavit" :url="d.affidavit" method="unit.upload_paper" :locked="d.affidavit_status === 'Accepted'" @done="set" />
				</section>
				<p v-if="d.status === 'Checking'" class="rounded-lg bg-soft p-4">Everything is sent. We will email you when it is checked. Then each team gets its link and QR code.</p>
				<p v-else-if="d.status === 'Interest'" class="note">The committee starts checking when all three are here: the transaction number, the screenshot and the affidavit.</p>
			</template>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { toast } from 'frappe-ui'
import { app, confirm, day, get, message, post, rupees, run, send, signOut } from '@/api'
import AppButton from '@/components/AppButton.vue'
import ClubLogo from '@/components/ClubLogo.vue'
import Field from '@/components/Field.vue'
import FileBox from '@/components/FileBox.vue'
import PhonePage from '@/components/PhonePage.vue'
import TeamLink from '@/components/TeamLink.vue'

const EMPTY = { club_name: '', manager_name: '', manager_mobile: '', manager_email: '' }
const OFFICERS = [['president', 'President'], ['secretary', 'Secretary']]
const HEAD = { Interest: 'Add what is missing', Checking: 'We are checking your papers', Correction: 'One thing to correct', Approved: 'Your unit is approved' }
const STATE = { Pending: '', Accepted: 'Accepted', Correction: 'Correct this' }
const d = ref(null)
const utr = ref('')
const error = ref('')
const problem = ref('')
const busy = ref(false)
const change = ref(false)
const clubs = ref([{ ...EMPTY }])
const officers = reactive({})
const manager = ref(null)
const papers = reactive({ payment_proof: null, affidavit: null })
const missing = computed(() => [!utr.value && 'transaction number', !papers.payment_proof && 'payment screenshot', !papers.affidavit && 'signed affidavit'].filter(Boolean))
const hasManager = (t) => !!(t.manager_name || t.manager_mobile || t.manager_email)
const canResize = computed(() => !d.value.status || d.value.can_resize)
const editing = computed(() => d.value && (!d.value.status || change.value))
const title = computed(() => (!d.value ? 'My unit' : editing.value ? (d.value.status ? 'Change details' : 'Show interest') : HEAD[d.value.status]))
const bar = computed(() => {
	if (!d.value) return ''
	if (editing.value) return d.value.status ? 'Change your unit and teams' : 'Step 1 of 3: Teams, payment and affidavit'
	return { Approved: 'Step 3 of 3: The teams add their members', Checking: 'Step 2 of 3: The committee is checking' }[d.value.status] || 'Step 1 of 3: Teams, payment and affidavit'
})
const stateOf = (t) =>
	({ Draft: `${t.ready} of ${d.value.players_per_team} members ready`, Correction: 'Correction needed', Submitted: 'Submitted, IDs are being checked', Confirmed: t.group ? `Confirmed, Group ${t.group}` : 'Confirmed' })[t.status]
function set(value) {
	d.value = value
	Object.assign(officers, value.officers)
	utr.value ||= value.upi_transaction_no || ''
}
onMounted(() => get('unit.mine').then(set).catch((e) => (error.value = message(e))))
function startEdit() {
	Object.assign(officers, d.value.officers)
	clubs.value = d.value.interest.map((t) => ({ ...t }))
	change.value = true
}
async function saveInterest() {
	busy.value = true
	problem.value = ''
	try {
		set(d.value.status ? await post('unit.show_interest', { teams: clubs.value, officers }) : await send('unit.send_interest', { teams: JSON.stringify(clubs.value), officers: JSON.stringify(officers), upi_transaction_no: utr.value }, papers))
		change.value = false
		window.scrollTo(0, 0)
	} catch (e) {
		problem.value = message(e)
	}
	busy.value = false
}
async function saveNumber() {
	const out = await run('unit.save_payment', { upi_transaction_no: utr.value }, 'Number saved')
	if (out) set(out)
}
const edit = (t) => (manager.value = { team: t.name, manager_name: t.manager_name, manager_mobile: t.manager_mobile, manager_email: t.manager_email })
async function saveManager() {
	busy.value = true
	const out = await run('unit.set_manager', manager.value, 'Manager saved')
	if (out) {
		set(out)
		manager.value = null
	}
	busy.value = false
}
async function emailLink(t) {
	if (await run('unit.email_link', { team: t.name })) toast.success(t.manager_email ? `Sent to ${t.manager_email}` : 'Sent to the president and the secretary')
}
async function renew(t) {
	if (!(await confirm({ title: 'Make a new link?', message: 'The old link and QR code stop working at once. Members already added stay. We email the new link to the manager, or to the president and the secretary if there is no manager.', confirmLabel: 'Make new link', theme: 'red' }))) return
	const out = await run('unit.new_link', { team: t.name }, 'New link ready')
	if (out) set(out)
}
</script>
