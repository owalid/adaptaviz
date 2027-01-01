<script setup>
import { computed, useId } from 'vue'

const props = defineProps({ crop: { type: Object, required: true } })
const uid = useId()

// All plates are 330 px wide. Anchor a point on the source at a position
// in the 124 × 102 vignette. A contour excludes neighbouring studies and text.
function detail([x, y], [left, top], scale, angle = 0, contour) {
  return {
    transform: `translate(${left} ${top}) rotate(${angle}) scale(${scale}) translate(${-x} ${-y})`,
    contour,
  }
}

function plate(format, height, tone, ...details) {
  return { format, height, tone, details }
}

// Public-domain editions and individual source records in docs/illustrations.md.
const plates = {
  'ble-tendre': plate(
    'jpg',
    496,
    'wheat',
    detail([88, 85], [42, 22], 0.34, 3, 'M50 72H130V379H50Z'),
    detail([239, 71], [98, 8], 0.38, 21, 'M202 60H277V379H202Z'),
  ),
  'ble-dur': plate(
    'jpg',
    496,
    'wheat',
    detail([95, 38], [37, 10], 0.27, -2, 'M20 33H190L137 225V423H25Z'),
    detail([241, 45], [93, 11], 0.29, 15, 'M201 40H287V423H201Z'),
  ),
  'ble-compact': plate(
    'jpg',
    496,
    'wheat',
    detail([90, 51], [34, 9], 0.36, -7, 'M30 37H172L128 271V395H30Z'),
    detail([240, 33], [95, 10], 0.375, 21, 'M194 29H310V395H194Z'),
  ),
  mais: plate(
    'jpg',
    554,
    'colour',
    detail(
      [265, 263],
      [62, 54],
      0.26,
      29,
      'M242 186L280 118L313 65L329 175L321 465L324 518H217L232 458L207 408L205 250Z',
    ),
  ),
  orge: plate(
    'jpg',
    536,
    'colour',
    detail(
      [196, 27],
      [45, 12],
      0.34,
      -8,
      'M170 33L244 6L230 323L217 399L171 305Z',
    ),
    detail([274, 65], [98, 7], 0.27, 16, 'M238 63H324V472H243Z'),
  ),
  seigle: plate(
    'jpg',
    535,
    'colour',
    detail(
      [58, 155],
      [61, 43],
      0.35,
      19,
      'M0 56L125 37L138 80L121 236L130 387L90 331L56 346L30 439H0Z',
    ),
  ),
  avoine: plate(
    'jpg',
    542,
    'vellum',
    detail(
      [165, 29],
      [83, 8],
      0.46,
      4,
      'M115 59L147 22H189L206 123L200 193L209 259H34L12 211L41 136L84 137L102 142L115 117L146 77L105 86Z',
    ),
  ),
  sorgho: plate(
    'jpg',
    534,
    'vellum',
    detail([167, 0], [74, 6], 0.39, 11, 'M0 0H330L231 274H0Z'),
  ),
  riz: plate(
    'jpg',
    432,
    'colour',
    detail(
      [268, 80],
      [95, 10],
      0.39,
      32,
      'M259 63L290 111L292 204L320 307L276 351L266 419H239L233 347L222 228Z',
    ),
  ),
  sarrasin: plate(
    'jpg',
    544,
    'colour',
    detail(
      [206, 41],
      [67, 13],
      0.49,
      7,
      'M161 21H312L306 115L219 127L204 170L206 245H118V112L183 105Z',
    ),
  ),
  soja: plate(
    'png',
    401,
    'ink',
    detail([161, 13], [54, 7], 0.37, 10, 'M99 2H328V395H12V189L94 156Z'),
  ),
  pois: plate(
    'jpg',
    525,
    'colour',
    detail(
      [152, 150],
      [62, 53],
      0.34,
      -12,
      'M0 0H165V97L214 116L297 86L328 115L302 222L206 237L271 368H13Z',
    ),
  ),
  'pois-chiche': plate(
    'png',
    495,
    'colour',
    detail([146, 16], [66, 14], 0.33, 8, 'M25 0H318V333H25Z'),
  ),
  feve: plate('png', 234, 'ink', detail([165, 119], [60, 53], 0.34, 6)),
  haricot: plate(
    'png',
    581,
    'ink',
    detail([72, 254], [61, 51], 0.22, 38, 'M4 0H138V326L88 470L55 519H4Z'),
  ),
  lentille: plate(
    'png',
    453,
    'ink',
    detail(
      [155, 94],
      [62, 50],
      0.35,
      -11,
      'M0 0H323V171L263 190L210 156L158 173L60 197L0 237Z',
    ),
  ),
  colza: plate(
    'jpg',
    406,
    'colour',
    detail(
      [233, 85],
      [84, 40],
      0.43,
      8,
      'M177 52L150 12L160 21L186 44L218 91L235 128L236 94L281 10L320 44L296 171L251 226L245 259H232L215 143Z',
    ),
    detail([31, 16], [31, 12], 0.52, -6, 'M4 0H61L123 113V201H4Z'),
  ),
  tournesol: plate(
    'jpg',
    450,
    'parchment',
    detail(
      [226, 138],
      [61, 49],
      0.48,
      5,
      'M164 43L246 55L247 73L275 69L324 78V252L160 261L139 147L162 120L153 103Z',
    ),
  ),
  lin: plate(
    'jpg',
    444,
    'colour',
    detail([193, 5], [63, 9], 0.58, 4, 'M122 0H272V233H189L179 151L120 109Z'),
  ),
  'pomme-de-terre': plate(
    'jpg',
    491,
    'parchment',
    detail([157, 326], [59, 49], 0.53, 1, 'M42 132H260L272 160V427H36Z'),
  ),
  carotte: plate(
    'png',
    343,
    'ink',
    detail([161, 148], [62, 53], 0.33, 0, 'M7 6H303V283H7Z'),
  ),
  tomate: plate(
    'jpg',
    448,
    'parchment',
    detail(
      [156, 337],
      [61, 51],
      0.4,
      8,
      'M43 251L71 231L121 236L154 237L208 232L205 239L207 289L255 301L295 320V428L241 433L183 427L113 434L76 443H30Z',
    ),
  ),
  oignon: plate('png', 414, 'ink', detail([164, 205], [61, 52], 0.24, 16)),
  epinard: plate('png', 244, 'ink', detail([165, 122], [61, 53], 0.34)),
  'chou-fleur': plate(
    'png',
    375,
    'ink',
    detail([165, 171], [62, 52], 0.285, 0, 'M0 0H330V329H0Z'),
  ),
  basilic: plate(
    'jpg',
    545,
    'colour',
    detail([144, 26], [72, 7], 0.27, 8, 'M0 0H240V421H0Z'),
  ),
}

