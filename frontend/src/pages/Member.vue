<template>
	<PhonePage :back="`/team/${token}`" back-label="Back to team" :title="m ? `Number ${m.no}` : 'Add a member'">
		<template v-if="team" #top><p class="mt-1">{{ team.club_name }}{{ team.manager_name ? `, manager ${team.manager_name}` : '' }}</p></template>
		<p v-if="error" class="font-semibold text-bad" role="alert">{{ error }}</p>
		<form v-if="team" class="flex flex-1 flex-col gap-4" @submit.prevent="save">
			<p v-if="m" class="rounded-lg bg-soft p-4">These details are saved. For privacy they are not shown again. Fill in only what you want to change.</p>
			<Field v-model="f.full_name" label="Full name, as on the ID" maxlength="60" required />
			<div class="grid grid-cols-2 gap-3"><Field v-model="f.date_of_birth" label="Date of birth" type="date" :max="today" :required="!m" :help="m && 'Saved'" /><Field v-model="f.mobile" label="Mobile" type="tel" inputmode="numeric" :placeholder="m ? `Ends in ${m.mobile_end}` : '10 digits'" :required="!m" :help="m && 'Saved'" /></div>
			<Field v-model="f.jersey_no" label="Jersey number" :options="numbers" empty="Choose" required />
			<div class="grid grid-cols-2 gap-3"><Field v-model="f.position" label="Position" :options="POSITIONS" empty="Choose" required /><Field v-model="f.jersey_size" label="Jersey size" :options="SIZES" empty="Choose" required /></div>
			<label class="grid grid-cols-[24px_minmax(0,1fr)] gap-3"><input v-model="f.is_captain" type="checkbox" class="mt-0.5 h-6 w-6 rounded border-edge text-main" /><span><b>Captain</b><span v-if="captain" class="note block">{{ captain.full_name }} is captain now. Ticking this changes the captain.</span></span></label>
			<Field v-model="f.id_type" label="ID proof" :options="Object.keys(IDS)" />
			<Field v-model="f.id_number" :label="id[0]" :placeholder="same ? 'Saved' : id[1]" :help="id[2]" :inputmode="f.id_type === 'Aadhaar' ? 'numeric' : 'text'" autocomplete="off" :required="!same" />
			<FileBox label="Member photo" field="photo" :url="!!m?.photo" method="team.upload_file" :params="{ token, no: saved }" :before="keep" @done="set" />
			<FileBox label="ID proof photo" field="id_proof" :url="!!m?.id_proof" method="team.upload_file" :params="{ token, no: saved }" :before="keep" @done="set" />
			<label class="grid grid-cols-[24px_minmax(0,1fr)] gap-3"><input v-model="f.consent" type="checkbox" class="mt-0.5 h-6 w-6 rounded border-edge text-main" /><span>The member agrees to share these details with the match committee, and agrees that the name, number and position are shown on the public pages. For a member under 18, a parent has agreed.</span></label>
			<AppButton type="submit" class="mt-auto w-full" :loading="busy">Save member</AppButton>
			<button v-if="m" type="button" class="min-h-[44px] font-bold text-bad underline" @click="remove">Remove this member</button>
		</form>
	</PhonePage>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'frappe-ui'
import { confirm, get, message, post, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import FileBox from '@/components/FileBox.vue'
import PhonePage from '@/components/PhonePage.vue'

const props = defineProps({ token: String, no: String })
const IDS = {
	Aadhaar: ['Last 4 digits of Aadhaar', '4 digits', 'Upload a masked Aadhaar, with the first 8 digits hidden.'],
	'Voter ID': ['Voter ID number', 'ABC1234567', '3 letters and 7 digits.'],
	'Driving Licence': ['Driving licence number', 'KL1820200001234', '2 letters and 13 digits.'],
	'School or College ID': ['Admission or ID number', 'As on the card', 'The card must show this academic year.'],
}
const POSITIONS = ['Goalkeeper', 'Defender', 'Midfielder', 'Forward']
const SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL']
const router = useRouter()
const f = reactive({ full_name: '', jersey_no: '', date_of_birth: '', mobile: '', position: '', jersey_size: '', is_captain: false, id_type: 'Aadhaar', id_number: '', consent: false })
const team = ref(null)
const error = ref('')
const busy = ref(false)
const today = new Date().toLocaleDateString('en-CA')
const id = computed(() => IDS[f.id_type])
/** The saved number of this member, or 0 for a new one. It changes when a new number is saved. */
const saved = ref(Number(props.no) || 0)
const m = computed(() => team.value?.members.find((x) => x.no === saved.value))
const captain = computed(() => team.value?.members.find((x) => x.is_captain && x.no !== saved.value))
const numbers = computed(() =>
	Array.from({ length: 99 }, (_, i) => {
		const taken = team.value.members.find((x) => x.no === i + 1 && x.no !== saved.value)
		return { value: String(i + 1), label: taken ? `${i + 1}, taken by ${taken.full_name}` : String(i + 1), disabled: !!taken }
	}),
)
const same = computed(() => m.value?.id_type === f.id_type)
const set = (value) => (team.value = value)
onMounted(async () => {
	try {
		set(await get('team.get', { token: props.token }))
		if (m.value) Object.assign(f, { full_name: m.value.full_name, jersey_no: String(m.value.no), position: m.value.position || '', jersey_size: m.value.jersey_size || '', is_captain: m.value.is_captain, id_type: m.value.id_type, consent: m.value.consent })
		watch(() => f.id_type, () => (f.id_number = ''))
	} catch (problem) {
		error.value = message(problem)
	}
})
async function send() {
	const out = await post('team.save_member', { token: props.token, no: saved.value, values: { ...f } })
	saved.value = Number(f.jersey_no)
	set(out)
	// The address follows the number, so loading the page again opens the same member.
	router.replace(`/team/${props.token}/${saved.value}`)
}
/** A file belongs to a saved member, so the details are saved first. */
async function keep() {
	try {
		await send()
		return { no: saved.value }
	} catch (problem) {
		throw new Error(`Fill in the details above first. ${message(problem)}`)
	}
}
async function save() {
	busy.value = true
	error.value = ''
	try {
		await send()
		const lack = m.value.missing.map((k) => ({ position: 'position', jersey_size: 'jersey size', photo: 'photo', id_proof: 'ID proof', consent: 'consent' })[k])
		if (lack.length) toast.success(`Saved. Still missing: ${lack.join(', ')}.`)
		else {
			toast.success('Member ready')
			router.push(`/team/${props.token}`)
		}
	} catch (problem) {
		error.value = message(problem)
		window.scrollTo(0, 0)
	}
	busy.value = false
}
async function remove() {
	if (!(await confirm({ title: `Remove ${m.value.full_name}?`, message: 'The details, photo and ID proof are deleted.', confirmLabel: 'Remove', theme: 'red' }))) return
	if (await run('team.remove_member', { token: props.token, no: saved.value }, 'Member removed')) router.push(`/team/${props.token}`)
}
</script>
