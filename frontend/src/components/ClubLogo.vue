<template>
	<img v-if="src" :src="src" alt="" loading="lazy" class="flex-none rounded bg-white object-contain p-0.5" :style="{ width: `${size}px`, height: `${size}px` }" />
</template>

<script setup>
defineProps({ src: String, size: { type: Number, default: 28 } })
</script>
