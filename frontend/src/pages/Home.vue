<template>
	<div v-if="s" class="bg-white">
		<header class="hero relative isolate overflow-hidden bg-[#171009] text-white">
			<picture class="scene absolute inset-0 -z-10">
				<source media="(max-width: 767px)" :srcset="`${IMAGES}/stadium-small.webp`" />
				<img :src="`${IMAGES}/stadium.webp`" alt="" class="h-full w-full object-cover" fetchpriority="high" />
			</picture>
			<nav class="wrap flex items-center justify-end gap-x-7 py-4 text-[17px] font-semibold" aria-label="Main">
				<div class="mr-auto hidden gap-x-7 md:flex">
					<a v-if="s.show_live" href="#matches" class="nav">Matches</a>
					<a v-if="s.show_teams" href="#teams" class="nav">Teams</a>
					<a href="#register" class="nav">Registration</a>
					<router-link v-if="s.show_table && s.draw_confirmed" to="/table" class="nav">Points table</router-link>
				</div>
				<button type="button" class="nav" @click="enter">{{ app.me.user ? 'My page' : 'Sign in' }}</button>
			</nav>
			<div class="wrap grid pb-12 md:min-h-[620px] md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] md:items-center md:pb-16">
				<div class="pt-[150px] md:col-start-2 md:pt-0">
					<img :src="s.logo || `${IMAGES}/logo.svg`" alt="Yuva Thiruvallur" class="w-auto object-contain" :class="s.logo ? 'h-20 rounded-lg bg-white p-1.5' : 'h-[92px] md:h-[118px]'" />
					<h1 class="mt-4"><Lettering :name="s.competition_name" :season="s.season_number" class="w-full max-w-[540px]" /></h1>
					<div class="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3 text-[21px] font-bold md:text-[24px]">
						<p v-if="dates.days" class="flex items-center gap-2"><span>{{ dates.month }}</span><span v-for="d in dates.days" :key="d" class="rounded-md bg-[#964329] px-2.5 py-0.5">{{ d }}</span></p>
						<p v-else>{{ dates.text }}</p>
						<p v-if="s.ground">{{ s.ground }}</p>
					</div>
					<div class="mt-7 flex flex-wrap gap-3">
						<router-link v-if="s.registration === 'open'" to="/register" class="button bg-second text-coal">Register your unit</router-link>
						<a v-if="s.show_live && matches?.length" href="#matches" class="button" :class="s.registration === 'open' ? 'border-2 border-white' : 'bg-second text-coal'">{{ live.length ? 'Watch the live score' : 'See the matches' }}</a>
						<button v-if="!app.me.user" type="button" class="button border-2 border-white" @click="enter">Sign in</button>
					</div>
				</div>
			</div>
		</header>

		<main>
			<section v-if="live.length" class="bg-second py-9 text-coal" aria-label="Live now">
				<div class="wrap flex flex-col gap-8">
					<router-link v-for="m in live" :key="m.name" :to="`/match/${m.name}`" class="block text-center">
						<span class="inline-flex items-center gap-2 rounded-md bg-[#c81e3c] px-3 py-1 text-[17px] font-bold text-white"><span class="pulse h-2.5 w-2.5 rounded-full bg-white" />Live, {{ RUNNING.includes(m.state) ? `${m.state}, ${m.minute} min` : m.state }}</span>
						<span class="mt-4 grid grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-3 md:gap-8">
							<span class="wide break-words text-[23px] md:text-right md:text-[44px]">{{ m.name_a }}</span>
							<span class="wide whitespace-nowrap text-[76px] !leading-none md:text-[136px]">{{ scoreLine(m) }}</span>
							<span class="wide break-words text-[23px] md:text-left md:text-[44px]">{{ m.name_b }}</span>
						</span>
						<span class="mt-3 block text-[17px]"><template v-if="m.last_goal">Last goal: {{ m.last_goal.name }}, {{ m.last_goal.minute }} min. </template><span class="font-bold underline">Match details</span></span>
					</router-link>
				</div>
			</section>

			<section v-if="s.show_live" id="matches" class="wrap split">
				<div>
					<h2>Matches</h2>
					<p class="mt-3">{{ matches?.length ? 'Scores refresh by themselves.' : begins }}</p>
					<p v-if="offline" class="mt-2 font-semibold" role="status">No connection. Showing the last scores.</p>
					<p v-if="matches?.length" class="mt-4 flex flex-col items-start gap-1"><router-link to="/live" class="link py-2">All matches</router-link><router-link v-if="s.show_table && s.draw_confirmed" to="/table" class="link py-2">Groups and points table</router-link></p>
				</div>
				<div v-if="matches?.length" class="grid gap-x-12 gap-y-9 lg:grid-cols-2">
					<div v-if="next.length"><h3>Next</h3><MatchRow v-for="m in next" :key="m.name" :match="m" stage /></div>
					<div v-if="done.length"><h3>Results</h3><MatchRow v-for="m in done" :key="m.name" :match="m" stage /></div>
				</div>
				<div v-else-if="daysLeft > 0" class="wide text-[clamp(56px,10vw,132px)] !leading-[0.9] text-main">{{ daysLeft === 1 ? 'Starts tomorrow' : `${daysLeft} days to go` }}</div>
			</section>

			<section v-if="s.show_teams" id="teams" class="border-t border-line">
				<div class="wrap split">
					<div>
						<h2>Registered teams</h2>
						<p v-if="teams?.length" class="mt-3">{{ count(teams.length, 'team') }} from {{ count(units, 'unit') }}.<template v-if="teams.some((t) => t.players.length)"> Open a team to see its players.</template></p>
						<p v-else-if="teams" class="mt-3">No team is approved yet. {{ s.registration === 'open' ? 'Your unit can be the first.' : '' }}</p>
					</div>
					<div v-if="teams && !teams.length" class="flex flex-wrap gap-5"><TeamBadge v-for="i in 4" :key="i" :index="i - 1" :size="96" /></div>
					<div v-else class="grid items-start gap-x-12 md:grid-cols-2">
						<component :is="t.players.length ? 'details' : 'div'" v-for="(t, i) in teams || []" :key="t.name" class="team border-b border-line">
							<component :is="t.players.length ? 'summary' : 'div'" class="flex min-h-[76px] items-center gap-4 py-3">
								<TeamBadge :src="t.logo" :index="i" />
								<span class="min-w-0 flex-1"><span class="block break-words text-[20px] font-bold leading-tight">{{ t.team_name }}</span><span class="block text-muted">{{ t.unit }}{{ t.group ? `, Group ${t.group}` : '' }}</span></span>
								<svg v-if="t.players.length" class="turn flex-none" width="16" height="10" viewBox="0 0 16 10" aria-hidden="true"><path d="M2 2l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" /></svg>
								<span v-else-if="!t.confirmed" class="flex-none text-[15px] text-muted">Adding players</span>
							</component>
							<ol v-if="t.players.length" class="pb-4 pl-[60px]">
								<li v-for="p in t.players" :key="p.no" class="grid grid-cols-[28px_minmax(0,1fr)] py-1"><b class="text-main">{{ p.no }}</b><span>{{ p.name }}<span class="text-muted">{{ [p.captain && 'captain', p.position?.toLowerCase()].filter(Boolean).map((x) => `, ${x}`).join('') }}</span></span></li>
							</ol>
						</component>
					</div>
				</div>
			</section>

			<section id="register" class="bg-main text-white">
				<div class="wrap split !items-start">
					<div>
						<h2>{{ TITLES[s.registration] }}</h2>
						<p class="mt-3">{{ registerText }}</p>
						<router-link v-if="s.registration === 'open'" to="/register" class="button mt-6 bg-second text-coal">Register your unit</router-link>
					</div>
					<ol v-if="s.registration !== 'closed'" class="grid gap-x-10 gap-y-7 md:grid-cols-3">
						<li v-for="([title, text], i) in steps" :key="title"><span class="wide text-[46px] !leading-none text-second">{{ i + 1 }}</span><h3 class="mt-2">{{ title }}</h3><p class="mt-1">{{ text }}</p></li>
					</ol>
				</div>
			</section>

			<section class="wrap split">
				<h2>{{ app.me.user ? 'You are signed in' : 'Sign in' }}</h2>
				<div class="flex flex-wrap items-center justify-between gap-6">
					<p class="max-w-[52ch]">For approved units, scorers and the match committee. Teams do not need a login: open the link or QR code that your unit gave you.</p>
					<AppButton look="line" class="!px-7" @click="enter">{{ app.me.user ? 'Open my page' : 'Sign in' }}</AppButton>
				</div>
			</section>
		</main>

		<footer class="bg-[#171009] py-9 text-white">
			<div class="wrap flex flex-wrap items-end justify-between gap-x-12 gap-y-6">
				<div><p class="wide text-[27px]">Yuva Thiruvallur</p><p v-if="s.run_by">Run by {{ s.run_by }}</p><p v-if="s.committee_contact" class="mt-2">Committee: <a class="underline" :href="`tel:${s.committee_contact}`">{{ s.committee_contact }}</a></p></div>
				<div class="flex flex-wrap gap-x-7"><router-link v-if="s.show_live" to="/live" class="nav">Live scores</router-link><router-link v-if="s.show_table" to="/table" class="nav">Points table</router-link><router-link v-if="s.registration === 'open'" to="/register" class="nav">Register your unit</router-link></div>
			</div>
		</footer>
	</div>
	<div v-else class="p-6">The season is not ready yet. <button class="link" @click="enter">Sign in</button></div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { app, clock, day, get, isLive, login, rupees, RUNNING, scoreLine } from '@/api'
