<template>
	<p v-if="error" class="text-bad">{{ error }}</p>
	<template v-if="rows">
		<div class="mb-4 flex flex-wrap items-center justify-between gap-3"><h1>Units</h1><AppButton v-if="!f" @click="edit()">Add a unit</AppButton></div>
		<form v-if="f" ref="form" class="mb-7 rounded-lg bg-soft p-5" @submit.prevent="save">
			<h2 class="mb-3">{{ f.name ? f.unit_name : 'New unit' }}</h2>
			<div class="grid grid-cols-[repeat(auto-fit,minmax(210px,1fr))] gap-4"><Field v-if="!f.name" v-model="f.unit_name" label="Unit name" required /><template v-if="f.user"><Field v-model="f.secretary_name" label="Contact person" maxlength="60" required /><Field v-model="f.email" label="Login email" type="email" required /><Field v-model="f.mobile" label="Mobile number" type="tel" inputmode="numeric" placeholder="10 digits" required /></template></div>
			<label v-if="f.name" class="mt-4 flex min-h-[44px] items-center gap-3"><input v-model="f.enabled" type="checkbox" :true-value="1" :false-value="0" class="h-5 w-5 rounded text-main" />This unit can register and sign in</label>
			<p class="note mt-3">{{ f.user ? 'With a new email, the unit signs in with that email. We send it the username and a password.' : 'The unit fills in the open form without a login. When you approve it, the login is made from the contact person\'s email.' }}</p>
			<div class="mt-4 flex flex-wrap gap-3"><AppButton type="submit" :loading="busy">Save unit</AppButton><AppButton look="line" @click="f = null">Cancel</AppButton></div>
		</form>
		<p v-if="!rows.length" class="text-muted">No units yet. The form shows only the units that you add here.</p>
		<section v-if="rows.length && !f" class="mb-7 flex flex-wrap items-center gap-6 rounded-lg bg-soft p-5"><div class="min-w-0 flex-[1_1_300px]"><h2>Registration form</h2><p class="mt-1">Send this link to the units. They need no login to show interest.</p><p class="mt-2 break-all font-semibold">{{ link }}</p></div><TeamLink class="flex-[0_1_280px]" :link="link" :name="app.season?.competition_name || 'Registration'" use="register your unit" /></section>
		<div v-if="rows.length" class="relative overflow-x-auto"><table class="data min-w-[860px]"><thead><tr><th>Unit</th><th>Contact person</th><th>Email and mobile</th><th>This season</th><th><span class="sr-only">Actions</span></th></tr></thead><tbody>
			<tr v-for="u in rows" :key="u.name" :class="!u.enabled && 'text-muted'"><th scope="row" class="font-bold">{{ u.unit_name }}</th><td>{{ u.secretary_name }}</td><td><span v-if="u.email" class="break-all">{{ u.email }}</span><span v-else class="text-muted">From the form</span><br />{{ u.mobile }}</td><td>{{ !u.enabled ? 'Turned off' : { Interest: 'Interested', Checking: 'To check', Correction: 'Correction', Approved: 'Approved' }[u.registration] || 'Not yet' }}</td><td class="whitespace-nowrap text-right"><button v-if="u.user && u.enabled" class="link min-h-[44px]" @click="invite(u)">Send login email</button><button class="link ml-5 min-h-[44px]" :aria-label="`Edit ${u.unit_name}`" @click="edit(u)">Edit</button></td></tr>
		</tbody></table></div>
	</template>
</template>

<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { app, get, HOME, message, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import TeamLink from '@/components/TeamLink.vue'

const rows = ref(null)
const error = ref('')
const busy = ref(false)
const f = ref(null)
const form = ref(null)
const link = `${window.location.origin}${HOME}/register`
onMounted(() => get('committee.units').then((x) => (rows.value = x)).catch((e) => (error.value = message(e))))
async function edit(u) {
	f.value = u ? { name: u.name, user: u.user, unit_name: u.unit_name, secretary_name: u.secretary_name || '', email: u.email || '', mobile: u.mobile || '', enabled: u.enabled } : { name: null, unit_name: '', secretary_name: '', email: '', mobile: '', enabled: 1 }
	await nextTick()
	form.value?.scrollIntoView({ block: 'nearest' })
}
async function save() {
	busy.value = true
	const out = await run('committee.save_unit', { ...f.value, user: undefined }, 'Unit saved')
	if (out) {
		rows.value = out
		f.value = null
	}
	busy.value = false
}
const invite = (u) => run('committee.invite_unit', { name: u.name }, `Login email sent to ${u.email}`)
</script>
