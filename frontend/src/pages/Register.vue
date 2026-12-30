<template>
	<PhonePage :title="sent ? 'Check your email' : 'Register your branch'" :bar="sent ? '' : 'Step 1 of 4: Tell us your branch is interested'">
		<template v-if="sent">
			<p class="text-[18px]">We received your interest. A sign-in link is on its way to <b>{{ sent }}</b>.</p>
			<p>Open the link to pay the fee and send the affidavit. If it does not arrive in a few minutes, look in the spam folder or ask for a new link.</p>
			<router-link to="/sign-in" class="link">Send a new link</router-link>
		</template>
		<p v-else-if="!app.season || app.season.registration !== 'open'" class="text-[18px]">{{ app.season?.registration === 'closed' ? 'Registration is closed.' : `Registration has not opened yet. ${app.season?.registration_opens ? `It opens on ${day(app.season.registration_opens)}.` : ''}` }}</p>
		<form v-else class="flex flex-1 flex-col gap-4" @submit.prevent="save">
			<Field v-model="f.branch" label="Branch" empty="Select your branch" :options="options" required />
			<Field v-model="f.secretary_name" label="Branch secretary's name" maxlength="60" autocomplete="name" required />
			<Field v-model="f.mobile" label="Mobile number" type="tel" inputmode="numeric" placeholder="10 digits" autocomplete="tel-national" required />
			<Field v-model="f.email" label="Email" type="email" autocomplete="email" help="Updates and your sign-in link come to this email." required />
			<fieldset>
				<legend class="mb-1.5 font-semibold">How many teams?</legend>
				<div class="grid grid-cols-2 gap-2.5"><button v-for="n in app.season.max_teams_per_branch" :key="n" type="button" class="min-h-[60px] rounded-lg border-2 text-[21px] font-bold" :class="f.team_count === n ? 'border-main bg-main text-white' : 'border-edge'" :aria-pressed="f.team_count === n" @click="f.team_count = n">{{ n }} {{ n === 1 ? 'team' : 'teams' }}</button></div>
				<p class="note mt-1.5">A branch can enter {{ app.season.max_teams_per_branch }} at most.</p>
			</fieldset>
			<div v-if="app.season.fee_per_team" class="flex items-baseline justify-between border-t border-line pt-3"><span>Fee to pay next</span><span class="text-[20px] font-bold">{{ rupees(app.season.fee_per_team * f.team_count) }}</span></div>
			<p v-if="error" class="font-semibold text-bad" role="alert">{{ error }}</p>
			<AppButton type="submit" class="mt-auto w-full" :loading="busy">Register interest</AppButton>
			<p class="note">Already registered? <router-link to="/sign-in" class="link">Sign in</router-link></p>
		</form>
	</PhonePage>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { app, day, get, message, post, rupees } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import PhonePage from '@/components/PhonePage.vue'

const f = reactive({ branch: '', secretary_name: '', mobile: '', email: '', team_count: 1 })
const branches = ref([])
const error = ref('')
const busy = ref(false)
const sent = ref('')
const options = computed(() => branches.value.map((b) => ({ value: b.name, label: b.taken ? `${b.name} (registered)` : b.name, disabled: b.taken })))
onMounted(async () => {
	if (app.season) branches.value = await get('branch.branches').catch(() => [])
})
async function save() {
	busy.value = true
	error.value = ''
	try {
		sent.value = (await post('branch.register', { ...f })).email
		window.scrollTo(0, 0)
	} catch (problem) {
		error.value = message(problem)
	}
	busy.value = false
}
</script>