import { usePoll } from '@/poll'
import AppButton from '@/components/AppButton.vue'
import Lettering from '@/components/Lettering.vue'
import MatchRow from '@/components/MatchRow.vue'
import TeamBadge from '@/components/TeamBadge.vue'

const IMAGES = '/assets/yuva/images'
const router = useRouter()
const s = computed(() => app.season)
const none = () => Promise.resolve([])
const { data: matches, offline } = usePoll(() => (s.value?.show_live ? get('public.live') : none()))
const { data: teams } = usePoll(() => (s.value?.show_teams ? get('public.teams') : none()), 60)

const live = computed(() => (matches.value || []).filter(isLive))
const next = computed(() => (matches.value || []).filter((m) => m.state === 'Not started').slice(0, 4))
const done = computed(() => (matches.value || []).filter((m) => m.state === 'Full time').reverse().slice(0, 4))
const units = computed(() => new Set((teams.value || []).map((t) => t.unit)).size)
const count = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`
const enter = () => (app.me.user ? router.push('/start') : login('/start'))

/** Two to four days of one month are shown as on the poster: the month, then each day. */
const dates = computed(() => {
	const first = s.value.match_date
	const last = s.value.last_match_date || first
	if (!first) return { text: 'The date will be announced' }
	const [a, b] = [Number(first.slice(8, 10)), Number(last.slice(8, 10))]
	if (first.slice(0, 7) !== last.slice(0, 7) || b - a > 3) return { text: `${day(first)} to ${day(last)}` }
	return { month: day(first).split(' ').slice(1).join(' '), days: Array.from({ length: b - a + 1 }, (_, i) => a + i) }
})
const daysLeft = computed(() => (s.value.match_date ? Math.ceil((new Date(`${s.value.match_date}T00:00`) - Date.now()) / 864e5) : 0))
const begins = computed(() => {
	const { match_date: date, kickoff_time: time } = s.value
	return `${date ? `The first match is on ${day(date)}${time ? ` at ${clock(time)}` : ''}. ` : ''}The match list comes here after the draw.`
})

const TITLES = { open: 'Register your unit', soon: 'Registration opens soon', closed: 'Registration is closed' }
const registerText = computed(() => {
	const { registration, registration_opens: opens, registration_closes: closes, max_teams_per_unit: most } = s.value
	if (registration === 'soon') return `It opens on ${day(opens)}.`
	if (registration === 'closed') return 'Contact the committee if you have a question.'
	return `Each unit can enter ${most === 1 ? 'one team' : `up to ${most} teams`}. No login is needed.${closes ? ` The last date is ${day(closes)}.` : ''}`
})
const steps = computed(() => [
	['Send the form', `Give your teams, the signed affidavit and the ${s.value.fee_per_team ? `fee of ${rupees(s.value.fee_per_team)} for each team` : 'fee'}, by UPI or in cash.`],
	['The committee checks', 'We email you when your unit is approved, with a link and QR code for each team.'],
	['Add your players', `Each team adds ${s.value.players_per_team} players with their jersey numbers and sizes, and marks its captain.`],
])
</script>

<style scoped>
.wrap {
	width: 100%;
	max-width: 1240px;
	margin-inline: auto;
	padding-inline: 20px;
}
.split {
	display: grid;
	gap: 28px 56px;
	padding-block: 56px;
}
h2 {
	font-size: clamp(34px, 4.4vw, 52px);
}
h3 {
	font-size: 21px;
}
section p {
	font-size: 18px;
}
.nav {
	display: inline-flex;
	min-height: 44px;
	align-items: center;
	white-space: nowrap;
}
.nav:hover {
	text-decoration: underline;
	text-underline-offset: 5px;
}
.button {
	display: inline-flex;
	min-height: 54px;
	align-items: center;
	justify-content: center;
	border-radius: 10px;
	padding-inline: 24px;
	font-size: 19px;
	font-weight: 700;
}
.button:hover {
	filter: brightness(0.92);
}
.hero :focus-visible,
#register :focus-visible,
footer :focus-visible {
	outline-color: #fff !important;
}
/* The photo ends in the plain colour of the header, so text on it stays readable. */
.scene::after {
	content: '';
	position: absolute;
	inset: 0;
	background: linear-gradient(to bottom, transparent 55%, #171009);
}
.scene img {
	object-position: 100% 0;
}
@media (max-width: 767px) {
	.scene {
		bottom: auto;
		height: 420px;
	}
	.scene::after {
		background: linear-gradient(to bottom, transparent 25%, #171009 98%);
	}
}
@media (min-width: 900px) {
	.split {
		grid-template-columns: minmax(0, 3fr) minmax(0, 8fr);
		align-items: center;
		padding-block: 76px;
	}
	#matches,
	#teams .split {
		align-items: start;
	}
}
summary {
	cursor: pointer;
	list-style: none;
}
summary::-webkit-details-marker {
	display: none;
}
.turn {
	transition: rotate 0.15s;
}
[open] .turn {
	rotate: 180deg;
}
.pulse {
	animation: pulse 1.6s ease-in-out infinite;
}
@keyframes pulse {
	50% {
		opacity: 0.25;
	}
}
</style>
