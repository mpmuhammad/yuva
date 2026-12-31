<template>
	<PhonePage :back="app.me.unit ? '/unit' : ''" back-label="Back to unit page" :title="t ? (open ? `${ready} of ${t.size} members ready` : t.club_name) : 'Team members'" :bar="bar">
		<template v-if="t" #top><p class="mt-2">{{ open ? `${t.club_name}, ${t.unit}` : t.unit }}</p><p v-if="t.manager_name">Manager: <b>{{ t.manager_name }}</b></p></template>
		<p v-if="error" class="text-[18px]">{{ error }}</p>
		<template v-if="t">
			<p v-if="t.status === 'Correction'" class="rounded-lg border-2 border-bad p-4" role="alert"><b class="block text-bad">The committee asks you to correct this</b>{{ t.note }}</p>
			<p v-if="open">Tap a jersey to add a member and choose the jersey number. You need the ID, a photo of it, and a photo of the member. Mark one member as captain.</p>
			<div v-if="open || t.club_logo" class="flex items-center gap-3"><ClubLogo :src="t.club_logo" :size="76" class="border border-line" /><FileBox v-if="open" class="min-w-0 flex-1" label="Club logo" field="club_logo" :url="t.club_logo" method="team.upload_logo" :params="{ token }" @done="(x) => (t = x)" /></div>
			<p v-if="open" class="note -mt-3">The logo is shown on the live pages. You can leave it out.</p>
			<div class="grid grid-cols-2 gap-3">
				<component :is="open ? 'router-link' : 'div'" v-for="m in slots" :key="m.key" :to="open ? `/team/${token}/${m.key > 0 ? m.key : 'new'}` : undefined" class="grid min-h-[84px] grid-cols-[58px_minmax(0,1fr)] items-center gap-2.5">
					<Jersey :no="m.no" :state="m.state" />
					<span><span class="block break-words font-bold leading-tight">{{ m.name }}<template v-if="m.captain"><abbr title="Captain" class="ml-1 whitespace-nowrap text-main no-underline">(C)</abbr></template></span><span class="text-[14px]" :class="m.state === 'missing' ? 'text-bad' : 'text-muted'">{{ m.note }}</span></span>
				</component>
			</div>
			<p v-if="open && t.last_date" class="note">Finish before the end of {{ day(t.last_date) }}.</p>
			<AppButton v-if="t.can_submit" class="mt-auto w-full" :disabled="ready < t.size || !captain" :loading="busy" @click="submit">{{ ready < t.size ? `Submit opens at ${t.size} members` : !captain ? 'Mark a captain to submit' : `Submit ${t.club_name}` }}</AppButton>
			<p v-else-if="!open" class="note">To change a member, contact the committee{{ t.contact ? `: ${t.contact}` : '' }}.</p>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { app, confirm, day, get, message, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import ClubLogo from '@/components/ClubLogo.vue'
import FileBox from '@/components/FileBox.vue'
import Jersey from '@/components/Jersey.vue'
import PhonePage from '@/components/PhonePage.vue'

const props = defineProps({ token: String })
const MISSING = { position: 'Position missing', jersey_size: 'Size missing', photo: 'Photo missing', id_proof: 'ID photo missing', consent: 'Consent missing' }
const t = ref(null)
const error = ref('')
const busy = ref(false)
const open = computed(() => t.value?.can_edit)
const bar = computed(() => {
	if (!t.value) return ''
	if (t.value.can_submit) return 'Add the team members'
	if (['Draft', 'Correction'].includes(t.value.status)) return 'Registration is closed'
	return t.value.status === 'Submitted' ? 'Submitted. The committee is checking the IDs.' : `Confirmed by the committee${t.value.group ? `, Group ${t.value.group}` : ''}`
})
/** The members by jersey number, then an empty jersey for each member still to add. */
const slots = computed(() => [
	...t.value.members.map((m) => ({ key: m.no, no: m.no, name: m.full_name, note: m.missing.length ? MISSING[m.missing[0]] : `${m.position}, ${m.jersey_size}`, captain: m.is_captain, state: m.missing.length ? 'missing' : 'ready' })),
	...Array.from({ length: Math.max(0, t.value.size - t.value.members.length) }, (_, i) => ({ key: -1 - i, no: open.value ? '+' : '', name: open.value ? 'Add member' : '', note: 'Empty', state: 'empty' })),
])
const ready = computed(() => slots.value.filter((s) => s.state === 'ready').length)
const captain = computed(() => t.value.members.some((m) => m.is_captain))
onMounted(() => get('team.get', { token: props.token }).then((x) => (t.value = x)).catch((e) => (error.value = message(e))))
async function submit() {
	if (!(await confirm({ title: `Submit ${t.value.club_name}?`, message: 'After this, only the committee can change a member.', confirmLabel: 'Submit' }))) return
	busy.value = true
	const out = await run('team.submit', { token: props.token }, 'Team submitted')
	if (out) t.value = out
	busy.value = false
	window.scrollTo(0, 0)
}
</script>
