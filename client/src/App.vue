<template>
  <router-view />
  <EvaluationModal />
</template>

<script setup lang="ts">
import EvaluationModal from './components/EvaluationModal.vue'
</script>

<style>
html, body, #app {
  margin: 0;
  padding: 0;
  height: 100%;
  font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
}
</style>
