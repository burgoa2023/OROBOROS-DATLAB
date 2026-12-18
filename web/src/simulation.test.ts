import assert from 'node:assert/strict'
import { test } from 'node:test'
import { addSubstrate, advance, calibrationAir, calibrationSamples, createRun, experimentDuration, fitCalibration, markValues, statistics, trimMark } from './simulation.ts'
import type { Mark, Targets } from './simulation.ts'

const targets: Targets = {
  A: { initialOxygen: 180, flux: [7, 12, 36] },
  B: { initialOxygen: 186, flux: [9, 13, 31] },
}

test('batched ticks produce identical samples and stop at the case duration', () => {
  const start = addSubstrate(createRun(targets), 'Both', 'Malato', 'm')!
  let everySecond = start
  for (let i = 0; i < 100; i++) everySecond = advance(everySecond, 1, targets)
  assert.deepEqual(advance(start, 100, targets), everySecond)
  assert.equal(advance(start, experimentDuration + 10, targets).samples.at(-1)![0], experimentDuration)
})

test('ADP affects only its chamber after the actual action time', () => {
  const start = addSubstrate(createRun(targets), 'A', 'Malato', 'm')!
  const t10 = advance(start, 10, targets)
  const early = advance(addSubstrate(t10, 'A', 'ADP', 'early')!, 20, targets)
  const t20 = advance(t10, 10, targets)
  const late = advance(addSubstrate(t20, 'A', 'ADP', 'late')!, 10, targets)
  assert.equal(early.events[1].time, 10)
  assert.equal(late.events[1].time, 20)
  assert.deepEqual(early.samples.slice(0, 11), late.samples.slice(0, 11))
  assert.ok(early.samples[11][1][1]! > late.samples[11][1][1]!)
  assert.ok(early.samples.at(-1)![1][0]! < late.samples.at(-1)![1][0]!)
  assert.deepEqual(early.samples.map(row => row[2]), late.samples.map(row => row[2]))
  assert.equal(addSubstrate(t10, 'Both', 'ADP', 'invalid'), null)
})

const mark = (name: string, start: number, end: number): Mark => ({ id: name, name, chamber: 'A', series: 'y1', start, end })

test('mark statistics include endpoints and trimming keeps only sampled intervals', () => {
  const run = advance(createRun(targets), 10, targets)
  const interval = mark('01', 2, 9)
  const stats = statistics(markValues(run.samples, { ...interval, series: 'y2' }))!
  assert.equal(stats.count, 8)
  assert.equal(stats.median, 7)
  assert.equal(stats.average, 7)
  assert.deepEqual(trimMark(interval, [5, 6], run.samples.map(row => row[0])).map(item => [item.start, item.end]), [[2, 4], [7, 9]])
})

test('two-point calibration maps both sensor medians and rejects invalid references', () => {
  const air = mark('R1', 95, 130)
  const zero = mark('R0', 330, 380)
  for (const chamber of ['A', 'B'] as const) {
    const result = fitCalibration(calibrationSamples, { ...air, chamber }, { ...zero, chamber }, calibrationAir[chamber])!
    assert.ok(Math.abs(result.zero * result.gain + result.offset) < 1e-9)
    assert.ok(Math.abs(result.air * result.gain + result.offset - calibrationAir[chamber]) < 1e-9)
  }
  assert.equal(fitCalibration(calibrationSamples, air, air, calibrationAir.A), null)
  assert.equal(fitCalibration(calibrationSamples, zero, air, calibrationAir.A), null)
  assert.equal(fitCalibration(calibrationSamples, air, { ...zero, chamber: 'B' }, calibrationAir.A), null)
})
