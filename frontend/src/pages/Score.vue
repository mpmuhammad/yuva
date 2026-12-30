<template>
	<PhonePage back="/score" back-label="My matches" title="Update the score" :bar="bar">
		<p v-if="error" class="text-bad">{{ error }}</p>
		<template v-if="m">
			<div class="grid grid-cols-2 gap-2.5">
				<Field :model-value="m.state" label="Stage" :options="states" :disabled="busy || (m.state === 'Full time' && !m.can_correct)" @update:model-value="stage" />
				<div class="flex flex-col gap-1.5"><div class="font-semibold">Minute</div><div class="grid grid-cols-[48px_1fr_48px] items-center text-center"><button type="button" class="h-12 rounded-lg border border-edge text-[22px] font-bold disabled:opacity-40" aria-label="One minute less" :disabled="busy || !running" @click="act('move_clock', { by: -1 })">−</button><span class="text-[24px] font-extrabold">{{ m.minute }}</span><button type="button" class="h-12 rounded-lg border border-edge text-[22px] font-bold disabled:opacity-40" aria-label="One minute more" :disabled="busy || !running" @click="act('move_clock', { by: 1 })">+</button></div></div>
			</div>
			<div class="grid grid-cols-2 gap-2.5">
				<div v-for="s in ['a', 'b']" :key="s" class="flex min-w-0 flex-col gap-2 rounded-xl bg-soft p-3 text-center">
					<div class="break-words font-bold">{{ m[`name_${s}`] }}</div>
					<div class="wide mt-auto text-[74px] leading-none">{{ m[`score_${s}`] }}</div>
					<button type="button" class="min-h-[60px] rounded-lg bg-main text-[22px] font-extrabold text-white disabled:opacity-40" :disabled="locked" @click="pick(s, 'Goal')">Goal</button>
					<div class="grid grid-cols-2 gap-2"><button type="button" class="min-h-[44px] rounded-lg border border-coal bg-[#f2cf3a] font-bold disabled:opacity-40" :disabled="locked" @click="pick(s, 'Yellow Card')">Yellow</button><button type="button" class="min-h-[44px] rounded-lg bg-bad font-bold text-white disabled:opacity-40" :disabled="locked" @click="pick(s, 'Red Card')">Red</button></div>
				</div>
			</div>
			<div v-if="ask" ref="box" class="rounded-xl border-2 border-main p-3.5">
				<div class="flex items-center justify-between gap-2"><div class="text-[18px] font-bold">{{ NAMES[ask.type] }} for {{ m[`name_${ask.side}`] }}. Who?</div><button type="button" class="link min-h-[44px]" @click="ask = null">Cancel</button></div>
				<div class="mt-2 grid grid-cols-2 gap-2"><button v-for="p in m.players[ask.side]" :key="p.name" type="button" class="grid min-h-[48px] grid-cols-[28px_minmax(0,1fr)] items-center rounded-lg border border-main px-2 text-left disabled:opacity-40" :disabled="busy" @click="add(p.name)"><b class="text-[19px] text-main">{{ p.jersey_no }}</b><span class="break-words leading-tight">{{ p.full_name }}</span></button></div>
				<button v-if="ask.type === 'Goal'" type="button" class="link mt-2 min-h-[44px]" :disabled="busy" @click="add(null)">Own goal by the other team</button>
			</div>
			<div v-if="level" class="rounded-xl border-2 border-main p-3.5"><div class="text-[18px] font-bold">The match is level. Enter the penalty score.</div><div class="mt-2 grid grid-cols-2 gap-3"><Field v-model.number="pens.a" :label="m.name_a" type="number" min="0" inputmode="numeric" /><Field v-model.number="pens.b" :label="m.name_b" type="number" min="0" inputmode="numeric" /></div></div>
			<div>
				<div class="flex items-center justify-between"><h2>Entered so far</h2><AppButton look="bad" :disabled="!m.events.length || busy || closed" @click="act('undo', {}, 'Removed the last one')">Undo last</AppButton></div>
				<div v-for="e in [...m.events].reverse()" :key="e.name" class="grid grid-cols-[66px_minmax(0,1fr)] border-b border-line py-2.5"><b class="text-main">{{ e.minute }} min</b><span>{{ NAMES[e.type] }}, {{ [e.player, m[`name_${e.side}`]].filter(Boolean).join(', ') }}</span></div>
				<p v-if="!m.events.length" class="py-2 text-muted">Nothing yet.</p>
			</div>
			<AppButton v-if="m.state !== 'Full time' && m.state !== 'Not started'" look="dark" class="mt-auto w-full" :disabled="busy || (level && !decided)" @click="finish">End match and save result</AppButton>
			<AppButton v-else-if="m.state === 'Not started'" class="mt-auto w-full" :disabled="busy || !m.team_a || !m.team_b" @click="stage('1st half')">Start the match</AppButton>
		</template>
	</PhonePage>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { toast } from 'frappe-ui'
