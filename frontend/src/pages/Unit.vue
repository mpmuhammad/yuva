<template>
	<PhonePage :title="title" :bar="bar">
		<template v-if="d" #top><p v-if="!d.unit" class="mt-2">No login is needed.</p><p v-else class="mt-2">{{ d.unit }}{{ d.status ? `, ${d.team_count} ${d.team_count === 1 ? 'team' : 'teams'}` : '' }}</p></template>
		<template v-if="error">
			<p class="text-[18px]">{{ error }}</p>
			<template v-if="!fresh && !token"><p>You are signed in as {{ app.me.user }}.</p><AppButton @click="signOut">Sign out</AppButton></template>
			<p v-if="app.season?.committee_contact" class="note">Contact the committee: {{ app.season.committee_contact }}</p>
		</template>
		<template v-if="d">
			<section v-if="d.login" class="flex flex-1 flex-col gap-4">
				<p class="text-[18px]">Sign in to see your team links, QR codes and news from the committee.</p>
				<p class="rounded-lg bg-soft p-4">Sign in with <b class="break-all">{{ d.login }}</b>. The password is in the approval email. If you do not have it, choose "Forgot password?" on the login page.</p>
				<AppButton class="mt-auto w-full" @click="login('/unit')">Sign in</AppButton>
			</section>
			<p v-if="d.status === 'Correction'" class="rounded-lg border-2 border-bad p-4" role="alert"><b class="block text-bad">The committee asks you to correct this</b>{{ d.correction_note }}</p>

			<template v-if="d.login" />
			<template v-else-if="editing && d.registration !== 'open'"><p class="text-[18px]">{{ d.registration === 'soon' ? `Registration has not opened yet.${d.opens ? ` It opens on ${day(d.opens)}.` : ''}` : `Registration is closed.${d.contact ? ` Contact the committee: ${d.contact}` : ''}` }}</p></template>
			<form v-else-if="editing" class="flex flex-1 flex-col gap-5" @submit.prevent="saveInterest">
				<Field v-if="!d.status" v-model="unit" label="Unit" :options="units" empty="Choose your unit" :help="d.contact ? `Is your unit not here? Contact the committee: ${d.contact}` : 'Is your unit not here? Contact the committee.'" required />
				<fieldset class="flex flex-col gap-3 rounded-lg border border-line p-4">
					<legend class="wide px-1 text-[23px]">President or secretary</legend>
					<Field v-model="person.contact_role" label="Position" :options="['President', 'Secretary']" empty="Choose" required />
					<Field v-model="person.contact_name" label="Name" maxlength="60" placeholder="Full name" required />
					<Field v-model="person.contact_mobile" label="Phone number" type="tel" inputmode="numeric" placeholder="10 digits" required />
					<Field v-model="person.contact_email" label="Email" type="email" help="We send the status and the team links here. After approval, the unit signs in with this email." required />
				</fieldset>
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
						<dl class="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1 rounded-lg bg-soft px-4 py-3"><dt>{{ clubs.length }} × {{ rupees(d.fee_per_team) }}</dt><dd class="text-right text-[20px] font-bold">{{ rupees(d.fee_per_team * clubs.length) }}</dd><template v-if="d.upi_id && pay.payment_mode === 'UPI'"><dt>Pay by UPI to</dt><dd class="break-all text-right font-semibold">{{ d.upi_id }}</dd></template></dl>
						<PaymentFields v-model="pay" />
						<FileBox v-if="pay.payment_mode === 'UPI'" v-model="papers.payment_proof" label="Payment screenshot" field="payment_proof" hold />
					</section>
					<section class="flex flex-col gap-3">
						<h2>Unit committee affidavit</h2>
						<AffidavitSteps :format="d.affidavit_format" />
						<FileBox v-model="papers.affidavit" label="Signed affidavit" field="affidavit" hold />
					</section>
				</template>
				<p v-if="problem" class="font-semibold text-bad" role="alert">{{ problem }}</p>
				<p v-if="!d.status && missing.length" class="note">Not added yet: {{ missing.join(', ') }}. You can send now and add this later, with a link that we email you. The committee checks only when everything is here.</p>
				<AppButton type="submit" class="mt-auto w-full" :loading="busy">{{ d.status ? 'Save' : 'Send interest' }}</AppButton>
				<button v-if="d.status" type="button" class="link min-h-[44px]" @click="change = false">Cancel</button>
			</form>

			<template v-else-if="d.status === 'Approved'">
				<p>Add the members here, or share the link or QR code so that the team adds them. We emailed the links to {{ d.person.contact_name || 'the unit' }} and the team managers. Share each link only with that team.</p>
				<section v-for="t in d.teams" :key="t.name" class="flex flex-col gap-3 rounded-lg border-2 border-main p-4">
					<div class="flex items-center gap-3"><ClubLogo :src="t.club_logo" :size="56" /><div class="min-w-0"><h2 class="break-words">{{ t.club_name }}</h2><p class="font-semibold" :class="t.status === 'Correction' ? 'text-bad' : 'text-main'">{{ stateOf(t) }}</p></div></div>
					<p v-if="t.status === 'Correction'">{{ t.note }}</p>
					<ul v-if="t.members.length && canAdd(t)" class="border-t border-line">
						<li v-for="m in t.members" :key="m.no" class="border-b border-line"><router-link :to="`${pathOf(t)}/${m.no}`" class="grid min-h-[48px] grid-cols-[34px_minmax(0,1fr)_auto] items-center gap-2 py-1.5"><b class="text-[19px] text-main">{{ m.no }}</b><span class="break-words">{{ m.name }}</span><span class="text-[15px]" :class="m.ready ? 'text-muted' : 'font-semibold text-bad'">{{ m.ready ? 'Ready' : 'Not complete' }}</span></router-link></li>
					</ul>
					<template v-if="canAdd(t)">
						<AppButton v-if="t.members.length < d.players_per_team" class="w-full" @click="router.push(`${pathOf(t)}/new`)">Add a team member</AppButton>
						<AppButton v-else class="w-full" @click="router.push(pathOf(t))">Check and submit the team</AppButton>
						<router-link :to="pathOf(t)" class="link self-start py-2">Team page, club logo and captain</router-link>
						<h3 class="mt-1 border-t border-line pt-4 text-[19px]">Or let the team add them</h3>
						<TeamLink :link="t.link" :name="t.club_name" quiet />
					</template>
					<details v-if="t.members.length && !canAdd(t)"><summary class="min-h-[44px] cursor-pointer py-2 font-semibold">Members added: {{ t.members.length }}</summary><ul><li v-for="m in t.members" :key="m.no" class="grid grid-cols-[34px_minmax(0,1fr)] py-0.5"><b class="text-main">{{ m.no }}</b>{{ m.name }}</li></ul></details>
					<div class="border-t border-line pt-3">
						<form v-if="manager?.team === t.name" class="flex flex-col gap-3" @submit.prevent="saveManager"><Field v-model="manager.manager_name" label="Team manager" required /><Field v-model="manager.manager_mobile" label="Phone number" type="tel" inputmode="numeric" required /><Field v-model="manager.manager_email" label="Email" type="email" :help="t.manager_email ? 'A new email gets a new link. The old link and QR code stop working.' : 'We email the team link to the manager.'" required /><div class="grid grid-cols-2 gap-2.5"><AppButton type="submit" :loading="busy">Save</AppButton><AppButton look="line" @click="manager = null">Cancel</AppButton></div></form>
						<template v-else><p v-if="t.manager_name">Manager: <b>{{ t.manager_name }}</b>, {{ t.manager_mobile }}<br /><span class="break-all">{{ t.manager_email }}</span></p><p v-else>No team manager.</p><div class="flex flex-wrap gap-x-5"><button class="link min-h-[44px]" @click="edit(t)">{{ t.manager_name ? 'Change manager' : 'Add a manager' }}</button><template v-if="['Draft', 'Correction'].includes(t.status)"><button class="link min-h-[44px]" @click="emailLink(t)">Email the link again</button><button class="link min-h-[44px] !text-bad" @click="renew(t)">Make a new link</button></template></div></template>
					</div>
				</section>
				<p v-if="d.last_date" class="note">The teams must finish before the end of {{ day(d.last_date) }}.</p>
				<p class="note">Team code {{ d.team_code }}. Give it when you contact the committee.</p>
			</template>

			<template v-else>
				<p class="text-[18px]" role="status">{{ lead }}</p>
				<p v-if="d.registration === 'closed'" class="font-semibold text-bad">Registration is closed. Contact the committee{{ d.contact ? `: ${d.contact}` : '.' }}</p>
				<ul class="rounded-lg border border-line px-4">
					<CheckRow :title="d.team_count === 1 ? 'Team' : 'Teams'" name="details" :text="teamsText" :done="!d.person_missing" :action="canWrite && (d.person_missing ? 'Add' : 'Change')" @toggle="startEdit" />
					<CheckRow :title="`Registration fee, ${rupees(d.fee_total)}`" name="payment" :text="feeText" :done="paid" :bad="d.fee_status === 'Correction'" :open="open === 'fee'" :action="canWrite && d.fee_status !== 'Accepted' && actionOf(d.fee_status, paid)" @toggle="toggle('fee')">
						<p v-if="d.upi_id && pay.payment_mode === 'UPI'">Pay by UPI to <b class="break-all">{{ d.upi_id }}</b></p>
						<form class="flex flex-col gap-3" @submit.prevent="savePayment"><PaymentFields v-model="pay" required /><AppButton type="submit" look="line" :disabled="paySaved">{{ paySaved ? 'Saved' : 'Save payment' }}</AppButton></form>
						<FileBox v-if="pay.payment_mode === 'UPI'" label="Payment screenshot" field="payment_proof" :url="d.payment_proof" method="unit.upload_paper" :params="key" @done="done" />
					</CheckRow>
					<CheckRow title="Signed affidavit" name="affidavit" :text="affidavitText" :done="d.affidavit" :bad="d.affidavit_status === 'Correction'" :open="open === 'affidavit'" :action="canWrite && d.affidavit_status !== 'Accepted' && actionOf(d.affidavit_status, d.affidavit)" @toggle="toggle('affidavit')">
						<AffidavitSteps :format="d.affidavit_format" />
						<FileBox label="Signed affidavit" field="affidavit" :url="d.affidavit" method="unit.upload_paper" :params="key" @done="done" />
					</CheckRow>
				</ul>
				<p v-if="token" class="note">We emailed the link of this page to {{ d.person.contact_email }}. Open it again to see the status. Do not share it.</p>
			</template>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'frappe-ui'
