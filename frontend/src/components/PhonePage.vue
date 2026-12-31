<template>
	<div class="mx-auto flex min-h-screen max-w-[560px] flex-col bg-white sm:shadow-[0_0_0_1px_#e4dae3]">
		<header class="flex items-center justify-between gap-3 px-5 py-2">
			<router-link to="/" aria-label="Home"><img :src="logo" alt="Yuva Thiruvallur" class="h-14 w-auto max-w-[140px] object-contain" /></router-link>
			<div v-if="app.season" class="text-right leading-tight">
				<div class="wide text-[21px]">{{ app.season.competition_name }}</div>
				<div class="font-semibold text-main">Season {{ app.season.season_number }}</div>
			</div>
		</header>
		<div v-if="title || $slots.top" class="bg-mist px-5 pb-5 pt-2">
			<router-link v-if="back" :to="back" class="link mb-3">{{ backLabel }}</router-link>
			<h1 v-if="title" class="text-main" :class="!back && 'pt-3'">{{ title }}</h1>
			<slot name="top" />
		</div>
		<div v-if="bar" class="bg-glow px-5 py-2.5 text-[15px] font-semibold" role="status">{{ bar }}</div>
		<main class="flex flex-1 flex-col gap-5 px-5 py-5"><slot /></main>
		<footer class="flex flex-wrap gap-2 border-t border-line px-5 py-4 text-[15px]">
			<router-link to="/" class="link">Home</router-link>
			<router-link to="/live" class="link">Live scores</router-link>
			<router-link v-if="app.season?.show_table" to="/table" class="link">Points table</router-link>
			<router-link v-if="app.me.unit" to="/unit" class="link">My unit</router-link>
			<router-link v-if="app.me.scorer" to="/score" class="link">Update scores</router-link>
			<router-link v-if="app.me.committee" to="/committee" class="link">Committee</router-link>
			<router-link v-if="!app.me.user" to="/start" class="link">Sign in</router-link>
			<template v-else><a href="/update-password" class="link">Change password</a><button class="link" @click="signOut">Sign out</button></template>
		</footer>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { app, signOut } from '@/api'

defineProps({ title: String, bar: String, back: String, backLabel: { type: String, default: 'Back' } })
const logo = computed(() => app.season?.logo || '/assets/yuva/images/logo.svg')
</script>
