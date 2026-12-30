<template>
	<div class="flex min-w-0 flex-col gap-1.5" :class="$attrs.class">
		<label :for="id" class="font-semibold">{{ label }}</label>
		<select v-if="options" :id="id" v-model="model" class="field-input" v-bind="rest">
			<option v-if="empty" value="">{{ empty }}</option>
			<option v-for="o in list" :key="o.value" :value="o.value" :disabled="o.disabled">{{ o.label }}</option>
		</select>
		<textarea v-else-if="type === 'textarea'" :id="id" v-model="model" rows="3" class="field-input !h-auto py-2" v-bind="rest" />
		<input v-else :id="id" v-model="model" :type="type" class="field-input" :class="type === 'color' && '!p-1'" v-bind="rest" />
		<p v-if="help" class="note">{{ help }}</p>
	</div>
</template>

<script setup>
import { computed, useAttrs, useId } from 'vue'

defineOptions({ inheritAttrs: false })
const props = defineProps({
	label: String,
	type: { type: String, default: 'text' },
	options: Array,
	empty: String,
	help: String,
})
const model = defineModel()
const id = useId()
const attrs = useAttrs()
const rest = computed(() => ({ ...attrs, class: undefined }))
const list = computed(() => props.options.map((o) => (typeof o === 'object' ? o : { label: o, value: o })))
</script>
