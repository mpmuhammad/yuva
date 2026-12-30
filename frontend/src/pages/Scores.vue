<template>
	<PhonePage title="Update scores">
		<template v-if="error"><p class="text-bad">{{ error }}</p><p>You are signed in as {{ app.me.user }}.</p></template>
		<template v-if="data">
			<p v-if="!data.length" class="text-muted">No matches are given to you yet.</p>
			<div v-for="[label, rows] in parts" :key="label"><h2>{{ label }}</h2><MatchRow v-for="m in rows" :key="m.name" :match="m" :to="`/score/${m.name}`" stage /></div>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed } from 'vue'
import { app, get, isLive } from '@/api'
import { usePoll } from '@/poll'
import MatchRow from '@/components/MatchRow.vue'
import PhonePage from '@/components/PhonePage.vue'

const { data, error } = usePoll(() => get('scorer.matches'), 20)
const parts = computed(() =>
	[
		['Live now', data.value.filter(isLive)],
		['Next', data.value.filter((m) => m.state === 'Not started')],
		['Finished', data.value.filter((m) => m.state === 'Full time')],
	].filter(([, rows]) => rows.length),
)
</script>
