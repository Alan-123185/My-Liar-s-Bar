<script setup lang="ts">
import { computed, ref, watchPostEffect } from 'vue'
import { faces, type RoundIntro } from './game'

defineProps<{ intro: RoundIntro }>()
const emit = defineEmits<{ finish: [] }>()

const stages = [
  { name: 'number', duration: 920, reducedDuration: 500 },
  { name: 'target', duration: 1500, reducedDuration: 950 },
  { name: 'deal', duration: 1550, reducedDuration: 550 },
] as const
const step = ref(0)
const stage = computed(() => stages[step.value]!)
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')

watchPostEffect(onCleanup => {
  const { duration, reducedDuration } = stage.value
  let timer: number

  function stopWaitingForFrame() {
    window.cancelAnimationFrame(frame)
    document.removeEventListener('visibilitychange', startTimer)
  }

  function startTimer() {
    stopWaitingForFrame()
    timer = window.setTimeout(() => {
      if (step.value === stages.length - 1) emit('finish')
      else step.value++
    }, reducedMotion.matches ? reducedDuration : duration)
  }

  // 每个画面等到首帧再计时。后台标签页可能暂停绘制，沿用原来的定时推进。
  const frame = window.requestAnimationFrame(startTimer)
  if (document.hidden) startTimer()
  else document.addEventListener('visibilitychange', startTimer)

  onCleanup(() => {
    stopWaitingForFrame()
    window.clearTimeout(timer)
  })
})
</script>

<template>
  <div class="round-opening" role="status" aria-atomic="true">
    <div v-if="stage.name === 'number'" class="opening-banner">
      <h2>第 {{ intro.number }} 轮</h2>
    </div>

    <section v-else-if="stage.name === 'target'" class="opening-target panel">
      <h2>本轮指定牌</h2>
      <div class="target-flip-frame">
        <div class="target-flip">
          <span class="card-back opening-back" aria-hidden="true"></span>
          <div class="card-face opening-target-face" :class="{ magic: intro.target === 0 }">
            <b aria-hidden="true">{{ faces[intro.target].face }}</b>
            <span>{{ faces[intro.target].name }}</span>
          </div>
        </div>
      </div>
    </section>

    <section v-else class="opening-deal">
      <h2>正在发牌</h2>
      <div class="opening-deck card-back opening-back" aria-hidden="true"></div>
      <div class="deal-slots" aria-hidden="true">
        <div v-for="n in intro.handCount" :key="n" class="deal-slot">
          <i class="card-back opening-back flying-card" :style="{
            '--offset': (intro.handCount + 1) / 2 - n,
            animationDelay: (n - 1) * 165 + 'ms',
          }"></i>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.round-opening {
  position: fixed;
  inset: 0;
  z-index: 6;
  display: grid;
  place-items: center;
  overflow: auto;
  padding: 16px;
  background: radial-gradient(ellipse at 50% 42%, #291b11f5, #0e0906f5 72%);
  backdrop-filter: blur(3px);
  text-align: center;
  animation: overlay-in .2s ease-out;
}

.round-opening h2 {
  font: 700 clamp(25px, 5vw, 36px)/1.25 var(--serif);
  letter-spacing: .08em;
  color: var(--bright);
}

.opening-banner {
  position: relative;
  width: min(100%, 440px);
  padding: 25px 16px;
  border-block: 1px solid var(--gold);
  background: linear-gradient(90deg, transparent, var(--panel) 24% 76%, transparent);
  box-shadow: 0 12px 40px #0e090669;
  animation: round-pop .5s cubic-bezier(.17, .8, .24, 1.18) both;
}

.opening-banner h2 { font-size: clamp(43px, 11vw, 72px); letter-spacing: .13em }

.opening-target, .opening-deal {
  display: grid;
  justify-items: center;
  gap: clamp(12px, 3vh, 24px);
  padding: clamp(18px, 4vh, 38px) clamp(16px, 6vw, 48px);
  animation: panel-in .3s ease-out both;
}

.opening-target { width: min(100%, 380px); border-color: var(--edge) }

.target-flip-frame {
  width: clamp(86px, 29vw, 120px);
  aspect-ratio: 5 / 7;
  perspective: 680px;
}

.target-flip {
  position: relative;
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  animation: target-flip .74s .15s cubic-bezier(.32, .08, .18, 1) both;
}

.target-flip > * { position: absolute; inset: 0; backface-visibility: hidden }

.opening-target-face {
  flex-direction: column;
  gap: 10px;
  font-size: clamp(38px, 11vw, 62px);
  transform: rotateY(180deg);
  border-color: var(--bright);
  box-shadow: 0 9px 30px #0e09067d;
}

.opening-target-face span { font: 600 14px/1.3 'Microsoft YaHei', sans-serif }

.opening-back {
  position: relative;
  display: block;
  border-radius: 8px;
  background: repeating-linear-gradient(135deg, #532c22 0 4px, #623428 4px 8px);
  box-shadow: 0 4px 12px #0e090685;
}

.target-flip .opening-back { position: absolute }

.opening-back::before, .opening-back::after { content: ''; position: absolute }
.opening-back::before { inset: 9%; border: 1px solid #d9a44199; border-radius: 4px }
.opening-back::after {
  width: 27%;
  aspect-ratio: 1;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%) rotate(45deg);
  border: 1px solid var(--bright);
  background: #d9a44145;
}

.opening-deal {
  --card-width: clamp(36px, 11vw, 64px);
  --card-height: calc(var(--card-width) * 1.4);
  --slot-gap: clamp(5px, 2vw, 12px);
  --runway: clamp(12px, 4vh, 32px);
  width: min(100%, 540px);
  border: 5px solid #5a3a22;
  border-radius: 36px;
  background: radial-gradient(ellipse at top, #2a4e3f, #1d3b2f 80%);
  box-shadow: 0 18px 50px #0e090699, inset 0 0 52px #12261c99;
}

.opening-deck {
  width: var(--card-width);
  height: var(--card-height);
  box-shadow: 2px 3px #b78744, 4px 5px #532c22, 6px 8px 10px #0e09068c;
  margin-bottom: calc(var(--runway) - clamp(12px, 3vh, 24px));
}

.deal-slots { display: grid; grid-auto-flow: column; grid-auto-columns: var(--card-width); gap: var(--slot-gap) }
.deal-slot { position: relative; height: var(--card-height); border: 1px dashed #8ca19291; border-radius: 9px }
.flying-card {
  position: absolute;
  inset: -1px;
  animation: deal-from-deck .58s cubic-bezier(.17, .72, .31, 1) both;
}

@keyframes round-pop {
  from { opacity: 0; transform: scale(.78) translateY(12px) }
  to { opacity: 1; transform: none }
}

@keyframes target-flip {
  from { transform: rotateY(0) }
  to { transform: rotateY(180deg) }
}

@keyframes deal-from-deck {
  from {
    opacity: 0;
    transform: translate(
      calc(var(--offset) * (var(--card-width) + var(--slot-gap))),
      calc(-1 * (var(--card-height) + var(--runway)))
    ) rotate(calc(var(--offset) * -7deg));
  }
  18% { opacity: 1 }
  to { opacity: 1; transform: none }
}

@media (prefers-reduced-motion: reduce) {
  .round-opening, .opening-banner, .opening-target, .opening-deal, .target-flip, .flying-card { animation: none }
  .target-flip { transform: rotateY(180deg) }
}
</style>