import { app, confirm, day, get, login, message, post, rupees, run, send, signOut } from '@/api'
import AffidavitSteps from '@/components/AffidavitSteps.vue'
import AppButton from '@/components/AppButton.vue'
import CheckRow from '@/components/CheckRow.vue'
import ClubLogo from '@/components/ClubLogo.vue'
import Field from '@/components/Field.vue'
import FileBox from '@/components/FileBox.vue'
import PaymentFields from '@/components/PaymentFields.vue'
import PhonePage from '@/components/PhonePage.vue'
import TeamLink from '@/components/TeamLink.vue'

const props = defineProps({ fresh: Boolean, token: String })
const router = useRouter()
const EMPTY = { club_name: '', manager_name: '', manager_mobile: '', manager_email: '' }
const HEAD = { Interest: 'We have your interest', Checking: 'We are checking your papers', Correction: 'One thing to correct', Approved: 'Your unit is approved' }
const d = ref(null)
const unit = ref('')
const pay = ref({ payment_mode: 'UPI', upi_transaction_no: '', cash_given_to: '' })
const error = ref('')
const problem = ref('')
const busy = ref(false)
const change = ref(false)
/** The part of the checklist that is open: fee, affidavit or nothing. */
const open = ref('')
const clubs = ref([{ ...EMPTY }])
const person = reactive({ contact_role: '', contact_name: '', contact_mobile: '', contact_email: '' })
const manager = ref(null)
const papers = reactive({ payment_proof: null, affidavit: null })
const missing = computed(() =>
	[
		...(pay.value.payment_mode === 'Cash' ? [!pay.value.cash_given_to && 'who received the cash'] : [!pay.value.upi_transaction_no && 'transaction number', !papers.payment_proof && 'payment screenshot']),
		!papers.affidavit && 'signed affidavit',
	].filter(Boolean),
)
const paySaved = computed(() => {
	const { payment_mode: mode, upi_transaction_no: utr, cash_given_to: cash } = pay.value
	return mode === (d.value.payment_mode || 'UPI') && (mode === 'Cash' ? !!cash && cash === d.value.cash_given_to : !!utr && utr === d.value.upi_transaction_no)
})
const paid = computed(() => (d.value.payment_mode === 'Cash' ? !!d.value.cash_given_to : !!d.value.upi_transaction_no && d.value.payment_proof))
const canWrite = computed(() => d.value.can_change && d.value.registration === 'open')
const actionOf = (status, there) => (status === 'Correction' ? 'Correct' : there ? 'Change' : 'Add')
const teamsText = computed(() => {
	const { person_missing: none, person: who, interest } = d.value
	return `${interest.map((t) => t.club_name).join(', ')}. ${none ? 'Add the president or the secretary' : `${who.contact_role} ${who.contact_name}`}.`
})
const feeText = computed(() => {
	const { fee_status: status, payment_mode: mode, cash_given_to: cash, upi_transaction_no: utr } = d.value
	if (status === 'Correction') return 'Correct this'
	const how = mode === 'Cash' ? cash && `Cash given to ${cash}` : utr && `UPI number ${utr}`
	if (!paid.value) return how ? `${how}. Add the screenshot` : d.value.payment_proof ? 'Add the transaction number' : 'Not added yet'
	return status === 'Accepted' ? `Accepted. ${how}` : how
})
const affidavitText = computed(() => (d.value.affidavit_status === 'Correction' ? 'Correct this' : d.value.affidavit_status === 'Accepted' ? 'Accepted' : d.value.affidavit ? 'Added' : 'Not added yet'))
const needed = computed(() => [!paid.value && 'payment details', !d.value.affidavit && 'signed affidavit'].filter(Boolean))
const lead = computed(() => {
	if (d.value.status === 'Checking') return 'Everything is sent. We will email you when it is checked. Then the unit gets its login, and each team its link and QR code.'
	if (d.value.status === 'Correction') return 'Correct the part marked in red. The rest stays as it is.'
	return `Add the ${needed.value.join(' and the ')}. Then the committee starts checking.`
})
const key = computed(() => (props.token ? { token: props.token } : {}))
const units = computed(() => d.value.units.map((u) => ({ value: u.name, label: u.sent ? `${u.name} (already sent)` : u.name, disabled: u.sent })))
const hasManager = (t) => !!(t.manager_name || t.manager_mobile || t.manager_email)
const canResize = computed(() => !d.value.status || d.value.can_resize)
const editing = computed(() => d.value && !d.value.login && (!d.value.status || change.value))
const title = computed(() => (!d.value ? 'My unit' : editing.value ? (d.value.status ? 'Change details' : 'Show interest') : HEAD[d.value.status]))
const bar = computed(() => {
	if (!d.value) return ''
	if (editing.value) return d.value.status ? 'Change your unit and teams' : 'Step 1 of 3: Teams, payment and affidavit'
	return { Approved: 'Step 3 of 3: Add the team members', Checking: 'Step 2 of 3: The committee is checking' }[d.value.status] || (d.value.status === 'Interest' ? 'Step 1 of 3: Not complete yet' : 'Step 1 of 3: Send the correction')
})
const canAdd = (t) => ['Draft', 'Correction'].includes(t.status) && d.value.registration === 'open'
/** The team's own page. Its key is the last part of the link. */
const pathOf = (t) => `/team/${t.link.split('/').pop()}`
const stateOf = (t) =>
	({ Draft: `${t.ready} of ${d.value.players_per_team} members ready`, Correction: 'Correction needed', Submitted: 'Submitted, the committee is checking', Confirmed: t.group ? `Confirmed, Group ${t.group}` : 'Confirmed' })[t.status]
