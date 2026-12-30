import type { On } from 'claude-code'
import { expect, mock, test } from 'claude-code/testing'

import { Canvas } from './canvas'
import { drawClawd } from './clawd'
import { gaugeBar, gaugeColor, withBackpack, withSweat } from './gauge'
import { withSeason } from './sky'
import { themeById } from './themes'
import { STAGE_H, STAGE_W } from './themes/theme'

const NOON = new Date(2026, 9, 4, 12).getTime()
const TODAY = { date: '2026-10-04', theme: 'pirate', phrase: 'À l’abordage !', isChosenByClaude: true }

const emptyBand = (on: On) =>
  on('ui.render', { component: 'AbovePrompt' }, ($, e) => {
    const { Box } = $.ui.resolve(e)
    return <Box />
  })

const band = {
  plugin: 'mascotte-du-jour',
  surface: 'terminal',
  component: 'AbovePrompt',
  requestId: 'band',
  props: { hasSurvey: false, isCollapsed: false, isWorking: true, maxRows: 20, bodyColumns: 120, scroll: { offset: 0, bodyRows: 19 }, view: {} },
} as const

const measure = (percent: number) => ({ context: { window: 200_000, percent }, rateLimits: [], cwd: '/tmp' })

test('pendant qu’on l’attend, la mascotte fait signe, puis reprend son activité', async ($, on) => {
  emptyBand(on)
  mock.clock(on, { now: NOON })
  mock.store(on, { daily: TODAY })
  on('session.state', (_$, e) => ({ status: e.status }))
  const drawing = await $.ui.mount(band)

  await $.session.state({ status: 'waiting', waitingFor: 'permission prompt' })
  expect(await drawing.find({ text: /✋ t’attend/ })).toBeDefined()

  await $.session.state({ status: 'busy' })
  expect(await drawing.find({ text: /t’attend/ })).toBeUndefined()

  await $.session.state({ status: 'waiting', waitingFor: 'dialog open' })
  expect(await drawing.find({ text: /t’attend/ })).toBeUndefined()
})

test('la jauge de contexte suit la mesure de la session', async ($, on) => {
  emptyBand(on)
  mock.clock(on, { now: NOON })
  mock.store(on, { daily: TODAY })
  on('session.measure', () => ({ changed: ['context'] }) as never)
  const drawing = await $.ui.mount(band)
  expect(await drawing.find({ text: /contexte/ })).toBeUndefined()

  await $.session.measure(measure(42))
  expect(await drawing.find({ text: /▰▰▱▱▱ contexte 42 %/ })).toBeDefined()
})

test('le sac se remplit et change de couleur', () => {
  expect([gaugeBar(0), gaugeBar(100), gaugeBar(130)]).toEqual(['▱▱▱▱▱', '▰▰▰▰▰', '▰▰▰▰▰'])
  expect([gaugeColor(59), gaugeColor(60), gaugeColor(80)]).toEqual([0x4ade80, 0xfbbf24, 0xef4444])
  const filled = (percent: number) => {
    const c = new Canvas(STAGE_W, STAGE_H)
    withBackpack(() => {}, percent)(c, 0)
    return c.px.filter(color => color === gaugeColor(percent)).length
  }
  expect([filled(0), filled(1), filled(50), filled(100)]).toEqual([0, 5, 15, 25])
})

test('au-dessus d’une permission ou d’une question, la mascotte fait signe', async ($, on) => {
  mock.clock(on, { now: NOON })
  mock.store(on, { daily: TODAY })
  for (const component of ['Ask', 'AskUserQuestion'] as const) {
    // Le moteur sous le plugin : le dialogue de Claude Code, tel quel.
    on('ui.render', { component }, () => ({ type: 'engine', ref: 0 }))
  }
  const ask = await $.ui.mount({ plugin: 'mascotte-du-jour', surface: 'terminal', component: 'Ask', requestId: 'site:ask:1', props: { tool: 'Bash', input: { command: 'ls' }, tool_use_id: '1' } })
  const question = await $.ui.mount({ plugin: 'mascotte-du-jour', surface: 'terminal', component: 'AskUserQuestion', requestId: 'q', props: { tool: 'AskUserQuestion', questions: [] } })

  for (const drawing of [ask, question]) {
    expect(await drawing.find({ text: /Claude t’attend/ })).toBeDefined()
    expect(await drawing.find({ text: /▀/ })).toBeDefined()
    expect(await drawing.find({ type: 'engine' })).toBeDefined()
  }
})

const pixels = (draw: (c: Canvas) => void) => {
  const c = new Canvas(STAGE_W, STAGE_H)
  draw(c)
  return c.px
}

test('elle sue à partir de 80 % de contexte, et seulement là', () => {
  const figure = (c: Canvas) => drawClawd(c, { x: 16, y: 4 })
  const sweaty = (percent: number) => pixels(c => withSweat(figure, percent)(c, 0.2)).filter(color => color === 0x38bdf8).length
  expect([sweaty(79), sweaty(80)]).toEqual([0, 2])
  // La sueur ne reste pas collée aux dessins suivants.
  expect(pixels(figure).filter(color => color === 0x38bdf8).length).toBe(0)
})

test('la saison ne se voit que dans les scènes en extérieur', () => {
  const drawn = (id: string, month: number) => pixels(c => withSeason(() => {}, themeById(id), month, 12)(c, 1)).filter(color => color >= 0).length
  for (const month of [1, 4, 7, 10]) expect(drawn('jardin', month)).toBeGreaterThan(0)
  expect([drawn('espace', 1), drawn('cuisine', 1), drawn('hiver', 1)]).toEqual([0, 0, 0])
})
