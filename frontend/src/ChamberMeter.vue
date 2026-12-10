<script setup lang="ts">
defineProps<{ pulls: number }>()
</script>

<template>
  <div class="chambers">
    <span>左轮</span>
    <span class="chamber-dots" aria-hidden="true">
      <i v-for="n in 6" :key="n" :class="{ spent: n <= pulls }"></i>
    </span>
    <span>{{ pulls ? `已扣 ${pulls} 次` : '未扣过' }}</span>
  </div>
</template>
