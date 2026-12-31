<template>
	<ol class="list-decimal pl-5"><li>Print the affidavit format.</li><li>Unit president and secretary sign it, with the unit seal.</li><li>Scan it or take a clear photo, then add it here.</li></ol>
	<a v-if="format" :href="format" class="link" download>Download affidavit format</a>
</template>

<script setup>
defineProps({ format: String })
</script>
