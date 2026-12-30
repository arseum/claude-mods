// La jauge de contexte : un petit sac à dos, au bord gauche de la scène, qui se
// remplit avec la fenêtre de contexte, et la même mesure en texte sous la ligne de suivi.

import { setSweat } from './clawd'
import type { Draw } from './themes/theme'
import { GROUND } from './themes/theme'

// À partir de là, le sac est rouge et le personnage sue.
export const FULL_AT = 80

// Vert tant qu'il reste de la place, orange à partir de 60 %, rouge à partir de 80 %.
export const gaugeColor = (percent: number) => (percent >= FULL_AT ? 0xef4444 : percent >= 60 ? 0xfbbf24 : 0x4ade80)

const BARS = 5
export const gaugeBar = (percent: number) => {
  const full = Math.min(BARS, Math.max(0, Math.round((percent / 100) * BARS)))
  return '▰'.repeat(full) + '▱'.repeat(BARS - full)
}

const STRAP = 0x78350f
const EMPTY_BAG = 0x44403c
const INSIDE = 5

// Le sac, dessiné par-dessus la scène ; rien tant que la mesure n'est pas connue.
export const withBackpack = (draw: Draw, percent: number | null): Draw => {
  if (percent === null) return draw
  return (c, t) => {
    draw(c, t)
    const top = GROUND - 8
    // La poignée, le contour, le fond vide : étroit, pour ne pas toucher le personnage.
    c.rect(2, top, 3, 1, STRAP)
    c.rect(1, top + 1, 5, 1, STRAP)
    c.rect(0, top + 2, 7, 6, STRAP)
    c.rect(1, top + 2, 5, INSIDE, EMPTY_BAG)
    // Le niveau : au moins une rangée dès que le contexte n'est plus vide.
    const rows = Math.min(INSIDE, Math.ceil((percent / 100) * INSIDE))
    if (rows > 0) c.rect(1, top + 2 + INSIDE - rows, 5, rows, gaugeColor(percent))
  }
}

export const withSweat = (draw: Draw, percent: number | null): Draw => {
  if (percent === null || percent < FULL_AT) return draw
  return (c, t) => {
    setSweat(t)
    draw(c, t)
    setSweat(null)
  }
}
