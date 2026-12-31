<template>
	<PhonePage :back="`/team/${token}`" back-label="Back to team" :title="m ? `Number ${m.no}` : 'Add a member'">
		<template v-if="team" #top><p class="mt-1">{{ team.club_name }}{{ team.manager_name ? `, manager ${team.manager_name}` : '' }}</p></template>
		<p v-if="error" class="font-semibold text-bad" role="alert">{{ error }}</p>
		<form v-if="team" class="flex flex-1 flex-col gap-4" @submit.prevent="save">
			<Field v-model="f.full_name" label="Full name, as on the ID" maxlength="60" required />
			<div class="grid grid-cols-2 gap-3"><Field v-model="f.jersey_no" label="Jersey number" :options="numbers" empty="Choose" required /><Field v-model="f.jersey_size" label="Jersey size" :options="SIZES" empty="Choose" required /></div>
			<Field v-model="f.mobile" label="Mobile number (optional)" type="tel" inputmode="numeric" :placeholder="m?.mobile_end ? `Ends in ${m.mobile_end}` : '10 digits'" :help="m?.mobile_end ? 'Saved. Fill it in only to change it.' : undefined" />
			<Field v-model="f.position" label="Position (optional)" :options="POSITIONS" empty="Choose" />
			<label class="grid grid-cols-[24px_minmax(0,1fr)] gap-3"><input v-model="f.is_captain" type="checkbox" class="mt-0.5 h-6 w-6 rounded border-edge text-main" /><span><b>Captain</b><span v-if="captain" class="note block">{{ captain.full_name }} is captain now. Ticking this changes the captain.</span></span></label>
			<FileBox label="Member photo (optional)" field="photo" :url="!!m?.photo" method="team.upload_file" :params="{ token, no: saved }" :before="keep" @done="set" />
			<label class="grid grid-cols-[24px_minmax(0,1fr)] gap-3 rounded-lg bg-soft p-4"><input v-model="f.consent" type="checkbox" required class="mt-0.5 h-6 w-6 rounded border-edge text-main" /><span><b>The member will show the original ID when the committee asks for it.</b><span class="mt-1 block">The member also agrees that the name, number and position are shown on the public pages. For a member under 18, a parent has agreed.</span></span></label>
			<AppButton type="submit" class="mt-auto w-full" :loading="busy">Save member</AppButton>
			<button v-if="m" type="button" class="min-h-[44px] font-bold text-bad underline" @click="remove">Remove this member</button>
		</form>
	</PhonePage>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'frappe-ui'
import { confirm, get, message, post, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import FileBox from '@/components/FileBox.vue'
import PhonePage from '@/components/PhonePage.vue'

const props = defineProps({ token: String, no: String })
const POSITIONS = ['Goalkeeper', 'Defender', 'Midfielder', 'Forward']
const SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL']
const router = useRouter()
const f = reactive({ full_name: '', jersey_no: '', mobile: '', position: '', jersey_size: '', is_captain: false, consent: false })
const team = ref(null)
const error = ref('')
const busy = ref(false)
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
const set = (value) => (team.value = value)
onMounted(async () => {
	try {
		set(await get('team.get', { token: props.token }))
		if (m.value) Object.assign(f, { full_name: m.value.full_name, jersey_no: String(m.value.no), position: m.value.position || '', jersey_size: m.value.jersey_size || '', is_captain: m.value.is_captain, consent: m.value.consent })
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
		const lack = m.value.missing.map((k) => ({ jersey_size: 'jersey size', consent: 'the tick about the original ID' })[k])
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
	if (!(await confirm({ title: `Remove ${m.value.full_name}?`, message: 'The details and the photo are deleted.', confirmLabel: 'Remove', theme: 'red' }))) return
	if (await run('team.remove_member', { token: props.token, no: saved.value }, 'Member removed')) router.push(`/team/${props.token}`)
}
</script>
