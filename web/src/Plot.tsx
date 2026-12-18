import { useLayoutEffect, useRef, useState } from 'react'
import type { PointerEvent } from 'react'
import type { Axis, Chamber, LabEvent, Mark, Panel, Range, Sample, Series } from './simulation.ts'

export type GraphOptions = { gridX: boolean; gridY: boolean; marks: boolean; events: boolean; legends: boolean; seconds: boolean; values: boolean }
type Gesture = { kind: 'mark' | 'trim' | 'zoom'; x: number; y: number; toX: number; toY: number }
type Props = {
  panel: Panel; label: string; axes: [Axis, Axis]; samples: Sample[]; timeRange: Range
  events: LabEvent[]; marks: Mark[]; options: GraphOptions; visible: Record<Series, boolean>
  active: boolean; series: Series; mode: 'mark' | 'zoom'; calibrate?: (value: number) => number
  onSelect: (series?: Series) => void; onScale: () => void
  onEditMark: (mark: Mark) => void; onEditEvent: (event: LabEvent) => void
  onEventAt: (time: number, chamber: Chamber) => void
  onMark: (range: Range, trim: boolean) => void
  onZoom: (time: Range | null, y1?: Range, y2?: Range) => void
}

function ticks([min, max]: Range, count: number) {
  const rough = (max - min) / count
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = ([1, 2, 2.5, 5, 10].find(value => value * power >= rough) ?? 10) * power
  return Array.from({ length: Math.max(0, Math.floor((max - Math.ceil(min / step) * step) / step + 1.00001)) },
    (_, index) => Number(((Math.ceil(min / step) + index) * step).toPrecision(10)))
}

function timeLabel(time: number, seconds: boolean) {
  const whole = Math.round(time)
  const min = Math.floor(whole / 60)
  const sub = String(whole % 60).padStart(2, '0')
  return seconds ? `${min}:${sub}` : `${Math.floor(min / 60)}:${String(min % 60).padStart(2, '0')}`
}

