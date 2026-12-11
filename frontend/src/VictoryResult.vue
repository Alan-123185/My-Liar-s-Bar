<script setup lang="ts">
import { onMounted, onUnmounted, useTemplateRef } from 'vue'

defineProps<{ winner: string }>()
const emit = defineEmits<{ finish: [] }>()
const scene = useTemplateRef('scene')
let fallback: number

onMounted(() => {
  // 浏览器完全禁用 CSS 动画时，静态展示结果后也能回到牌桌。
  if (!scene.value?.getAnimations().length) {
    fallback = window.setTimeout(() => emit('finish'), 2500)
  }
})
onUnmounted(() => window.clearTimeout(fallback))
</script>

<template>
  <main class="victory-page">
    <section ref="scene" class="victory-scene" role="status" aria-atomic="true"
      @animationend.self="emit('finish')" @animationcancel.self="emit('finish')">
      <div class="award" aria-hidden="true">
        <div class="rays"></div>
        <div class="victory-card">
          <div class="card-back">
            <svg viewBox="0 0 100 100" fill="none" stroke="currentColor">
              <path d="M50 2 89 50 50 98 11 50Z M50 11 81 50 50 89 19 50Z"/>
              <path d="M50 21Q53 47 74 50 53 53 50 79 47 53 26 50 47 47 50 21" fill="currentColor"/>
            </svg>
          </div>
          <div class="card-face">
            <svg class="crown" viewBox="0 0 160 120">
              <defs>
                <linearGradient id="crown-gold" x2=".25" y2="1">
                  <stop stop-color="#fff2ae"/>
                  <stop offset=".5" stop-color="#f4c457"/>
                  <stop offset="1" stop-color="#be7523"/>
                </linearGradient>
              </defs>
              <g stroke="#7b451c" stroke-width="3" stroke-linejoin="round" fill="url(#crown-gold)">
                <path d="M14 36 49 61 80 14 111 61 146 36 129 91Q80 81 31 91Z"/>
                <path d="M33 97Q80 87 127 97L125 109Q80 100 35 109Z"/>
                <circle cx="14" cy="34" r="7"/><circle cx="80" cy="13" r="8"/><circle cx="146" cy="34" r="7"/>
                <path d="M80 44 91 60 80 76 69 60Z" fill="#913821"/>
              </g>
              <path d="M80 48 87 60H80Z" fill="#ffb883"/>
              <path d="M22 47 39 72 49 68 36 83ZM138 47 121 72 111 68 124 83Z" fill="#ffe69a"/>
            </svg>
          </div>
        </div>
      </div>
      <p class="eyebrow">本局胜者</p>
      <h1><bdi>{{ winner }}</bdi></h1>
    </section>
  </main>
</template>

<style scoped>
.victory-page {
  position: fixed;
  inset: 0;
  z-index: 6;
  display: flex;
  padding: 24px 16px;
  overflow: auto;
  background: radial-gradient(ellipse at 50% 43%, #432913, #20150e 44%, #0e0906 80%);
}

.victory-scene {
  width: min(100%, 840px);
  margin: auto;
  display: grid;
  justify-items: center;
  text-align: center;
  animation: victory-scene 4.8s ease-in-out both;
}

.award {
  position: relative;
  width: clamp(94px, min(38vw, 26vh), 196px);
  aspect-ratio: 5 / 7;
  perspective: 900px;
  margin-bottom: clamp(24px, 5vh, 46px);
}

.rays {
  position: absolute;
  inset: -55% max(-97%, 50% - 50vw);
  background: repeating-conic-gradient(#f8c55940 0deg, transparent 4deg 12deg);
  mask-image: radial-gradient(circle, black 12%, transparent 69%);
  animation: illuminate 1.3s 1.45s ease-out both;
}

.victory-card {
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  transform: rotateY(180deg);
  animation: turn-card 1.65s cubic-bezier(.3, .05, .2, 1) both;
}

.victory-card > div {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  backface-visibility: hidden;
  border: 3px solid var(--bright);
  border-radius: 8%;
  box-shadow: 0 16px 36px #09050299, 0 0 32px #d9a44133;
}

.victory-card > div::before {
  content: '';
  position: absolute;
  inset: 5.5% 7.5%;
  border: 1px solid currentColor;
  border-radius: 5%;
}

.victory-card .card-back {
  color: var(--gold);
  background: repeating-linear-gradient(135deg, #532c22 0 5px, #623428 5px 10px);
}

.card-back svg { width: 62% }
.victory-card .card-face {
  color: #af7b31;
  background: radial-gradient(ellipse, #fff9e5, #f3e7cf 66%, #e4c58a);
  transform: rotateY(180deg);
}

.card-face::after {
  content: '';
  position: absolute;
  inset: 14% 0;
  background: currentColor;
  clip-path: polygon(50% 0, 53% 3%, 50% 6%, 47% 3%, 50% 0, 50% 94%, 53% 97%, 50% 100%, 47% 97%, 50% 94%);
}

.crown {
  width: 73%;
  filter: drop-shadow(0 5px 3px #84420d3b);
  animation: crown-drop .86s 1.38s ease-out both;
}

.victory-scene p {
  display: flex;
  align-items: center;
  gap: 16px;
  padding-left: 4px;
  font-size: clamp(15px, 2.5vw, 19px);
  animation: name-in .65s 1.85s ease-out both;
}

.victory-scene p::before, .victory-scene p::after {
  content: '';
  width: clamp(44px, 14vw, 104px);
  height: 1px;
  background: linear-gradient(to right, transparent, var(--gold));
}

.victory-scene p::after { transform: rotate(180deg) }
.victory-scene h1 {
  max-width: 100%;
  min-width: 0;
  margin-top: 12px;
  color: #ffe3a0;
  text-shadow: 0 0 28px #e8b94f55;
  font-size: clamp(34px, 8vw, 64px);
  overflow-wrap: anywhere;
  text-wrap: balance;
  animation: name-in .78s 2.08s ease-out both;
}

@keyframes victory-scene {
  0%, 100% { opacity: 0 }
  9%, 91% { opacity: 1 }
}

@keyframes turn-card {
  0% { transform: translateY(32px) scale(.8) rotate(-7deg) }
  35% { transform: none }
  100% { transform: rotateY(180deg) }
}

@keyframes crown-drop {
  0% { opacity: 0; transform: translateY(-145%) rotate(-9deg) }
  30% { opacity: 1 }
  64% { transform: translateY(6%) rotate(2deg) }
  82% { transform: translateY(-3%) }
  100% { opacity: 1; transform: none }
}

@keyframes illuminate {
  from { opacity: 0; transform: scale(.65) rotate(-10deg) }
  to { opacity: 1; transform: none }
}

@keyframes name-in {
  from { opacity: 0; transform: translateY(14px) }
  to { opacity: 1; transform: none }
}

@media (max-height: 420px) {
  .victory-page { padding-block: 12px }
  .award { margin-bottom: 14px }
  .victory-scene h1 { font-size: clamp(24px, 9vh, 36px); margin-top: 6px }
}

@media (prefers-reduced-motion: reduce) {
  .victory-scene { animation-duration: 2.5s }
  .victory-card, .rays, .crown, .victory-scene p, .victory-scene h1 { animation: none }
}
</style>
