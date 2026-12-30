<template>
	<div class="min-h-screen bg-white">
		<header class="flex flex-wrap items-center gap-x-6 gap-y-3 bg-mist px-4 py-3 sm:px-8">
			<router-link to="/" class="rounded-lg bg-white px-2 py-1"><img :src="app.season?.logo || '/assets/yuva/images/logo.png'" alt="Yuva Thiruvallur, live scores" class="h-12 w-auto max-w-[120px] object-contain" /></router-link>
			<div><div class="font-semibold">Match committee</div><div v-if="app.season" class="wide text-[24px] text-main">{{ app.season.competition_name }}, Season {{ app.season.season_number }}</div></div>
			<button v-if="app.me.user" class="ml-auto min-h-[44px] font-semibold text-main underline" @click="signOut">Sign out</button>
		</header>
		<template v-if="app.me.committee">
			<nav class="flex gap-1 overflow-x-auto bg-glow px-2 sm:px-6" aria-label="Committee">
				<router-link v-for="[to, label] in LINKS" :key="to" :to="to" class="flex min-h-[48px] flex-none items-center px-3 font-bold" exact-active-class="bg-main text-white">{{ label }}</router-link>
			</nav>
			<main class="mx-auto max-w-[1280px] px-4 py-6 sm:px-8"><router-view v-if="app.season || $route.path.endsWith('settings')" /><p v-else>No season yet. <router-link to="/committee/settings" class="link">Make the first season</router-link></p></main>
		</template>
		<main v-else class="px-4 py-8 sm:px-8"><p class="text-[18px]">{{ app.me.user ? 'This page is for the match committee.' : 'Sign in to open the committee page.' }}</p><a v-if="!app.me.user" class="link" href="/login?redirect-to=/league/committee">Sign in with your password</a></main>
	</div>
</template>

<script setup>
import { app, signOut } from '@/api'

const LINKS = [['/committee', 'Fee and affidavit'], ['/committee/units', 'Units'], ['/committee/teams', 'Member IDs'], ['/committee/draw', 'Groups and matches'], ['/score', 'Scores'], ['/committee/people', 'People'], ['/committee/settings', 'Settings']]
</script>
