<template>
	<p v-if="error" class="text-bad">{{ error }}</p>
	<template v-if="data">
		<h1 class="mb-4">{{ waiting ? `${waiting} ${waiting === 1 ? 'team' : 'teams'} to check` : 'No teams waiting' }}</h1>
		<p v-if="data.draw_confirmed" class="mb-4 rounded-lg bg-soft p-4">The draw is confirmed, so teams cannot be sent back now.</p>
		<p v-if="data.old_ids" class="mb-4 rounded-lg border-2 border-line p-4">{{ data.old_ids }} {{ data.old_ids === 1 ? 'member has' : 'members have' }} a date of birth or ID proof saved from the earlier form. They are not needed any more. <button type="button" class="link min-h-[44px] !text-bad" @click="wipe">Delete them</button></p>
		<p v-if="!data.teams.length" class="text-muted">Teams come here after a unit is approved.</p>
		<details v-for="t in sorted" :key="t.name" class="border-b border-line" :open="t.status === 'Submitted'">
			<summary class="flex min-h-[60px] cursor-pointer flex-wrap items-center gap-x-4 py-2"><ClubLogo :src="t.club_logo" :size="44" /><span class="text-[20px] font-bold">{{ t.team_name }}</span><span class="text-muted">{{ t.unit }}, {{ t.players.length }} of {{ data.players_per_team }} members</span><span class="ml-auto font-bold" :class="t.status === 'Correction' ? 'text-bad' : 'text-main'">{{ { Draft: 'Not submitted', Submitted: 'To check', Correction: 'Correction', Confirmed: 'Confirmed' }[t.status] }}</span></summary>
			<div class="pb-6">
				<p v-if="!t.manager_name" class="mb-2 text-muted">No team manager</p>
				<p v-else class="mb-2">Manager {{ t.manager_name }}, <a class="textlink" :href="`tel:${t.manager_mobile}`">{{ t.manager_mobile }}</a>, <a class="textlink break-all" :href="`mailto:${t.manager_email}`">{{ t.manager_email }}</a></p>
				<p class="mb-2"><router-link :to="`/team/${t.link_token}`" class="link">Open the team page</router-link></p>
				<p v-if="sizes(t)" class="mb-2">Jersey sizes: <b>{{ sizes(t) }}</b></p>
				<div class="relative overflow-x-auto"><table class="data min-w-[760px]"><thead><tr><th>No.</th><th>Member</th><th>Position</th><th>Size</th><th>Mobile</th><th>Will show ID</th><th>Photo</th></tr></thead><tbody><tr v-for="p in t.players" :key="p.name"><td class="font-extrabold text-main">{{ p.jersey_no }}</td><th scope="row" class="font-bold">{{ p.full_name }}<span v-if="p.is_captain" class="block text-[14px] text-main">Captain</span><span v-if="p.same_name.length" class="block text-[14px] font-semibold text-bad">Same name in {{ p.same_name.join(', ') }}</span></th><td>{{ p.position || 'Not given' }}</td><td>{{ p.jersey_size || 'Not given' }}</td><td>{{ p.mobile || 'Not given' }}</td><td>{{ p.consent ? 'Yes' : 'Not ticked' }}</td><td><a v-if="p.photo" :href="p.photo" target="_blank" rel="noopener" class="link">Open</a><template v-else>Not given</template></td></tr></tbody></table></div>
				<div v-if="['Submitted', 'Confirmed'].includes(t.status) && !data.draw_confirmed" class="mt-4 flex max-w-[640px] flex-col gap-3">
					<Field v-model="notes[t.name]" type="textarea" label="Note emailed to the unit and the manager, if something is wrong" />
					<div class="flex flex-wrap gap-3"><AppButton v-if="t.status === 'Submitted'" :loading="busy" @click="review(t, 'Confirmed')">Confirm team</AppButton><AppButton look="bad" :disabled="!notes[t.name]?.trim()" :loading="busy" @click="review(t, 'Correction')">Send back for correction</AppButton></div>
				</div>
			</div>
		</details>
	</template>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { confirm, get, message, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import ClubLogo from '@/components/ClubLogo.vue'
import Field from '@/components/Field.vue'

const data = ref(null)
const error = ref('')
const busy = ref(false)
const notes = reactive({})
const ORDER = ['Submitted', 'Correction', 'Draft', 'Confirmed']
const SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL']
/** How many of each size to order, such as "M 4, L 6". */
const sizes = (t) => SIZES.map((s) => [s, t.players.filter((p) => p.jersey_size === s).length]).filter(([, n]) => n).map(([s, n]) => `${s} ${n}`).join(', ')
const waiting = computed(() => data.value.teams.filter((t) => t.status === 'Submitted').length)
const sorted = computed(() => [...data.value.teams].sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status)))
onMounted(() => get('committee.teams').then((d) => (data.value = d)).catch((e) => (error.value = message(e))))
async function wipe() {
	if (!(await confirm({ title: 'Delete the old ID details?', message: 'The dates of birth, ID numbers and ID files of this season are deleted. The members stay. This cannot be undone.', confirmLabel: 'Delete', theme: 'red' }))) return
	const out = await run('committee.delete_old_ids', {}, 'Old ID details deleted')
	if (out) data.value = out
}
async function review(t, status) {
	busy.value = true
	const out = await run('committee.review_team', { name: t.name, status, note: notes[t.name] || null }, status === 'Confirmed' ? `${t.team_name} confirmed` : 'Sent back')
	if (out) {
		data.value = out
		notes[t.name] = ''
	}
	busy.value = false
}
</script>
