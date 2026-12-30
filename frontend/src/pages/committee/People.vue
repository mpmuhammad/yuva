<template>
	<p v-if="error" class="text-bad">{{ error }}</p>
	<template v-if="d">
		<h1 class="mb-4">People and roles</h1>
		<h2>Scorers</h2>
		<p v-if="!d.scorers.length" class="py-3 text-muted">No scorers yet. The committee can always update scores.</p>
		<div v-for="s in d.scorers" :key="s.name" class="flex flex-wrap items-end gap-4 border-b border-line py-4">
			<div class="min-w-0 flex-[1_1_200px]"><div class="text-[18px] font-bold">{{ s.full_name }}</div><div class="break-all text-muted">{{ s.email }}</div></div>
			<Field v-model="s.scope" class="flex-[1_1_180px]" label="Can update" :options="['All matches', 'One ground', 'Chosen matches']" @change="save(s)" />
			<Field v-if="s.scope === 'One ground'" v-model="s.ground" class="flex-[1_1_180px]" label="Ground" empty="Choose" :options="d.grounds" @change="save(s)" />
			<button class="link min-h-[48px] !text-bad" @click="remove(s)">Remove</button>
			<fieldset v-if="s.scope === 'Chosen matches'" class="w-full"><legend class="mb-1 font-semibold">Matches</legend><p v-if="!d.matches.length" class="text-muted">Matches come here after the draw.</p><div class="grid gap-x-5 sm:grid-cols-2 lg:grid-cols-3"><label v-for="m in d.matches" :key="m.name" class="flex min-h-[44px] items-center gap-3"><input v-model="s.matches" type="checkbox" :value="m.name" class="h-5 w-5 rounded text-main" @change="save(s)" />{{ m.match_no }}. {{ m.name_a }} v {{ m.name_b }}</label></div></fieldset>
		</div>
		<form class="mt-6 rounded-lg bg-soft p-5" @submit.prevent="add"><h2 class="mb-3">Add a scorer</h2><div class="flex flex-wrap items-end gap-4"><Field v-model="f.full_name" class="flex-[1_1_200px]" label="Name" required /><Field v-model="f.email" class="flex-[1_1_240px]" label="Email" type="email" required /><AppButton type="submit" :loading="busy">Add and send sign-in link</AppButton></div></form>
		<h2 class="mt-8">Committee</h2>
		<div v-for="c in d.committee" :key="c.name" class="border-b border-line py-3"><b>{{ c.full_name }}</b> <span class="break-all text-muted">{{ c.name }}</span></div>
		<p class="note mt-3">To add a committee member, a System Manager opens the user in Desk and gives the role Match Committee.</p>
	</template>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { confirm, get, message, run } from '@/api'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'

const d = ref(null)
const error = ref('')
const busy = ref(false)
const f = reactive({ full_name: '', email: '' })
onMounted(() => get('committee.people').then((x) => (d.value = x)).catch((e) => (error.value = message(e))))
async function save(s) {
	if (s.scope === 'One ground' && !s.ground) return
	const out = await run('committee.save_scorer', { name: s.name, scope: s.scope, ground: s.ground || null, matches: s.matches }, 'Saved')
	if (out) d.value = out
}
async function add() {
	busy.value = true
	const out = await run('committee.add_scorer', { ...f }, 'Scorer added')
	if (out) {
		d.value = out
		Object.assign(f, { full_name: '', email: '' })
	}
	busy.value = false
}
async function remove(s) {
	if (!(await confirm({ title: `Remove ${s.full_name}?`, message: 'This person cannot update scores any more. Scores already entered stay.', confirmLabel: 'Remove', theme: 'red' }))) return
	const out = await run('committee.remove_scorer', { name: s.name })
	if (out) d.value = out
}
</script>
