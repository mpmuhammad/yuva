<template>
	<div v-if="s" class="bg-white">
		<header class="hero relative isolate overflow-hidden bg-[#171009] text-white">
			<picture class="scene absolute inset-0 -z-10">
				<source media="(max-width: 767px)" :srcset="`${IMAGES}/stadium-small.webp`" />
				<img :src="`${IMAGES}/stadium.webp`" alt="" class="h-full w-full object-cover" fetchpriority="high" />
			</picture>
			<nav class="wrap flex items-center justify-end gap-2.5 py-4 text-[17px] font-semibold" aria-label="Main">
				<div class="mr-auto hidden gap-2.5 md:flex">
					<a v-if="s.show_live" href="#matches" class="nav">Matches</a>
					<a v-if="s.show_teams" href="#teams" class="nav">Teams</a>
					<router-link v-if="s.show_table && s.draw_confirmed" to="/table" class="nav">Points table</router-link>
				</div>
				<button type="button" class="nav" @click="enter">{{ app.me.user ? 'My page' : 'Sign in' }}</button>
				<router-link v-if="open" to="/register" class="nav !hidden !border-second !bg-second !text-coal md:!inline-flex">Register</router-link>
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
					<div class="mt-7 flex flex-wrap items-center gap-3">
						<router-link v-if="open" ref="heroButton" to="/register" class="button big w-full bg-second text-coal sm:w-auto">Register your unit</router-link>
						<a v-if="s.show_live && matches?.length" href="#matches" class="button" :class="open ? 'border-2 border-white' : 'big bg-second text-coal'">{{ live.length ? 'Watch the live score' : 'See the matches' }}</a>
					</div>
					<p v-if="open && s.registration_closes" class="mt-3 text-[18px]">Last date to register: <b>{{ day(s.registration_closes) }}</b></p>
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
						<span class="mt-3 block text-[17px]"><template v-if="m.last_goal">Last goal: {{ m.last_goal.name }}, {{ m.last_goal.minute }} min. </template></span><span class="link mt-4 !border-coal !bg-transparent !text-coal">Match details</span>
					</router-link>
				</div>
			</section>

			<RegisterTicket v-if="open" ref="ticket" :season="s" />

			<section v-if="s.show_live" id="matches" class="wrap split">
				<div>
					<h2>Matches</h2>
					<p class="mt-3">{{ matches?.length ? 'Scores refresh by themselves.' : begins }}</p>
					<p v-if="offline" class="mt-2 font-semibold" role="status">No connection. Showing the last scores.</p>
					<p v-if="matches?.length" class="mt-5 flex flex-wrap gap-2.5"><router-link to="/live" class="link">All matches</router-link><router-link v-if="s.show_table && s.draw_confirmed" to="/table" class="link">Groups and points table</router-link></p>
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

			<RegisterTicket v-if="!open" :season="s" />

			<section class="wrap split">
				<h2>{{ app.me.user ? 'You are signed in' : 'Sign in' }}</h2>
				<div class="flex flex-wrap items-center justify-between gap-6">
					<p class="max-w-[52ch]">For approved units, scorers and the match committee. Teams do not need a login: open the link or QR code that your unit gave you.</p>
					<AppButton look="line" class="!px-7" @click="enter">{{ app.me.user ? 'Open my page' : 'Sign in' }}</AppButton>
				</div>
			</section>
		</main>

		<footer class="bg-[#171009] py-9 text-white" :class="open && 'max-md:pb-28'">
			<div class="wrap flex flex-wrap items-end justify-between gap-x-12 gap-y-6">
				<div><p class="wide text-[27px]">Yuva Thiruvallur</p><p v-if="s.run_by">Run by {{ s.run_by }}</p><p v-if="s.committee_contact" class="mt-2"><a class="nav" :href="`tel:${s.committee_contact}`">Call the committee: {{ s.committee_contact }}</a></p></div>
				<div class="flex flex-wrap gap-2.5"><router-link v-if="s.show_live" to="/live" class="nav">Live scores</router-link><router-link v-if="s.show_table" to="/table" class="nav">Points table</router-link><router-link v-if="open" to="/register" class="nav !border-second !bg-second !text-coal">Register your unit</router-link></div>
			</div>
		</footer>
		<div v-if="open && away" class="fixed inset-x-0 bottom-0 z-10 bg-[#171009] p-3 md:hidden"><router-link to="/register" class="button w-full bg-second text-coal">Register your unit</router-link></div>
	</div>
	<div v-else class="p-6">The season is not ready yet. <button class="link" @click="enter">Sign in</button></div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { app, clock, day, get, isLive, login, RUNNING, scoreLine } from '@/api'
import { usePoll } from '@/poll'
import AppButton from '@/components/AppButton.vue'
import Lettering from '@/components/Lettering.vue'
import MatchRow from '@/components/MatchRow.vue'
import RegisterTicket from '@/components/RegisterTicket.vue'
import TeamBadge from '@/components/TeamBadge.vue'

const IMAGES = '/assets/yuva/images'
const router = useRouter()
const s = computed(() => app.season)
const open = computed(() => s.value?.registration === 'open')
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

/** On a phone, a register button stays at the bottom while no other one is on the screen. */
const heroButton = ref(null)
const ticket = ref(null)
const away = ref(false)
const seen = new Set()
let watcher
onMounted(() => {
	watcher = new IntersectionObserver((entries) => {
		for (const e of entries) seen[e.isIntersecting ? 'add' : 'delete'](e.target)
		away.value = !seen.size
	})
	for (const part of [heroButton, ticket]) if (part.value) watcher.observe(part.value.$el)
})
onBeforeUnmount(() => watcher.disconnect())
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
	border: 2px solid rgb(255 255 255 / 0.55);
	border-radius: 9px;
	padding-inline: 16px;
	background: rgb(23 16 9 / 0.45);
	font-weight: 700;
	white-space: nowrap;
}
.nav:hover {
	border-color: #fff;
	background: rgb(23 16 9 / 0.8);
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
.big {
	min-height: 68px;
	border-radius: 12px;
	padding-inline: 38px;
	font-size: 25px;
	font-weight: 800;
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
