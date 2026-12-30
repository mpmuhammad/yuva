<template>
	<PhonePage title="Sign in">
		<template v-if="key && !error">
			<p class="text-[18px]">Tap to open your page.</p>
			<AppButton class="w-full" :loading="busy" @click="open">Sign in</AppButton>
		</template>
		<template v-else-if="sent"><p class="text-[18px]">If this email is registered, a sign-in link is on its way. It works once, for 24 hours.</p></template>
		<form v-else class="flex flex-col gap-4" @submit.prevent="send">
			<p v-if="error" class="font-semibold text-bad" role="alert">{{ error }}</p>
			<Field v-model="email" label="Email" type="email" autocomplete="email" help="Units and scorers: use the email that the committee has. We send you a link, so you do not need a password." required />
			<AppButton type="submit" class="w-full" :loading="busy">Email me a link</AppButton>
		</form>
		<p class="mt-auto">Committee member? <a class="link" href="/login?redirect-to=/league/committee">Sign in with your password</a></p>
	</PhonePage>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { message, post } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import PhonePage from '@/components/PhonePage.vue'

const key = useRoute().query.key
const email = ref('')
const error = ref('')
const busy = ref(false)
const sent = ref(false)
async function attempt(work) {
	busy.value = true
	error.value = ''
	try {
		await work()
	} catch (problem) {
		error.value = message(problem)
	}
	busy.value = false
}
const open = () => attempt(async () => window.location.replace((await post('auth.use_link', { key })).to))
const send = () => attempt(async () => (await post('auth.send_link', { email: email.value }), (sent.value = true)))
</script>