const fill = (to, from) => Object.keys(to).forEach((k) => (to[k] = from?.[k] || ''))
function set(value) {
	d.value = value
	fill(person, value.person)
	if (value.status) pay.value = { payment_mode: value.payment_mode || 'UPI', upi_transaction_no: value.upi_transaction_no || pay.value.upi_transaction_no, cash_given_to: value.cash_given_to || pay.value.cash_given_to }
}
// The open form becomes the private page after sending, without loading the page again.
watch(
	() => [props.fresh, props.token],
	async () => {
		try {
			const out = props.fresh ? await get('unit.form') : await get('unit.mine', key.value)
			if (!props.fresh && !out.status) return router.replace('/register')
			set(out)
		} catch (e) {
			error.value = message(e)
		}
	},
	{ immediate: true },
)
function startEdit() {
	fill(person, d.value.person)
	clubs.value = d.value.interest.map((t) => ({ ...t }))
	change.value = true
}
async function saveInterest() {
	busy.value = true
	problem.value = ''
	try {
		if (d.value.status) set(await post('unit.show_interest', { teams: clubs.value, person, ...key.value }))
		else {
			const { token } = await send('unit.send_interest', { unit: unit.value, teams: JSON.stringify(clubs.value), person: JSON.stringify(person), ...pay.value }, { ...papers, payment_proof: pay.value.payment_mode === 'UPI' ? papers.payment_proof : null })
			await router.replace(`/register/${token}`)
		}
		change.value = false
		window.scrollTo(0, 0)
	} catch (e) {
		problem.value = message(e)
	}
	busy.value = false
}
async function savePayment() {
	const out = await run('unit.save_payment', { ...pay.value, ...key.value }, 'Payment saved')
	if (out) done(out)
}
function toggle(part) {
	open.value = open.value === part ? '' : part
}
/** Close the open part when nothing more is needed in it. */
function done(out) {
	set(out)
	const ready = open.value === 'fee' ? paid.value && out.fee_status !== 'Correction' : out.affidavit_status !== 'Correction'
	if (ready) open.value = ''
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
	if (await run('unit.email_link', { team: t.name })) toast.success(t.manager_email ? `Sent to ${t.manager_email}` : 'Sent to the unit')
}
async function renew(t) {
	if (!(await confirm({ title: 'Make a new link?', message: 'The old link and QR code stop working at once. Members already added stay. We email the new link to the manager, or to the unit if there is no manager.', confirmLabel: 'Make new link', theme: 'red' }))) return
	const out = await run('unit.new_link', { team: t.name }, 'New link ready')
	if (out) set(out)
}
</script>
