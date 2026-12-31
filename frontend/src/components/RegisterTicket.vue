<template>
	<section id="register" class="bg-main text-white">
		<div class="mx-auto w-full max-w-[1240px] px-5 py-12 md:py-16">
			<div v-if="open" class="ticket grid overflow-hidden rounded-2xl text-coal md:grid-cols-[minmax(0,1fr)_300px]">
				<div class="body bg-second p-6 md:p-10">
					<h2>Register your unit</h2>
					<p class="mt-2 text-[18px]">{{ s.max_teams_per_unit === 1 ? 'Each unit can enter one team.' : `Each unit can enter up to ${s.max_teams_per_unit} teams.` }} You do not need a login.</p>
					<dl class="mt-6 flex flex-wrap gap-x-10 gap-y-4">
						<div v-for="[name, value] in facts" :key="name"><dt class="text-[16px]">{{ name }}</dt><dd class="wide text-[27px]">{{ value }}</dd></div>
					</dl>
					<router-link to="/register" class="go mt-7 w-full bg-coal text-white md:w-auto">Register now</router-link>
				</div>
				<div class="stub flex flex-col justify-center bg-second p-6 text-center">
					<template v-if="left > 0"><p class="wide text-[96px] !leading-[0.85] md:text-[128px]">{{ left }}</p><p class="mt-2 text-[20px] font-bold">{{ left === 1 ? 'day' : 'days' }} left to register</p></template>
					<p v-else class="wide text-[44px]">{{ left === 0 ? 'Last day to register' : 'Registration is open' }}</p>
				</div>
			</div>
			<div v-else class="max-w-[60ch]">
				<h2>{{ s.registration === 'soon' ? 'Registration opens soon' : 'Registration is closed' }}</h2>
				<p class="mt-3 text-[18px]">{{ s.registration === 'soon' ? `It opens on ${day(s.registration_opens)}.` : 'Contact the committee if you have a question.' }}</p>
				<a v-if="s.registration === 'closed' && s.committee_contact" :href="`tel:${s.committee_contact}`" class="go mt-5 bg-second text-coal">Call the committee</a>
			</div>
			<ol v-if="s.registration !== 'closed'" class="mt-10 grid gap-x-10 gap-y-6 md:grid-cols-3">
				<li v-for="([title, text], i) in steps" :key="title" class="grid grid-cols-[40px_minmax(0,1fr)]"><span class="wide text-[46px] !leading-[0.8] text-second">{{ i + 1 }}</span><div><h3 class="!text-[21px]">{{ title }}</h3><p class="mt-1 text-[17px]">{{ text }}</p></div></li>
			</ol>
		</div>
	</section>
</template>

<script setup>
import { computed } from 'vue'
import { day, rupees } from '@/api'

const props = defineProps({ season: Object })
const s = computed(() => props.season)
const open = computed(() => s.value.registration === 'open')
/** Days until the last date: 0 on that day, and nothing when no last date is set. */
const left = computed(() => (s.value.registration_closes ? Math.ceil((new Date(`${s.value.registration_closes}T00:00`) - Date.now()) / 864e5) : null))
const facts = computed(() =>
	[
		['Fee for each team', s.value.fee_per_team && rupees(s.value.fee_per_team)],
		['Players in a team', s.value.players_per_team],
		['Last date', s.value.registration_closes && day(s.value.registration_closes)],
	].filter(([, value]) => value),
)
const steps = computed(() => [
	['Send the form', 'Give your teams, the signed affidavit and the fee, by UPI or in cash.'],
	['The committee checks', 'When your unit is approved, we email you a login, and a link and QR code for each team.'],
	['Add your players', `Each team adds ${s.value.players_per_team} players with their jersey numbers and sizes, and marks its captain.`],
])
</script>

<style scoped>
h2 {
	font-size: clamp(38px, 5.4vw, 68px);
}
.go {
	display: inline-flex;
	min-height: 64px;
	align-items: center;
	justify-content: center;
	border-radius: 12px;
	padding-inline: 44px;
	font-size: 23px;
	font-weight: 800;
}
.go:hover {
	filter: brightness(1.35);
}
/* The stub is torn off along a dotted line, with a round cut at each end of it. */
.stub {
	position: relative;
	border-top: 3px dashed #241a22;
}
.stub::before,
.stub::after {
	content: '';
	position: absolute;
	top: -18px;
	width: 34px;
	height: 34px;
	border-radius: 50%;
	background: var(--main);
}
.stub::before {
	left: -17px;
}
.stub::after {
	right: -17px;
}
@media (min-width: 768px) {
	.stub {
		border-top: 0;
		border-left: 3px dashed #241a22;
	}
	.stub::before,
	.stub::after {
		left: -19px;
		right: auto;
	}
	.stub::before {
		top: -17px;
	}
	.stub::after {
		top: auto;
		bottom: -17px;
	}
}
</style>
