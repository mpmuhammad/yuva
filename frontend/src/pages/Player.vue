<template>
	<PhonePage :back="back" back-label="Back to team" :title="`Player ${no}${size ? ` of ${size}` : ''}`">
		<p v-if="error" class="font-semibold text-bad" role="alert">{{ error }}</p>
		<form v-if="loaded" class="flex flex-1 flex-col gap-4" @submit.prevent="save">
			<Field v-model="f.full_name" label="Full name, as on the ID" maxlength="60" required />
			<div class="grid grid-cols-2 gap-3"><Field v-model="f.date_of_birth" label="Date of birth" type="date" :max="today" required /><Field v-model="f.mobile" label="Mobile" type="tel" inputmode="numeric" placeholder="10 digits" required /></div>
			<Field v-model="f.id_type" label="ID proof" :options="Object.keys(IDS)" />
			<Field v-model="f.id_number" :label="id[0]" :placeholder="id[1]" :help="id[2]" :inputmode="f.id_type === 'Aadhaar' ? 'numeric' : 'text'" autocomplete="off" required />
			<FileBox label="Player photo" field="photo" :url="p?.photo" method="branch.upload_player_file" :before="keep" @done="done" />
			<FileBox label="ID proof photo" field="id_proof" :url="p?.id_proof" method="branch.upload_player_file" :before="keep" @done="done" />
			<label class="grid grid-cols-[24px_minmax(0,1fr)] gap-3"><input v-model="f.consent" type="checkbox" class="mt-0.5 h-6 w-6 rounded border-edge text-main" /><span>The player agrees to share these details with the match committee, and agrees that the name and player number are shown on the public pages. For a player under 18, a parent has agreed.</span></label>
			<AppButton type="submit" class="mt-auto w-full" :loading="busy">Save player</AppButton>
			<button v-if="p" type="button" class="min-h-[44px] font-bold text-bad underline" @click="remove">Remove this player</button>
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

const props = defineProps({ team: String, no: String })
const IDS = {
	Aadhaar: ['Last 4 digits of Aadhaar', '4 digits', 'Upload a masked Aadhaar, with the first 8 digits hidden.'],
	'Voter ID': ['Voter ID number', 'ABC1234567', '3 letters and 7 digits.'],
	'Driving Licence': ['Driving licence number', 'KL1820200001234', '2 letters and 13 digits.'],
	'School or College ID': ['Admission or ID number', 'As on the card', 'The card must show this academic year.'],
}
const router = useRouter()
const back = computed(() => `/branch/team/${encodeURIComponent(props.team)}`)
const f = reactive({ full_name: '', date_of_birth: '', mobile: '', id_type: 'Aadhaar', id_number: '', consent: false })
const p = ref(null)
const size = ref(0)
const loaded = ref(false)
const error = ref('')
const busy = ref(false)
const today = new Date().toLocaleDateString('en-CA')
const id = computed(() => IDS[f.id_type])
function show(player, fill) {
	p.value = player || null
	if (player && fill) for (const k of Object.keys(f)) f[k] = k === 'consent' ? Boolean(player[k]) : player[k] || ''
}
onMounted(async () => {
	try {
		const mine = await get('branch.mine')
		size.value = mine.players_per_team
		show(mine.teams.find((t) => t.name === props.team)?.players.find((x) => x.jersey_no === Number(props.no)), true)
		watch(() => f.id_type, () => (f.id_number = ''))
		loaded.value = true
	} catch (problem) {
		error.value = message(problem)
	}
})
const mineIn = (team) => team.players.find((x) => x.jersey_no === Number(props.no))
const send = async () => mineIn(await post('branch.save_player', { team: props.team, jersey_no: Number(props.no), values: { ...f } }))
/** A file belongs to a saved player, so the details are saved first. */
async function keep() {
	try {
		show(await send())
		return { player: p.value.name }
	} catch (problem) {
		throw new Error(`Fill in the details above first. ${message(problem)}`)
	}
}
const done = (team) => show(mineIn(team))
async function save() {
	busy.value = true
	error.value = ''
	try {
		show(await send())
		const lack = p.value.missing.map((k) => ({ photo: 'photo', id_proof: 'ID proof', consent: 'consent' })[k])
		if (lack.length) toast.success(`Saved. Still missing: ${lack.join(', ')}.`)
		else {
			toast.success('Player ready')
			router.push(back.value)
		}
	} catch (problem) {
		error.value = message(problem)
		window.scrollTo(0, 0)
	}
	busy.value = false
}
async function remove() {
	if (!(await confirm({ title: `Remove ${p.value.full_name}?`, message: 'The details, photo and ID proof are deleted.', confirmLabel: 'Remove', theme: 'red' }))) return
	if (await run('branch.remove_player', { player: p.value.name }, 'Player removed')) router.push(back.value)
}
</script>
