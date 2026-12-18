import { useEffect, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { calibrationAir, chambers, clock, fitCalibration, markValues, statistics } from './simulation.ts'
import type { Axis, Calibration, Chamber, LabEvent, Mark, Range, Sample, Scope, Series } from './simulation.ts'
import type { GraphOptions } from './Plot.tsx'

export function Window({ title, onClose, children, wide }: { title: string; children: ReactNode; onClose: () => void; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => { ref.current?.showModal() }, [])
  return <dialog ref={ref} className={wide ? 'window wide' : 'window'} aria-label={title}
    onCancel={event => { event.preventDefault(); onClose() }}>
    <header className="window-title"><span>{title}</span><button type="button" onClick={onClose} aria-label="Cerrar">×</button></header>
    <div className="window-body">{children}</div>
  </dialog>
}

export function EventForm({ event, close, save, remove }: { event: LabEvent; close: () => void; save: (event: LabEvent) => void; remove?: () => void }) {
  const [label, setLabel] = useState(event.label)
  const [notes, setNotes] = useState(event.notes ?? '')
  const [scope, setScope] = useState(event.scope)
  return <Window title={remove ? 'Event information' : 'Add event'} onClose={close}>
    <form onSubmit={e => { e.preventDefault(); if (label.trim()) save({ ...event, label: label.trim(), notes: notes.trim(), scope }) }}>
      <div className="form-grid">
        <label htmlFor="event-time">Time</label><output id="event-time">{clock(event.time)}</output>
        <label htmlFor="event-name">Name</label><input id="event-name" maxLength={10} required autoFocus value={label} onChange={e => setLabel(e.target.value)} />
        <label htmlFor="event-chamber">Chamber</label><select id="event-chamber" value={scope} onChange={e => setScope(e.target.value as Scope)}>
          <option value="A">A</option><option value="B">B</option><option value="Both">A + B</option>
        </select>
        <label htmlFor="event-comment">Comment</label><textarea id="event-comment" rows={3} value={notes} onChange={e => setNotes(e.target.value)} />
      </div>
      <div className="dialog-buttons">{remove && <button type="button" onClick={remove}>Delete event</button>}<button type="button" onClick={close}>Cancel</button><button type="submit">OK</button></div>
    </form>
  </Window>
}

export function MarkForm({ mark, save, remove, close }: { mark: Mark; save: (name: string) => void; remove: () => void; close: () => void }) {
  const [name, setName] = useState(mark.name)
  return <Window title="Mark information" onClose={close}>
    <form onSubmit={e => { e.preventDefault(); if (name.trim()) save(name.trim()) }}>
      <div className="form-grid">
        <label htmlFor="mark-name">Name</label><input id="mark-name" required maxLength={32} autoFocus value={name} onChange={e => setName(e.target.value)} />
        <span>Chamber / Plot</span><span>{mark.chamber} · {mark.series.toUpperCase()}</span>
        <span>Start / Stop</span><span>{clock(mark.start)} – {clock(mark.end)}</span>
      </div>
      <div className="dialog-buttons"><button type="button" onClick={remove}>Delete mark</button><button type="button" onClick={close}>Cancel</button><button type="submit">OK</button></div>
    </form>
  </Window>
}

export function StatisticsWindow({ marks, samples, chamber: initialChamber, series: initialSeries, axesFor, close }: {
  marks: Mark[]; samples: Sample[]; chamber: Chamber; series: Series; axesFor: (chamber: Chamber) => [Axis, Axis]; close: () => void
}) {
  const [chamber, setChamber] = useState(initialChamber)
  const [series, setSeries] = useState(initialSeries)
  const [sort, setSort] = useState('time')
  const [value, setValue] = useState<'median' | 'average' | 'deviation' | 'minimum' | 'maximum'>('median')
  const [notice, setNotice] = useState('')
  const columns = marks.filter(mark => mark.chamber === chamber && mark.series === series)
    .sort((a, b) => sort === 'time' ? a.start - b.start : a.name.localeCompare(b.name))
  const rows: string[][] = [
    ['Start', 'hh:mm:ss', ...columns.map(mark => clock(mark.start))],
    ['Stop', 'hh:mm:ss', ...columns.map(mark => clock(mark.end))],
    ['N Points', '', ...columns.map(mark => String(markValues(samples, mark).length))],
    ...chambers.flatMap(channel => axesFor(channel).map((axis, index) => [axis.title, axis.unit, ...columns.map(mark => {
      const result = statistics(markValues(samples, { ...mark, chamber: channel, series: index === 0 ? 'y1' : 'y2' }))
      return result?.[value]?.toFixed(4) ?? '—'
    })])),
  ]
  const headers = ['Plot', 'Unit', ...columns.map(mark => mark.name)]
  async function copy() {
    try {
      await navigator.clipboard.writeText([headers, ...rows].map(row => row.join('\t')).join('\n'))
      setNotice('Tabla copiada.')
    } catch {
      setNotice('Selecciona las celdas y usa Ctrl+C.')
    }
  }
  return <Window title="Mark statistics" onClose={close} wide>
    <div className="statistics-options">
      <label>Chamber<select value={chamber} onChange={e => setChamber(e.target.value as Chamber)}><option>A</option><option>B</option></select></label>
      <label>Plot for marks<select value={series} onChange={e => setSeries(e.target.value as Series)}>
        {axesFor(chamber).map((axis, index) => <option key={axis.title} value={index === 0 ? 'y1' : 'y2'}>{axis.title}</option>)}
      </select></label>
      <label>Select<select value={value} onChange={e => setValue(e.target.value as typeof value)}>
        <option value="median">Median</option><option value="average">Average</option><option value="deviation">Standard deviation</option><option value="minimum">Minimum</option><option value="maximum">Maximum</option>
      </select></label>
      <label>Sort by<select value={sort} onChange={e => setSort(e.target.value)}><option value="time">Time</option><option value="name">Mark name</option></select></label>
    </div>
    {columns.length ? <div className="table-scroll"><table><thead><tr>{headers.map((header, i) => <th key={i}>{header}</th>)}</tr></thead>
      <tbody>{rows.map(row => <tr key={row[0]}>{row.map((cell, i) => <td key={i}>{cell}</td>)}</tr>)}</tbody></table></div>
      : <p>Selecciona una curva con marcas o crea un intervalo con Shift + arrastre.</p>}
    <div className="dialog-buttons"><span role="status">{notice}</span><button type="button" onClick={close}>Close</button>
      <button type="button" disabled={!columns.length} onClick={copy}>Copy to clipboard</button></div>
  </Window>
}

export function CalibrationWindow({ chamber, marks, samples, apply, close }: {
  chamber: Chamber; marks: Mark[]; samples: Sample[]; apply: (calibration: Calibration) => void; close: () => void
}) {
  const available = marks.filter(mark => mark.chamber === chamber && mark.series === 'y1')
  const [airId, setAirId] = useState(available.find(mark => mark.name.toUpperCase() === 'R1')?.id ?? '')
  const [zeroId, setZeroId] = useState(available.find(mark => mark.name.toUpperCase() === 'R0')?.id ?? '')
  const air = available.find(mark => mark.id === airId)
  const zero = available.find(mark => mark.id === zeroId)
  const fit = air && zero ? fitCalibration(samples, air, zero, calibrationAir[chamber]) : null
  return <Window title={`O₂ calibration · ${chamber}`} onClose={close} wide>
    <p>Marca un tramo estable con aire (R1) y otro a O₂ cero (R0) en la curva azul de esta cámara.</p>
    <p>En esta práctica, la referencia de aire se fija en {calibrationAir[chamber]} µM para el medio y la presión del caso.</p>
    <div className="table-scroll"><table className="calibration-table"><thead><tr><th>Calibration</th><th>Select Mark</th><th>POS signal [V]</th><th>O₂ concentration [µM]</th></tr></thead>
      <tbody>{([{ name: 'Air calibration · R1', id: airId, set: setAirId, mark: air, oxygen: calibrationAir[chamber] },
        { name: 'Zero calibration · R0', id: zeroId, set: setZeroId, mark: zero, oxygen: 0 }]).map(row => <tr key={row.name}>
        <td>{row.name}</td><td><select aria-label={row.name} value={row.id} onChange={e => row.set(e.target.value)}>
          <option value="">—</option>{available.map(mark => <option key={mark.id} value={mark.id}>{mark.name} · {clock(mark.start)} – {clock(mark.end)}</option>)}
        </select></td><td>{row.mark ? statistics(markValues(samples, row.mark))?.median.toFixed(4) ?? '—' : '—'}</td><td>{row.oxygen.toFixed(1)}</td>
      </tr>)}</tbody></table></div>
    <p role="status">{fit ? `Vista previa: O₂ [µM] = ${fit.gain.toFixed(4)} × (señal [V] − ${fit.zero.toFixed(4)})`
      : air && zero ? 'Selecciona dos tramos estables y separados. La señal de aire debe ser mayor que la de cero.'
        : 'Selecciona las dos marcas de referencia para calcular la calibración.'}</p>
    <div className="dialog-buttons"><button type="button" onClick={close}>Cancel</button><button type="button" disabled={!fit} onClick={() => { if (fit) apply(fit) }}>Calibrate</button></div>
  </Window>
}

export function ScalingWindow({ time, axes, close, apply }: {
  time: Range; axes: [Axis, Axis]; close: () => void; apply: (time: Range, y1: Range, y2: Range) => void
}) {
  const fields = [{ name: 'Time [s]', range: time }, { name: 'Y1', range: axes[0].range }, { name: 'Y2', range: axes[1].range }]
  const [message, setMessage] = useState('')
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const ranges = fields.map(({ name }) => [Number(data.get(`${name}-start`)), Number(data.get(`${name}-end`))] as Range)
    if (ranges.some(([min, max]) => !Number.isFinite(min) || !Number.isFinite(max) || min >= max) || ranges[0][0] < 0) {
      setMessage('El inicio debe ser menor que el fin. El tiempo debe comenzar en cero o después.')
      return
    }
    apply(ranges[0], ranges[1], ranges[2])
  }
  return <Window title="Graph layout · Scaling" onClose={close}>
    <form onSubmit={submit}>
      <div className="scaling-grid"><span>Axis</span><span>Minimum</span><span>Maximum</span>
        {fields.map(({ name, range }) => <div className="scale-row" key={name}>
          <span>{name}</span><input required step="any" type="number" aria-label={`${name} minimum`} name={`${name}-start`} defaultValue={range[0]} />
          <input required step="any" type="number" aria-label={`${name} maximum`} name={`${name}-end`} defaultValue={range[1]} />
        </div>)}
      </div><p role="status">{message}</p>
      <div className="dialog-buttons"><button type="button" onClick={close}>Cancel</button><button type="submit">OK</button></div>
    </form>
  </Window>
}

export const optionLabels: Record<keyof GraphOptions, string> = {
  legends: 'Show legends', gridX: 'Show time gridlines', gridY: 'Show horizontal gridlines', marks: 'Show marks',
  events: 'Show events', seconds: 'Show seconds on time axis', values: 'Display numerical value',
}
