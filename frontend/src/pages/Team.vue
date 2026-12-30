<template>
	<PhonePage back="/branch" :title="t ? (open ? `${ready} of ${size} players ready` : t.team_name) : 'Team'" :bar="t ? (open ? 'Step 4 of 4: Add your players' : t.status === 'Submitted' ? 'Submitted. The committee is checking the IDs.' : 'Confirmed by the committee') : ''">
		<p v-if="error" class="text-bad">{{ error }}</p>
		<template v-if="t">
			<p v-if="t.status === 'Correction'" class="rounded-lg border-2 border-bad p-4" role="alert"><b class="block text-bad">The committee asks you to correct this</b>{{ t.note }}</p>
			<form v-if="open" class="flex items-end gap-2" @submit.prevent="saveName"><Field v-model="name" class="flex-1" label="Team name" maxlength="40" required /><AppButton type="submit" look="line" :disabled="!name.trim() || name === t.team_name">{{ name === t.team_name ? 'Saved' : 'Save' }}</AppButton></form>
			<div class="grid grid-cols-2 gap-3">
				<component :is="open ? 'router-link' : 'div'" v-for="p in slots" :key="p.no" :to="open ? `/branch/team/${encodeURIComponent(team)}/${p.no}` : undefined" class="grid min-h-[84px] grid-cols-[58px_minmax(0,1fr)] items-center gap-2.5">
					<Jersey :no="p.no" :state="p.state" />
					<span><span class="block break-words font-bold leading-tight">{{ p.name }}</span><span class="text-[14px]" :class="p.state === 'missing' ? 'text-bad' : 'text-muted'">{{ p.note }}</span></span>
				</component>
			</div>
			<AppButton v-if="open" class="mt-auto w-full" :disabled="ready < size" :loading="busy" @click="submit">{{ ready < size ? `Submit opens at ${size} players` : `Submit ${t.team_name}` }}</AppButton>
			<p v-else class="note">To change a player, contact the committee{{ mine.contact ? `: ${mine.contact}` : '' }}.</p>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { confirm, get, message, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import Jersey from '@/components/Jersey.vue'
import PhonePage from '@/components/PhonePage.vue'

const props = defineProps({ team: String })
const MISSING = { photo: 'Photo missing', id_proof: 'ID photo missing', consent: 'Consent missing' }
const mine = ref(null)
const t = ref(null)
const name = ref('')
const error = ref('')
const busy = ref(false)
const size = computed(() => mine.value.players_per_team)
const open = computed(() => ['Draft', 'Correction'].includes(t.value?.status))
const slots = computed(() =>
	Array.from({ length: size.value }, (_, i) => {
		const p = t.value.players.find((x) => x.jersey_no === i + 1)
		if (!p) return { no: i + 1, name: open.value ? 'Add player' : '', note: 'Empty', state: 'empty' }
		return { no: i + 1, name: p.full_name, note: p.missing.length ? MISSING[p.missing[0]] : 'Ready', state: p.missing.length ? 'missing' : 'ready' }
	}),
)
const ready = computed(() => slots.value.filter((s) => s.state === 'ready').length)
onMounted(async () => {
	try {
		mine.value = await get('branch.mine')
		t.value = mine.value.teams.find((x) => x.name === props.team)
		if (!t.value) error.value = 'This team is not in your branch.'
		else name.value = t.value.team_name
	} catch (problem) {
		error.value = message(problem)
	}
})
async function saveName() {
	const out = await run('branch.save_team_name', { team: props.team, team_name: name.value }, 'Name saved')
	if (out) {
		t.value = out
		name.value = out.team_name
	}
}
async function submit() {
	if (!(await confirm({ title: `Submit ${t.value.team_name}?`, message: 'After this, only the committee can change a player.', confirmLabel: 'Submit' }))) return
	busy.value = true
	const out = await run('branch.submit_team', { team: props.team }, 'Team submitted')
	if (out) t.value = out
	busy.value = false
	window.scrollTo(0, 0)
}
</script>
