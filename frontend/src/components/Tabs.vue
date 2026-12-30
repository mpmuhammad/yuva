<template>
	<div class="grid overflow-hidden rounded-lg border border-edge" :style="{ gridTemplateColumns: `repeat(${tabs.length}, minmax(0, 1fr))` }" role="group">
		<button v-for="t in tabs" :key="t.value" type="button" class="min-h-[44px] px-1 font-semibold" :class="model === t.value ? 'bg-main text-white' : 'bg-white'" :aria-pressed="model === t.value" @click="model = t.value">{{ t.label }}</button>
	</div>
</template>

<script setup>
defineProps({ tabs: Array })
const model = defineModel()
</script>
