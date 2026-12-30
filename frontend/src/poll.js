import { onBeforeUnmount, onMounted, ref } from 'vue'
import { message } from '@/api'

/** Load now, then again every few seconds while the page is on screen. */
export function usePoll(load, seconds = 10) {
	const data = ref(null)
	const error = ref('')
	const offline = ref(false)
	let timer
	async function refresh() {
		clearTimeout(timer)
		if (!document.hidden) {
			try {
				data.value = await load()
				error.value = ''
				offline.value = false
			} catch (problem) {
				if (data.value) offline.value = true
				else error.value = message(problem)
			}
		}
		if (seconds) timer = setTimeout(refresh, seconds * 1000)
	}
	const wake = () => !document.hidden && refresh()
	onMounted(() => {
		refresh()
		document.addEventListener('visibilitychange', wake)
	})
	onBeforeUnmount(() => {
		clearTimeout(timer)
		seconds = 0
		document.removeEventListener('visibilitychange', wake)
	})
	return { data, error, offline, refresh }
}
