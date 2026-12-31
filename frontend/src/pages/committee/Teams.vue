<template>
	<p v-if="error" class="text-bad">{{ error }}</p>
	<template v-if="data">
		<h1 class="mb-4">{{ waiting ? `${waiting} ${waiting === 1 ? 'team' : 'teams'} to check` : 'No teams waiting' }}</h1>
		<p v-if="data.draw_confirmed" class="mb-4 rounded-lg bg-soft p-4">The draw is confirmed, so teams cannot be sent back now.</p>
		<p v-if="!data.teams.length" class="text-muted">Teams come here after a unit is approved.</p>
		<details v-for="t in sorted" :key="t.name" class="border-b border-line" :open="t.status === 'Submitted'">
			<summary class="flex min-h-[60px] cursor-pointer flex-wrap items-center gap-x-4 py-2"><ClubLogo :src="t.club_logo" :size="44" /><span class="text-[20px] font-bold">{{ t.team_name }}</span><span class="text-muted">{{ t.unit }}, {{ t.players.length }} of {{ data.players_per_team }} members</span><span class="ml-auto font-bold" :class="t.status === 'Correction' ? 'text-bad' : 'text-main'">{{ { Draft: 'Not submitted', Submitted: 'To check', Correction: 'Correction', Confirmed: 'Confirmed' }[t.status] }}</span></summary>
			<div class="pb-6">
				<p v-if="!t.manager_name" class="mb-2 text-muted">No team manager</p>
				<p v-else class="mb-2">Manager {{ t.manager_name }}, <a class="link" :href="`tel:${t.manager_mobile}`">{{ t.manager_mobile }}</a>, <a class="link break-all" :href="`mailto:${t.manager_email}`">{{ t.manager_email }}</a></p>
				<p class="mb-2"><router-link :to="`/team/${t.link_token}`" class="link">Open the team page</router-link></p>
				<p v-if="sizes(t)" class="mb-2">Jersey sizes: <b>{{ sizes(t) }}</b></p>
				<div class="relative overflow-x-auto"><table class="data min-w-[980px]"><thead><tr><th>No.</th><th>Member</th><th>Position</th><th>Size</th><th>Date of birth</th><th>Mobile</th><th>ID</th><th>Files</th></tr></thead><tbody><tr v-for="p in t.players" :key="p.name"><td class="font-extrabold text-main">{{ p.jersey_no }}</td><th scope="row" class="font-bold">{{ p.full_name }}<span v-if="p.is_captain" class="block text-[14px] text-main">Captain</span></th><td>{{ p.position || 'Not given' }}</td><td>{{ p.jersey_size || 'Not given' }}</td><td>{{ day(p.date_of_birth) }}</td><td>{{ p.mobile }}</td><td>{{ p.id_type }}<br />{{ p.id_type === 'Aadhaar' ? `ending ${p.id_number}` : p.id_number }}</td><td><a v-if="p.photo" :href="p.photo" target="_blank" rel="noopener" class="link">Photo</a> <a v-if="p.id_proof" :href="p.id_proof" target="_blank" rel="noopener" class="link ml-3">ID proof</a></td></tr></tbody></table></div>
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
import { day, get, message, run } from '@/api'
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
