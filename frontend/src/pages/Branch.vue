<template>
	<PhonePage :title="HEAD[d?.status] || 'My branch'" :bar="d ? (d.status === 'Approved' ? 'Step 4 of 4: Add your players' : d.status === 'Checking' ? 'Step 3 of 4: The committee is checking' : 'Step 2 of 4: Pay and send the affidavit') : ''">
		<template v-if="d" #top><p class="mt-2">{{ d.branch }}, {{ d.team_count }} {{ d.team_count === 1 ? 'team' : 'teams' }}</p></template>
		<template v-if="error"><p class="text-bad">{{ error }}</p><router-link to="/sign-in" class="link">Sign in</router-link></template>
		<template v-if="d">
			<p v-if="d.status === 'Correction'" class="rounded-lg border-2 border-bad p-4" role="alert"><b class="block text-bad">The committee asks you to correct this</b>{{ d.correction_note }}</p>
			<p v-if="d.registration === 'closed' && d.status !== 'Approved'" class="font-semibold text-bad">The last date to register has passed. Contact the committee{{ d.contact ? `: ${d.contact}` : '.' }}</p>

			<template v-if="d.status === 'Approved'">
				<div class="rounded-lg bg-soft p-4"><div class="font-semibold">Your team code</div><div class="wide text-[32px]">{{ d.team_code }}</div><div class="note">Give this code when you contact the committee.</div></div>
				<router-link v-for="t in d.teams" :key="t.name" :to="`/branch/team/${encodeURIComponent(t.name)}`" class="flex min-h-[76px] items-center justify-between gap-3 rounded-lg border-2 border-main px-4 py-3">
					<span class="min-w-0"><span class="block break-words text-[20px] font-bold">{{ t.team_name }}</span><span class="text-muted">{{ t.status === 'Correction' ? 'Correction needed' : t.status === 'Draft' ? `${t.players.filter((p) => !p.missing.length).length} of ${d.players_per_team} players ready` : t.status === 'Submitted' ? 'Submitted, IDs are being checked' : t.group ? `Confirmed, Group ${t.group}` : 'Confirmed' }}</span></span>
					<span class="font-bold text-main underline">Open</span>
				</router-link>
				<p v-if="d.last_date" class="note">Finish before the end of {{ day(d.last_date) }}.</p>
			</template>

			<template v-else>
				<section class="flex flex-col gap-3">
					<div class="flex items-baseline justify-between"><h2>Registration fee</h2><b :class="d.fee_status === 'Correction' ? 'text-bad' : 'text-main'">{{ STATE[d.fee_status] }}</b></div>
					<dl class="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1 rounded-lg bg-soft px-4 py-3">
						<dt>{{ d.team_count }} × {{ rupees(d.fee_per_team) }}</dt><dd class="text-right text-[20px] font-bold">{{ rupees(d.fee_total) }}</dd>
						<template v-if="d.upi_id"><dt>Pay by UPI to</dt><dd class="break-all text-right font-semibold">{{ d.upi_id }}</dd></template>
					</dl>
					<form v-if="d.fee_status !== 'Accepted'" class="flex items-end gap-2" @submit.prevent="saveNumber"><Field v-model="utr" class="flex-1" label="UPI transaction number" inputmode="numeric" maxlength="12" placeholder="12 digits" required /><AppButton type="submit" look="line" :disabled="!utr || utr === d.upi_transaction_no">{{ utr && utr === d.upi_transaction_no ? 'Saved' : 'Save' }}</AppButton></form>
					<FileBox label="Payment screenshot" field="payment_proof" :url="d.payment_proof" method="branch.upload_paper" :locked="d.fee_status === 'Accepted'" @done="set" />
				</section>
				<section class="flex flex-col gap-3">
					<div class="flex items-baseline justify-between"><h2>Committee affidavit</h2><b :class="d.affidavit_status === 'Correction' ? 'text-bad' : 'text-main'">{{ STATE[d.affidavit_status] }}</b></div>
					<ol class="list-decimal pl-5"><li>Print the affidavit format.</li><li>Branch president and secretary sign it, with the branch seal.</li><li>Scan it or take a clear photo, then upload.</li></ol>
					<a v-if="d.affidavit_format" :href="d.affidavit_format" class="link" download>Download affidavit format</a>
					<FileBox label="Signed affidavit" field="affidavit" :url="d.affidavit" method="branch.upload_paper" :locked="d.affidavit_status === 'Accepted'" @done="set" />
				</section>
				<p v-if="d.status === 'Checking'" class="rounded-lg bg-soft p-4">Everything is sent. We will email you when it is checked.</p>
				<p v-else-if="d.status === 'Interest'" class="note">The committee starts checking when all three are here: the transaction number, the screenshot and the affidavit.</p>
			</template>
		</template>
	</PhonePage>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { day, get, message, rupees, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import FileBox from '@/components/FileBox.vue'
import PhonePage from '@/components/PhonePage.vue'

const HEAD = { Interest: 'Pay and send the affidavit', Checking: 'We are checking your papers', Correction: 'One thing to correct', Approved: 'Your branch is approved' }
const STATE = { Pending: '', Accepted: 'Accepted', Correction: 'Correct this' }
const d = ref(null)
const utr = ref('')
const error = ref('')
function set(value) {
	d.value = value
	utr.value ||= value.upi_transaction_no || ''
}
onMounted(() => get('branch.mine').then(set).catch((e) => (error.value = message(e))))
async function saveNumber() {
	const out = await run('branch.save_payment', { upi_transaction_no: utr.value }, 'Number saved')
	if (out) set(out)
}
</script>
