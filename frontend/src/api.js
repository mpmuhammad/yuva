import { reactive } from 'vue'
import { dialog, frappeRequest, toast } from 'frappe-ui'

const plain = (html) => new DOMParser().parseFromString(html || '', 'text/html').body.textContent.trim()

export function message(error) {
	return plain(error?.messages?.[0]) || plain(error?.message) || 'Something went wrong. Try again.'
}

export const get = (method, params) => frappeRequest({ url: `yuva.api.${method}`, method: 'GET', params })
export const post = (method, params) => frappeRequest({ url: `yuva.api.${method}`, method: 'POST', params })

/** Run a change, and show the server's message if it is refused. Returns undefined on refusal. */
export async function run(method, params, done) {
	try {
		const out = await post(method, params)
		if (done) toast.success(done)
		return out === null || out === undefined ? true : out
	} catch (error) {
		toast.error(message(error))
	}
}

/** Send fields and files together. `parts` holds the files, by field name. */
export async function send(method, params, parts) {
	const body = new FormData()
	for (const [key, value] of Object.entries(params)) if (value !== null && value !== undefined) body.append(key, value)
	for (const [key, file] of Object.entries(parts)) if (file) body.append(key, file, file.name)
	const response = await fetch(`/api/method/yuva.api.${method}`, {
		method: 'POST',
		headers: { Accept: 'application/json', 'X-Frappe-CSRF-Token': window.csrf_token || '' },
		body,
	})
	const data = await response.json().catch(() => ({}))
	if (!response.ok) {
		if (response.status === 413) throw new Error('The file is too large.')
		const list = JSON.parse(data._server_messages || '[]').map((m) => JSON.parse(m).message)
		throw new Error(plain(list[0]) || 'This was not saved. Check your internet and try again.')
	}
	return data.message
}
export const upload = (method, file, params) => send(method, params, { file })

export const app = reactive({ season: null, me: { user: null }, ready: false })

/** The address of the app. The same one is in vite.config.js, hooks.py and league/mail.py. */
export const HOME = '/yuva-champions-league'

export const login = (to) => window.location.assign(`/login?redirect-to=${encodeURIComponent(HOME + to)}`)

let starting
export const start = () => (starting ||= load())
async function load() {
	;[app.season, app.me] = await Promise.all([get('public.season'), get('auth.me')])
	applySeason()
	app.ready = true
}

export function applySeason() {
	const s = app.season
	if (!s) return
	document.documentElement.style.setProperty('--main', s.main_color || '#7b2d84')
	document.documentElement.style.setProperty('--second', s.second_color || '#ffc20a')
	document.title = `${s.competition_name}, Season ${s.season_number}`
}

export async function signOut() {
	await frappeRequest({ url: 'logout', method: 'POST' }).catch(() => {})
	window.location.href = HOME
}

const MONTHS = 'January February March April May June July August September October November December'.split(' ')
export function day(value) {
	if (!value) return ''
	const [y, m, d] = String(value).slice(0, 10).split('-').map(Number)
	return `${d} ${MONTHS[m - 1]} ${y}`
}
export function clock(value) {
	if (!value) return ''
	const [h, m] = String(value).split(':').map(Number)
	return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`
}
export const kickoff = (value) => (value ? `${day(value)}, ${clock(String(value).slice(11, 16))}` : '')
export const rupees = (n) => '₹' + Number(n || 0).toLocaleString('en-IN')

export const RUNNING = ['1st half', '2nd half', 'Extra time']
export const isLive = (m) => !['Not started', 'Full time'].includes(m.state)
export function matchLine(m) {
	const first = `Match ${m.match_no}`
	if (m.state === 'Not started') return [first, kickoff(m.kickoff)].filter(Boolean).join(', ')
	if (RUNNING.includes(m.state)) return `${first}, live, ${m.minute} min`
	return `${first}, ${m.state.toLowerCase()}`
}
export function scoreLine(m) {
	return m.state === 'Not started' ? 'v' : `${m.score_a} : ${m.score_b}`
}
export function penaltyLine(m) {
	return m.penalties_a || m.penalties_b ? `Penalties ${m.penalties_a} : ${m.penalties_b}` : ''
}

/** Ask before something that cannot be undone. Resolves to true or false. */
export const confirm = (options) =>
	new Promise((done) => dialog.confirm({ ...options, onConfirm: () => done(true), onCancel: () => done(false) }))
