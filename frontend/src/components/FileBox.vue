<template>
	<div
		class="flex items-center gap-3 rounded-lg border-2 border-dashed px-4 py-3"
		:class="error ? 'border-bad' : url || held ? 'border-main bg-soft' : 'border-edge'"
	>
		<div class="min-w-0 flex-1">
			<div class="font-semibold">{{ label }}</div>
			<div class="text-[14px]" :class="error ? 'text-bad' : 'text-muted'" role="status">
				<template v-if="busy">{{ hold ? 'Preparing' : 'Uploading' }}</template>
				<template v-else-if="error">{{ error }}</template>
				<span v-else-if="held" class="break-all">{{ held.name }}</span>
				<template v-else-if="url === true">Uploaded</template>
				<a v-else-if="url" :href="url" target="_blank" rel="noopener" class="link">Uploaded, open file</a>
				<template v-else>{{ rule }}</template>
			</div>
		</div>
		<label v-if="!locked" class="inline-flex h-11 cursor-pointer items-center rounded-lg border-2 border-main bg-white px-4 font-bold text-main focus-within:outline focus-within:outline-[3px] focus-within:outline-coal">
			{{ url || held ? 'Change' : error ? 'Try again' : 'Upload' }}
			<input type="file" class="sr-only" :accept="accept" :aria-label="`Upload ${label}`" :disabled="busy" @change="pick" />
		</label>
	</div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { upload } from '@/api'

const RULES = {
	payment_proof: ['JPG, PNG or PDF, up to 2 MB', '.jpg,.jpeg,.png,.pdf', 2048],
	affidavit: ['PDF or JPG, up to 5 MB', '.jpg,.jpeg,.pdf', 5120],
	photo: ['Any photo, any size', 'image/*', 500],
	club_logo: ['Any picture, any size', 'image/*', 1000],
	id_proof: ['JPG, PNG or PDF, up to 2 MB', '.jpg,.jpeg,.png,.pdf', 2048],
	logo: ['Any picture, any size. Empty edges are cut off', 'image/*', 4000],
	affidavit_format: ['PDF, up to 5 MB', '.pdf', 5120],
}
const props = defineProps({
	label: String,
	field: String,
	/** The file's address, or true when it is saved but may not be shown here. */
	url: [String, Boolean],
	method: String,
	params: { type: Object, default: () => ({}) },
	locked: Boolean,
	/** Called before the upload, for example to save the player first. Return extra parameters or false. */
	before: Function,
	/** Keep the file in the form (v-model) instead of sending it at once. */
	hold: Boolean,
})
const held = defineModel()
const emit = defineEmits(['done'])
const busy = ref(false)
const error = ref('')
const anySize = computed(() => ['photo', 'club_logo', 'logo'].includes(props.field))
/** Logos stay PNG, because JPG has no clear background. */
const isLogo = computed(() => ['logo', 'club_logo'].includes(props.field))
const rule = computed(() => RULES[props.field][0])
const accept = computed(() => RULES[props.field][1])

/** Some browsers read a picture in one way only, for example iPhone HEIC photos. */
async function open(file) {
	const bitmap = await createImageBitmap(file).catch(() => null)
	if (bitmap) return bitmap
	const image = new Image()
	image.src = URL.createObjectURL(file)
	const loaded = await image.decode().then(() => true, () => false)
	URL.revokeObjectURL(image.src)
	return loaded && image.width ? image : null
}

/** Phone photos are several MB. Make them small enough instead of refusing them. */
async function shrink(file, limit) {
	const ready = !anySize.value || ['image/jpeg', 'image/png'].includes(file.type)
	if (!file.type.startsWith('image/') || (file.size <= limit && ready)) return file
	const picture = await open(file)
	if (!picture) return file
	for (const [side, quality] of isLogo.value ? [[800], [600], [400]] : [[2000, 0.85], [1600, 0.8], [1200, 0.75], [900, 0.7]]) {
		const scale = Math.min(1, side / Math.max(picture.width, picture.height))
		const canvas = document.createElement('canvas')
		canvas.width = Math.round(picture.width * scale)
		canvas.height = Math.round(picture.height * scale)
		canvas.getContext('2d').drawImage(picture, 0, 0, canvas.width, canvas.height)
		const blob = await new Promise((done) => canvas.toBlob(done, isLogo.value ? 'image/png' : 'image/jpeg', quality))
		if (blob && blob.size <= limit) return new File([blob], file.name.replace(/\.\w+$/, '') + (isLogo.value ? '.png' : '.jpg'), { type: blob.type })
	}
	return file
}

async function pick(event) {
	const chosen = event.target.files[0]
	event.target.value = ''
	if (!chosen) return
	error.value = ''
	busy.value = true
	try {
		const limit = RULES[props.field][2] * 1024
		const file = await shrink(chosen, limit)
		// A photo or club logo has no limit here: if this phone cannot shrink it, the server does.
		if (file.size > limit && !anySize.value) throw new Error(`That file was too large. Use ${rule.value}.`)
		if (props.hold) return (held.value = file)
		const extra = props.before ? await props.before() : {}
		if (extra === false) return
		emit('done', await upload(props.method, file, { field: props.field, ...props.params, ...extra }))
	} catch (problem) {
		error.value = problem.message
	} finally {
		busy.value = false
	}
}
</script>
