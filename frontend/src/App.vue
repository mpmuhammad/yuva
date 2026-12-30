<template>
	<FrappeUIProvider>
		<router-view v-if="app.ready" />
		<div v-else class="p-6 text-muted">{{ failed || 'Loading' }}</div>
	</FrappeUIProvider>
</template>

<script setup>
import { ref } from 'vue'
import { FrappeUIProvider } from 'frappe-ui'
import { app, message, start } from '@/api'

const failed = ref('')
start().catch((error) => (failed.value = message(error)))
</script>
