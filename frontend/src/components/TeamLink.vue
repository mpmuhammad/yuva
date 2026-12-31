<template>
	<div class="flex flex-col gap-3">
		<img v-if="picture" :src="picture" :alt="`QR code for ${name}: ${use}`" class="mx-auto w-full max-w-[250px]" />
		<div class="grid grid-cols-2 gap-2.5"><AppButton :look="quiet ? 'line' : 'main'" @click="share">Share link</AppButton><AppButton look="line" @click="download">Save QR</AppButton></div>
	</div>
</template>

<script setup>
import { ref, watchEffect } from 'vue'
import QRCode from 'qrcode'
import { toast } from 'frappe-ui'
import AppButton from './AppButton.vue'

const props = defineProps({
	link: String,
	name: String,
	/** When the page has a more important button of its own. */
	quiet: Boolean,
	/** What the link is for. Shown under the saved QR code. */
	use: { type: String, default: 'add the team members' },
})
const picture = ref('')
watchEffect(async () => {
	const link = props.link
	const image = await QRCode.toDataURL(link, { width: 500, margin: 1, errorCorrectionLevel: 'M' })
	if (link === props.link) picture.value = image
})
async function share() {
	try {
		if (navigator.share) return await navigator.share({ title: `${props.name}: ${props.use}`, url: props.link })
		await navigator.clipboard.writeText(props.link)
		toast.success('Link copied')
	} catch (problem) {
		if (problem.name !== 'AbortError') window.prompt('Copy this link', props.link)
	}
}
/** A picture with the club name on it, so the codes of two teams are not mixed up. */
async function download() {
	const canvas = document.createElement('canvas')
	canvas.width = 900
	canvas.height = 1100
	const pen = canvas.getContext('2d')
	pen.fillStyle = '#fff'
	pen.fillRect(0, 0, 900, 1100)
	pen.fillStyle = '#241a22'
	pen.textAlign = 'center'
	let size = 72
	do pen.font = `800 ${size}px "Anek Latin Variable", "Anek Malayalam Variable", sans-serif`
	while (pen.measureText(props.name).width > 800 && (size -= 4) > 24)
	pen.fillText(props.name, 450, 120)
	const code = document.createElement('canvas')
	await QRCode.toCanvas(code, props.link, { width: 780, margin: 1, errorCorrectionLevel: 'M' })
	pen.drawImage(code, 60, 170)
	pen.font = '600 40px "Anek Latin Variable", sans-serif'
	pen.fillText(`Scan to ${props.use}`, 450, 1030)
	const link = document.createElement('a')
	link.href = canvas.toDataURL('image/png')
	link.download = `${props.name.replace(/[^\p{L}\p{M}\p{N} -]/gu, '')} QR.png`
	link.click()
}
</script>