import { confirm, get, message, post, RUNNING } from '@/api'
import { usePoll } from '@/poll'
import AppButton from '@/components/AppButton.vue'
import Field from '@/components/Field.vue'
import PhonePage from '@/components/PhonePage.vue'

const props = defineProps({ name: String })
const NAMES = { Goal: 'Goal', 'Own Goal': 'Goal (own goal)', 'Yellow Card': 'Yellow card', 'Red Card': 'Red card' }
const busy = ref(false)
const ask = ref(null)
const box = ref(null)
const pens = reactive({ a: 0, b: 0 })
// Another scorer may be working on the same match. An answer that started before my own change is ignored.
let changes = 0
const { data: m, error, offline } = usePoll(async () => {
	const before = changes
	const fresh = await get('scorer.match', { name: props.name })
	return before === changes && !busy.value ? fresh : m.value
}, 10)
const running = computed(() => RUNNING.includes(m.value.state))
const closed = computed(() => m.value.state === 'Full time' && !m.value.can_correct)
const locked = computed(() => busy.value || closed.value || ['Not started', 'Penalties'].includes(m.value.state))
const level = computed(() => m.value.knockout && m.value.score_a === m.value.score_b && ['2nd half', 'Extra time', 'Penalties'].includes(m.value.state))
const decided = computed(() => pens.a !== '' && pens.b !== '' && pens.a !== pens.b)
const states = computed(() => ['Not started', '1st half', 'Half time', '2nd half', ...(m.value.extra_time ? ['Extra time'] : []), ...(m.value.knockout ? ['Penalties'] : []), 'Full time'])
const bar = computed(() => (!m.value ? '' : offline.value ? 'No connection. Check your internet before you add anything.' : m.value.state === 'Full time' ? 'Full time. The result is public.' : m.value.state === 'Not started' ? 'Not started' : 'Live now. The public page is up to date.'))

async function act(method, params, done) {
	if (busy.value) return
	busy.value = true
	changes++
	try {
		m.value = await post(`scorer.${method}`, { name: props.name, ...params })
		if (done) toast.success(done)
		return true
	} catch (problem) {
		toast.error(message(problem))
		m.value = { ...m.value }
	} finally {
		busy.value = false
	}
}
async function pick(side, type) {
	ask.value = { side, type }
	await nextTick()
	box.value?.scrollIntoView({ block: 'nearest' })
}
async function add(player) {
	const { side, type } = ask.value
	if (await act('add_event', { side, event_type: player ? type : 'Own Goal', player })) ask.value = null
}
const stage = (state) => (state === 'Full time' ? finish() : act('set_state', { state }))
async function finish() {
	if (level.value && !decided.value) {
		toast.error('Enter the penalty score first.')
		m.value = { ...m.value }
		return
	}
	const ok = await confirm({ title: 'End the match?', message: `${m.value.name_a} ${m.value.score_a} : ${m.value.score_b} ${m.value.name_b}. After this, only the committee can correct it.`, confirmLabel: 'End match' })
	if (ok) await act('set_state', { state: 'Full time', ...(level.value ? { penalties_a: pens.a, penalties_b: pens.b } : {}) })
	else m.value = { ...m.value }
}
</script>
