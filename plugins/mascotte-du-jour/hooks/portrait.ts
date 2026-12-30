// La mini-mascotte en caractères : au-dessus d'une demande de permission ou d'une
// question, la bande est masquée et ces dialogues n'acceptent pas de Raster.

import { activityAnim } from './activities'
import { Canvas } from './canvas'
import { setMini } from './clawd'
import { STAGE_H, type Theme } from './themes/theme'

export type Run = { text: string; color?: string; backgroundColor?: string }

const WIDTH = 34
const ROWS = 5
// L'instant de l'image fixe : bras levé, yeux ouverts.
const AT = 0.45

const hex = (color: number) => `#${color.toString(16).padStart(6, '0')}`

export function portrait(theme: Theme): Run[][] {
  const canvas = new Canvas(WIDTH, STAGE_H)
  setMini(true)
  activityAnim('attente', theme).draw(canvas, AT)
  setMini(false)
  const { px } = canvas.cropped(STAGE_H - ROWS * 2, ROWS * 2)
  return Array.from({ length: ROWS }, (_, row) => {
    const runs: Run[] = []
    for (let x = 0; x < WIDTH; x++) {
      const top = px[row * 2 * WIDTH + x]!
      const bottom = px[(row * 2 + 1) * WIDTH + x]!
      // Négatif : un pixel vide, qui laisse voir le fond du terminal.
      const cell: Run =
        top >= 0
          ? { text: '▀', color: hex(top), ...(bottom >= 0 && { backgroundColor: hex(bottom) }) }
          : bottom >= 0
            ? { text: '▄', color: hex(bottom) }
            : { text: ' ' }
      const last = runs[runs.length - 1]
      if (last && last.text[0] === cell.text && last.color === cell.color && last.backgroundColor === cell.backgroundColor) last.text += cell.text
      else runs.push(cell)
    }
    return runs
  })
}