const study = computed(() => plates[props.crop.id])
</script>

<template>
  <svg
    v-if="study"
    :key="crop.id"
    class="study"
    :class="study.tone"
    viewBox="0 0 124 102"
    :preserveAspectRatio="
      crop.id === 'pomme-de-terre' ? 'xMidYMin meet' : 'xMidYMax meet'
    "
    aria-hidden="true"
    focusable="false"
  >
    <g
      v-for="(frame, index) in study.details"
      :key="index"
      :transform="frame.transform"
    >
      <clipPath v-if="frame.contour" :id="`${uid}-study-${index}`">
        <path :d="frame.contour" />
      </clipPath>
      <image
        :href="`/botany/${crop.id}.${study.format}`"
        width="330"
        :height="study.height"
        :clip-path="frame.contour ? `url(#${uid}-study-${index})` : undefined"
      />
    </g>
  </svg>
</template>

<style scoped>
.study,
.study g {
  mix-blend-mode: multiply;
  pointer-events: none;
}
.colour image {
  filter: saturate(0.57);
}
.parchment image {
  filter: saturate(0.53) brightness(1.18) contrast(1.23);
}
.vellum image {
  filter: saturate(0.35) brightness(1.2) contrast(1.45);
}
.wheat image {
  filter: saturate(0.33) brightness(1.12) contrast(2.13);
}
.ink image {
  filter: sepia(0.22) hue-rotate(28deg) contrast(0.88) brightness(1.15);
}
</style>
