export const chambers = ['A', 'B'] as const
export type Chamber = typeof chambers[number]
export type Scope = Chamber | 'Both'
export type Series = 'y1' | 'y2'
export type Panel = Chamber | 'system'
export type Pair = [number | null, number | null]
export type Sample = [number, Pair, Pair, Pair?]
export type LabEvent = { id: string; time: number; scope: Scope; label: string; notes?: string }
export type Mark = { id: string; chamber: Chamber; series: Series; start: number; end: number; name: string }
export type Range = [number, number]
export type Axis = { title: string; unit: string; range: Range }
export type Targets = Record<Chamber, { initialOxygen: number; flux: [number, number, number] }>
export type Recording = {
  id: string; title: string; source: string; duration: number; instrument?: string
  synthetic?: boolean
  axes: [Axis, Axis]; samples: Sample[]; events: LabEvent[]
}
export type Run = { samples: Sample[]; stages: Record<Chamber, number>; events: LabEvent[] }
export type Calibration = { zero: number; air: number; cAir: number; gain: number; offset: number }

export const experimentDuration = 900
export const calibrationDuration = 420
export const calibrationAir: Record<Chamber, number> = { A: 164.5, B: 164.5 }

export function createRun(targets: Targets): Run {
  return {
    samples: [[0, [targets.A.initialOxygen, targets.A.flux[0]], [targets.B.initialOxygen, targets.B.flux[0]]]],
    stages: { A: 0, B: 0 },
    events: [],
  }
}

export function advance(run: Run, seconds: number, targets: Targets): Run {
  const samples = run.samples.slice()
  const end = Math.min(experimentDuration, samples.at(-1)![0] + seconds)
  const response = 1 - Math.exp(-1 / 12)
  while (samples.at(-1)![0] < end) {
    const [time, a, b] = samples.at(-1)!
    const next = (chamber: Chamber, [oxygen, flux]: Pair): Pair => {
      const previous = flux!
      const nextFlux = previous + (targets[chamber].flux[run.stages[chamber]] - previous) * response
      const remaining = Math.max(0, oxygen! - (previous + nextFlux) / 2000)
      return [remaining, remaining > 0 ? nextFlux : 0]
    }
    samples.push([time + 1, next('A', a), next('B', b)])
  }
  return { ...run, samples }
}

export function addSubstrate(run: Run, scope: Scope, kind: 'Malato' | 'ADP', id: string): Run | null {
  const selected = scope === 'Both' ? chambers : [scope]
  const required = kind === 'Malato' ? 0 : 1
  const [time, a, b] = run.samples.at(-1)!
  if (time >= experimentDuration || selected.some(chamber =>
    run.stages[chamber] !== required || (chamber === 'A' ? a[0] : b[0]) === 0,
  )) return null
  const stages = { ...run.stages }
  selected.forEach(chamber => { stages[chamber] += 1 })
  return { ...run, stages, events: [...run.events, { id, time, scope, label: kind }] }
}

function sensor(time: number, chamber: Chamber): number {
  const shift = chamber === 'A' ? 0 : 8
  const zero = chamber === 'A' ? 0.045 : 0.053
  const air = chamber === 'A' ? 2.18 : 2.24
  const elapsed = time - shift
  const saturation = air - 0.075 * Math.exp(-time / 18)
  const closed = saturation - Math.max(0, Math.min(elapsed - 144, 66)) * 0.0004
  const airAtClose = air - 0.0264
  const baseline = elapsed < 210 ? closed : zero + (airAtClose - zero) * Math.exp(-(elapsed - 210) / 12)
  const noise = (Math.sin(time * 0.71) + Math.cos(time * 1.9)) * 0.0005
  return baseline + noise
}

export const calibrationSamples: Sample[] = Array.from({ length: calibrationDuration + 1 }, (_, time) => {
  const get = (chamber: Chamber): Pair => {
    const raw = sensor(time, chamber)
    const previous = sensor(Math.max(0, time - 4), chamber)
    return [raw, (previous - raw) * 1000 * calibrationAir[chamber] / (2.13 * Math.min(4, time || 1))]
  }
  const system: Pair = [37 - 1.3 * Math.exp(-time / 40), 22 + 15 * Math.exp(-time / 49)]
  return [time, get('A'), get('B'), system]
})

export const calibrationEvents: LabEvent[] = [
  { id: 'open', time: 0, scope: 'Both', label: 'Open', notes: 'Cámaras abiertas para alcanzar el equilibrio con aire.' },
  { id: 'closeA', time: 144, scope: 'A', label: 'Close' },
  { id: 'closeB', time: 152, scope: 'B', label: 'Close' },
  { id: 'zeroA', time: 210, scope: 'A', label: 'Zero' },
  { id: 'zeroB', time: 218, scope: 'B', label: 'Zero' },
]

export function statistics(values: number[]) {
  if (!values.length) return null
  const sorted = values.slice().sort((a, b) => a - b)
  const middle = Math.floor(sorted.length / 2)
  const average = values.reduce((total, value) => total + value, 0) / values.length
  return {
    count: sorted.length,
    median: sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2,
    average,
    deviation: values.length > 1 ? Math.sqrt(values.reduce((sum, value) => sum + (value - average) ** 2, 0) / (values.length - 1)) : null,
    minimum: sorted[0],
    maximum: sorted.at(-1)!,
  }
}

export function markValues(samples: Sample[], mark: Mark): number[] {
  const channel = mark.chamber === 'A' ? 1 : 2
  const series = mark.series === 'y1' ? 0 : 1
  return samples.flatMap(sample => {
    const value = sample[channel][series]
    return sample[0] >= mark.start && sample[0] <= mark.end && value !== null ? [value] : []
  })
}

export function fitCalibration(samples: Sample[], air: Mark, zero: Mark, cAir: number): Calibration | null {
  if (air.chamber !== zero.chamber || air.series !== 'y1' || zero.series !== 'y1' ||
    !(air.end < zero.start || zero.end < air.start)) return null
  const r1 = statistics(markValues(samples, air))
  const r0 = statistics(markValues(samples, zero))
  if (!r1 || !r0 || r1.count < 2 || r0.count < 2 || r1.median - r0.median < 0.05 ||
    r1.maximum - r1.minimum > 0.03 || r0.maximum - r0.minimum > 0.03) return null
  const gain = cAir / (r1.median - r0.median)
  return { air: r1.median, zero: r0.median, cAir, gain, offset: -gain * r0.median }
}

export function trimMark(mark: Mark, range: Range, times: number[]): Mark[] {
  if (range[1] < mark.start || range[0] > mark.end) return [mark]
  const start = times.find(time => time >= mark.start && time < range[0])
  const leftEnd = times.findLast(time => time <= mark.end && time < range[0])
  const rightStart = times.find(time => time >= mark.start && time > range[1])
  const end = times.findLast(time => time <= mark.end && time > range[1])
  const remaining: Mark[] = []
  if (start !== undefined && leftEnd !== undefined && start < leftEnd) remaining.push({ ...mark, start, end: leftEnd })
  if (rightStart !== undefined && end !== undefined && rightStart < end) {
    remaining.push({ ...mark, id: remaining.length ? `${mark.id}-${rightStart}` : mark.id, start: rightStart, end })
  }
  return remaining
}

export function clock(time: number): string {
  const sec = Math.max(0, Math.round(time))
  return [Math.floor(sec / 3600), Math.floor(sec / 60) % 60, sec % 60]
    .map(unit => String(unit).padStart(2, '0')).join(':')
}