export default function Plot(p: Props) {
  const [size, setSize] = useState({ width: 1120, height: 300 })
  const svg = useRef<SVGSVGElement>(null)
  const [gesture, setGesture] = useState<Gesture | null>(null)
  useLayoutEffect(() => {
    const resize = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect
      if (width && height) setSize({ width, height })
    })
    if (svg.current) resize.observe(svg.current)
    return () => resize.disconnect()
  }, [])

  const { width, height } = size
  const left = width < 650 ? 57 : 75
  const right = width - (width < 650 ? 73 : 117)
  const top = 13
  const bottom = height - 43
  const graphHeight = Math.max(30, bottom - top)
  const graphWidth = Math.max(30, right - left)
  const [start, end] = p.timeRange
  const x = (time: number) => left + (time - start) * graphWidth / (end - start)
  const y = (value: number, series: number) => {
    const [min, max] = p.axes[series].range
    return bottom - (value - min) * graphHeight / (max - min)
  }
  const toTime = (px: number) => start + (px - left) * (end - start) / graphWidth
  const toValue = (py: number, series: number) => {
    const [min, max] = p.axes[series].range
    return min + (bottom - py) * (max - min) / graphHeight
  }
  const channel = p.panel === 'A' ? 1 : p.panel === 'B' ? 2 : 3
  const color = p.panel === 'system' ? ['#d62522', '#26892a'] : ['#1515de', '#f00000']
  const valueAt = (sample: Sample, index: number) => {
    const value = sample[channel]?.[index] ?? null
    return value !== null && p.calibrate && index === 0 ? p.calibrate(value) : value
  }
  function path(index: number) {
    let penDown = false
    let result = ''
    for (const sample of p.samples) {
      if (sample[0] < start - 4) continue
      if (sample[0] > end + 4) break
      const value = valueAt(sample, index)
      if (value === null) {
        penDown = false
        continue
      }
      result += `${penDown ? 'L' : 'M'}${x(sample[0]).toFixed(1)} ${y(value, index).toFixed(1)}`
      penDown = true
    }
    return result
  }

  function point(event: PointerEvent<SVGElement>) {
    const rect = svg.current!.getBoundingClientRect()
    return [Math.max(left, Math.min(right, event.clientX - rect.left)), Math.max(top, Math.min(bottom, event.clientY - rect.top))]
  }
  function pointerDown(event: PointerEvent<SVGRectElement>) {
    p.onSelect()
    const [px, py] = point(event)
    if (event.ctrlKey && event.button === 0 && p.panel !== 'system') {
      p.onEventAt(toTime(px), p.panel)
      return
    }
    if (!event.shiftKey || (p.panel === 'system' && p.mode === 'mark') || event.button > 2 || event.button === 1) return
    if (p.mode === 'zoom' && event.button !== 0) return
    const kind = p.mode === 'zoom' ? 'zoom' : event.button === 2 ? 'trim' : 'mark'
    event.preventDefault()
    event.currentTarget.setPointerCapture(event.pointerId)
    setGesture({ kind, x: px, y: py, toX: px, toY: py })
  }
  function pointerUp(event: PointerEvent<SVGRectElement>) {
    if (!gesture) return
    const [px, py] = point(event)
    setGesture(null)
    const range: Range = [toTime(Math.min(gesture.x, px)), toTime(Math.max(gesture.x, px))]
    if (gesture.kind === 'zoom' && px < gesture.x - 4) {
      p.onZoom(null)
    } else if (gesture.kind === 'zoom' && px > gesture.x + 4) {
      const yRange = (index: number): Range => [toValue(Math.max(py, gesture.y), index), toValue(Math.min(py, gesture.y), index)]
      const includeY = Math.abs(py - gesture.y) > 5
      p.onZoom(range, includeY ? yRange(0) : undefined, includeY ? yRange(1) : undefined)
    } else if (gesture.kind !== 'zoom') {
      p.onMark(range, gesture.kind === 'trim')
    }
  }

  const timeStep = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1200, 1800, 3600].find(step => step >= (end - start) / 8) ?? 7200
  const showSeconds = p.options.seconds || timeStep < 60
  const timeTicks = Array.from({ length: Math.max(0, Math.floor(end / timeStep) - Math.ceil(start / timeStep) + 1) },
    (_, index) => (Math.ceil(start / timeStep) + index) * timeStep)
  const primaryTicks = ticks(p.axes[0].range, Math.max(2, Math.floor(graphHeight / 54)))
  const secondaryTicks = ticks(p.axes[1].range, Math.max(2, Math.floor(graphHeight / 54)))
  const clipId = `plot-clip-${p.panel}`
  const labelEnds = [-Infinity, -Infinity, -Infinity]
  const eventLabels = p.options.events ? p.events.filter(event => event.time >= start && event.time <= end).map(event => {
    const halfWidth = Math.max(8, event.label.length * 2.8)
    const px = Math.min(right - halfWidth, Math.max(left + halfWidth, x(event.time)))
    const lane = labelEnds.findIndex(labelEnd => labelEnd < px - halfWidth - 3)
    const row = lane === -1 ? labelEnds.indexOf(Math.min(...labelEnds)) : lane
    labelEnds[row] = px + halfWidth
    return { event, px, row }
  }) : []

  return <section className={`graph ${p.active ? 'active' : ''}`} aria-label={p.label}>
    <svg ref={svg} width="100%" height="100%" aria-label={p.label}>
      <defs><clipPath id={clipId}><rect x={left} y={top} width={graphWidth} height={graphHeight} /></clipPath></defs>
      <rect className="plot-paper" x={left} y={top} width={graphWidth} height={graphHeight} />
      {timeTicks.map(time => <g key={time}>
        {p.options.gridX && <line className="gridline" x1={x(time)} x2={x(time)} y1={top} y2={bottom} />}
        <path className="tick" d={`M${x(time)} ${bottom}v5`} />
        <text x={x(time)} y={bottom + 20} textAnchor="middle">{timeLabel(time, showSeconds)}</text>
      </g>)}
      {primaryTicks.map(value => <g key={value}>
        {p.options.gridY && <line className="gridline" x1={left} x2={right} y1={y(value, 0)} y2={y(value, 0)} />}
        <path className="tick" d={`M${left - 5} ${y(value, 0)}h5`} />
        <text x={left - 8} y={y(value, 0) + 4} textAnchor="end">{value}</text>
      </g>)}
      {secondaryTicks.map(value => <g key={value}>
        <path className="tick" d={`M${right} ${y(value, 1)}h5`} />
        <text x={right + 8} y={y(value, 1) + 4}>{value}</text>
      </g>)}
      {p.axes.map((axis, index) => <text key={axis.title} className="axis-title" onClick={p.onScale}
        transform={`translate(${index === 0 ? 17 : right + (width < 650 ? 47 : 62)},${top + graphHeight / 2}) rotate(${index === 0 ? -90 : 90})`} textAnchor="middle">
        {axis.title} [{axis.unit}]
      </text>)}
      <text className="axis-title" x={left + graphWidth / 2} y={bottom + 36} textAnchor="middle" onClick={p.onScale}>
        {showSeconds ? 'Time [min:s]' : 'Time [h:min]'} · {p.label}
      </text>
      <g clipPath={`url(#${clipId})`}>
        {p.options.events && p.events.map(event => <line key={event.id} className="event-line" x1={x(event.time)} x2={x(event.time)} y1={top} y2={bottom} />)}
        {p.visible.y1 && <path className="trace" d={path(0)} stroke={color[0]} />}
        {p.visible.y2 && <path className="trace trace-flux" d={path(1)} stroke={color[1]} />}
      </g>
      <rect className="plot-frame" data-testid={`plot-${p.panel}`} x={left} y={top} width={graphWidth} height={graphHeight}
        onPointerDown={pointerDown} onPointerUp={pointerUp}
        onPointerMove={event => {
          if (gesture) {
            const [toX, toY] = point(event)
            setGesture({ ...gesture, toX, toY })
          }
        }} onPointerCancel={() => setGesture(null)} onContextMenu={event => { if (event.shiftKey) event.preventDefault() }} />
      {eventLabels.map(({ event, px, row }) =>
        <text key={event.id} className="event-label" x={px} y={top + 12 + row * 12}
          textAnchor="middle" onClick={() => p.onEditEvent(event)}><title>{event.label}{event.notes ? ` · ${event.notes}` : ''}</title>{event.label}</text>)}
      {p.options.marks && p.marks.filter(mark => mark.end >= start && mark.start <= end && p.visible[mark.series]).map(mark => {
        const topY = mark.series === 'y1' ? top + 27 : bottom - 10
        const x1 = x(Math.max(start, mark.start))
        const x2 = x(Math.min(end, mark.end))
        return <g key={mark.id} className="mark-bar" onClick={() => p.onEditMark(mark)}>
          <title>{mark.name}</title>
          <path stroke={mark.series === 'y1' ? color[0] : color[1]} d={`M${x1} ${topY}H${x2}M${x1} ${topY - 4}v8M${x2} ${topY - 4}v8`} />
          <text x={(x1 + x2) / 2} y={topY - 5} textAnchor="middle">{mark.name}</text>
        </g>
      })}
      {gesture && <rect className={`selection ${gesture.kind}`} x={Math.min(gesture.x, gesture.toX)}
        y={gesture.kind === 'zoom' ? Math.min(gesture.y, gesture.toY) : top}
        width={Math.abs(gesture.toX - gesture.x)} height={gesture.kind === 'zoom' ? Math.abs(gesture.toY - gesture.y) : graphHeight} />}
      {p.options.values && p.samples.length > 0 && <text className="event-label values" x={right - 8} y={top + 28} textAnchor="end">
        {p.axes.map((axis, i) => `${valueAt(p.samples.at(-1)!, i)?.toFixed(2) ?? '—'} ${axis.unit}`).join(' / ')}
      </text>}
    </svg>
    {p.options.legends && <div className="legend" aria-label={`Curvas de ${p.label}`}>
      {(['y1', 'y2'] as const).map((series, index) => <button key={series} type="button" data-series={series}
        aria-label={`Seleccionar ${p.label} ${series.toUpperCase()}`} title={p.axes[index].title}
        disabled={!p.visible[series]} aria-pressed={p.active && p.series === series} onClick={() => p.onSelect(series)}>{series.toUpperCase()}</button>)}
    </div>}
  </section>
}
