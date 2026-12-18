import { useEffect, useMemo, useRef, useState } from 'react'
import Plot from './Plot.tsx'
import type { GraphOptions } from './Plot.tsx'
import { CalibrationWindow, EventForm, MarkForm, ScalingWindow, StatisticsWindow, Window, optionLabels } from './Dialogs.tsx'
import { addSubstrate, advance, calibrationDuration, calibrationEvents, calibrationSamples, chambers, clock, createRun, experimentDuration, trimMark } from './simulation.ts'
import type { Axis, Calibration, Chamber, LabEvent, Mark, Panel, Range, Recording, Sample, Scope, Series, Targets } from './simulation.ts'
import data from './cases.ts'

const recordings = data.recordings as Recording[]
const targets = data.targets as Targets
const panels = ['A', 'B', 'system'] as const
const initialOptions: GraphOptions = { gridX: false, gridY: true, marks: true, events: true, legends: true, seconds: false, values: false }
type Dialog = { type: 'open' | 'help' | 'statistics' | 'options' | 'plots' | 'scaling' | 'info' }
  | { type: 'event'; event: LabEvent; edit?: boolean } | { type: 'mark'; mark: Mark } | { type: 'calibrate'; chamber: Chamber }
type MenuItem = { name: string; action?: () => void; key?: string; checked?: boolean; divider?: boolean }

function compactAxis(samples: Sample[], index: number, panel: Panel, convert?: (number: number) => number): Range | undefined {
  let min = Infinity
  let max = -Infinity
  for (const sample of samples) {
    const value = sample[panel === 'A' ? 1 : panel === 'B' ? 2 : 3]?.[index]
    if (value === null || value === undefined) continue
    const shown = convert ? convert(value) : value
    min = Math.min(min, shown)
    max = Math.max(max, shown)
  }
  if (!Number.isFinite(min)) return undefined
  const padding = Math.max((max - min) * 0.06, Math.abs(max) * 0.01, 0.01)
  return [Number((min - padding).toPrecision(5)), Number((max + padding).toPrecision(5))]
}

const initialCase = recordings[0]?.id ?? 'experiment'
const initialTime = recordings[0]?.duration ?? 0

export default function App() {
  const [caseId, setCaseId] = useState(initialCase)
  const [elapsed, setElapsed] = useState(initialTime)
  const [run, setRun] = useState(() => createRun(targets))
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [scope, setScope] = useState<Scope>('Both')
  const [menu, setMenu] = useState('')
  const [dialog, setDialog] = useState<Dialog | null>(null)
  const [panel, setPanel] = useState<Panel>('A')
  const [series, setSeries] = useState<Series>('y1')
  const [mode, setMode] = useState<'mark' | 'zoom'>('mark')
  const [options, setOptions] = useState(initialOptions)
  const [marks, setMarks] = useState<Mark[]>([])
  const [edits, setEdits] = useState<Record<string, LabEvent | null>>({})
  const [calibrations, setCalibrations] = useState<Partial<Record<Chamber, Calibration>>>({})
  const [xRange, setXRange] = useState<Range | null>(null)
  const [yRanges, setYRanges] = useState<Partial<Record<Panel, Partial<Record<Series, Range>>>>>({})
  const [pan, setPan] = useState(true)
  const [full, setFull] = useState(false)
  const [visibility, setVisibility] = useState<Partial<Record<Panel, Record<Series, boolean>>>>({})
  const [notice, setNotice] = useState('')
  const markNumber = useRef(0)
  const sequence = useRef(0)
  const navigation = useRef<HTMLElement>(null)

  const isExperiment = caseId === 'experiment'
  const isCalibration = caseId === 'calibration'
  const recording = recordings.find(item => item.id === caseId)
  const title = recording?.title ?? (isCalibration ? 'O₂ calibration · Air and zero' : 'Respiración mitocondrial · Malato y ADP')
  const instrument = recording?.instrument ?? '1'
  const duration = recording?.duration ?? (isCalibration ? calibrationDuration : experimentDuration)
  const time = isExperiment ? run.samples.at(-1)![0] : elapsed
  const samples = useMemo(() => isExperiment ? run.samples : (recording?.samples ?? calibrationSamples).filter(sample => sample[0] <= elapsed),
    [isExperiment, run.samples, recording, elapsed])
  const events = useMemo(() => {
    const merged = new Map((recording?.events ?? (isExperiment ? run.events : calibrationEvents)).map(event => [event.id, event]))
    for (const [id, event] of Object.entries(edits)) {
      if (event) merged.set(id, event)
      else merged.delete(id)
    }
    return [...merged.values()].filter(event => event.time <= time).sort((a, b) => a.time - b.time)
  }, [recording, isExperiment, run.events, edits, time])
  const liveWindow = Math.min(duration, isCalibration ? 420 : 300)
  const timeRange: Range = xRange ?? (recording && time === duration ? [0, duration] :
    pan ? [Math.max(0, time - liveWindow), Math.max(liveWindow, time)] : [0, liveWindow])
  const hasSystem = isCalibration || Boolean(recording?.samples.some(sample => sample[3]))
  const defaultPanels: Panel[] = isCalibration ? ['A', 'B', 'system'] : ['A', 'B']
  const [customPanels, setCustomPanels] = useState<Panel[] | null>(null)
  const layout = customPanels ?? defaultPanels
  const availablePanels = full ? [panel] : layout

  useEffect(() => {
    if (!playing) return
    let last = performance.now()
    let remainder = 0
    const timer = window.setInterval(() => {
      const now = performance.now()
      remainder += (now - last) * speed / 1000
      last = now
      const steps = Math.floor(remainder)
      if (!steps) return
      remainder -= steps
      if (isExperiment) setRun(previous => advance(previous, steps, targets))
      else setElapsed(previous => Math.min(duration, previous + steps))
    }, 70)
    return () => window.clearInterval(timer)
  }, [playing, speed, isExperiment, duration])

  useEffect(() => { if (time >= duration) setPlaying(false) }, [time, duration])

  useEffect(() => {
    if (!menu) return
    const closeOutside = (event: globalThis.PointerEvent) => {
      if (!navigation.current?.contains(event.target as Node)) setMenu('')
    }
    window.addEventListener('pointerdown', closeOutside)
    return () => window.removeEventListener('pointerdown', closeOutside)
  }, [menu])

  function axesFor(target: Panel, overrides = true): [Axis, Axis] {
    let axes: [Axis, Axis]
    if (target === 'system') {
      axes = [{ title: 'Block temperature', unit: '°C', range: [32, 40] }, { title: 'Peltier power', unit: '%', range: [0, 50] }]
    } else {
      const prefix = `${instrument}${target}: `
      if (isCalibration) {
        axes = [
          calibrations[target] ? { title: 'O₂ concentration', unit: 'µM', range: [0, 200] } : { title: 'O₂ sensor signal', unit: 'V', range: [0, 2.5] },
          { title: 'O₂ slope neg.', unit: 'pmol/(s·mL)', range: [-20, 120] },
        ]
      } else if (recording) axes = recording.axes
      else axes = [{ title: 'O₂ concentration', unit: 'µM', range: [0, 250] }, { title: 'O₂ slope neg.', unit: 'pmol/(s·mL)', range: [0, 220] }]
      axes = [{ ...axes[0], title: prefix + axes[0].title }, { ...axes[1], title: prefix + axes[1].title }]
    }
    if (!overrides) return axes
    return [
      { ...axes[0], range: yRanges[target]?.y1 ?? axes[0].range },
      { ...axes[1], range: yRanges[target]?.y2 ?? axes[1].range },
    ]
  }

  function calibratedValue(target: Panel) {
    const fit = target === 'system' ? undefined : calibrations[target]
    return fit ? (value: number) => value * fit.gain + fit.offset : undefined
  }

  function reset(next = caseId, showFull = false) {
    setCaseId(next)
    setElapsed(showFull ? recordings.find(item => item.id === next)?.duration ?? 0 : 0)
    setRun(createRun(targets))
    setPlaying(false)
    setMarks([])
    setEdits({})
    setCalibrations({})
    setScope('Both')
    setPanel('A')
    setSeries('y1')
    setXRange(null)
    setYRanges({})
    setCustomPanels(null)
    setVisibility({})
    setFull(false)
    setNotice('')
    markNumber.current = 0
  }

  function switchCase(next: string) {
    reset(next, true)
    setDialog(null)
  }

  function togglePlay() {
    if (playing) {
      setPlaying(false)
      return
    }
    if (time >= duration) {
      if (isExperiment) reset()
      else {
        setElapsed(0)
        setXRange(null)
      }
    }
    setPlaying(true)
  }

  function applySubstrate(kind: 'Malato' | 'ADP') {
    const next = addSubstrate(run, scope, kind, `substrate-${++sequence.current}`)
    if (!next) {
      setNotice('Selecciona una cámara que esté en la etapa anterior y tenga O₂ disponible.')
      return
    }
    setRun(next)
    setNotice(`${kind} · ${scope === 'Both' ? 'A + B' : scope} · ${clock(time)}`)
  }

  function newEvent(at = time, chamber: Scope = scope) {
    if (at < 0 || at > time + 0.5) {
      setNotice('Selecciona un punto que ya se haya registrado.')
      return
    }
    const number = ++sequence.current
    setDialog({ type: 'event', event: { id: `event-${number}`, label: String(number), scope: chamber, time: Math.min(time, Math.round(at)) } })
  }

  function setMark(chamber: Chamber, range: Range, trim: boolean) {
    if (range[0] > time) {
      setNotice('Selecciona un intervalo con datos registrados.')
      return
    }
    const times = samples.filter(sample => sample[chamber === 'A' ? 1 : 2][series === 'y1' ? 0 : 1] !== null).map(sample => sample[0])
    if (!times.length) return
    const nearest = (value: number) => times.reduce((closest, t) => Math.abs(t - value) < Math.abs(closest - value) ? t : closest, times[0])
    let start = nearest(range[0])
    let end = nearest(range[1])
    const isActive = (mark: Mark) => mark.chamber === chamber && mark.series === series
    if (trim) {
      setMarks(previous => previous.flatMap(mark => isActive(mark) ? trimMark(mark, [start, end], times) : [mark]))
      setNotice('Marcas actualizadas.')
      return
    }
    if (start === end) {
      const index = times.indexOf(start)
      if (index < times.length - 1) end = times[index + 1]
      else if (index > 0) start = times[index - 1]
    }
    if (start >= end) return
    const previousTime = times[times.indexOf(start) - 1] ?? start
    const nextTime = times[times.indexOf(end) + 1] ?? end
    if (marks.some(mark => isActive(mark) && mark.start <= nextTime && mark.end >= previousTime)) {
      setNotice('Deja al menos un punto libre entre dos marcas de la misma curva.')
      return
    }
    const number = ++markNumber.current
    const name = (number > 99 ? 0 : number).toString().padStart(2, '0')
    setMarks(previous => [...previous, { id: `mark-${number}`, name, chamber, series, start, end }])
    setNotice(`Mark ${name} · ${chamber} ${series.toUpperCase()} · ${clock(start)} – ${clock(end)}`)
  }

  function setScale(target: Panel, timeAxis: Range | null, y1?: Range, y2?: Range) {
    setXRange(timeAxis)
    setYRanges(previous => ({ ...previous, [target]: timeAxis === null ? {} : { y1: y1 ?? previous[target]?.y1, y2: y2 ?? previous[target]?.y2 } }))
  }

  function autoScale(axis: Series) {
    const range = compactAxis(samples, axis === 'y1' ? 0 : 1, panel, axis === 'y1' ? calibratedValue(panel) : undefined)
    setYRanges(previous => ({ ...previous, [panel]: { ...previous[panel], [axis]: range ?? axesFor(panel, false)[axis === 'y1' ? 0 : 1].range } }))
  }

  function openCalibration(chamber: Chamber) {
    if (isCalibration) {
      setPlaying(false)
      setDialog({ type: 'calibrate', chamber })
    } else {
      switchCase('calibration')
      setNotice('Ejecuta el caso y marca las referencias R1 y R0 antes de calibrar.')
    }
  }

  function openWindow(type: 'open' | 'help' | 'statistics' | 'scaling' | 'options' | 'plots' | 'info') {
    setDialog({ type })
    setMenu('')
  }

  useEffect(() => {
    const shortcuts = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMenu('')
        return
      }
      if (dialog || event.altKey || (event.target instanceof HTMLElement && /INPUT|SELECT|TEXTAREA/.test(event.target.tagName))) return
      const key = event.key.toLowerCase()
      const action = event.ctrlKey ? ({ o: () => openWindow('open'), m: () => setMode('mark'), z: () => setMode('zoom'), f6: () => openWindow('plots') })[key]
        : ({ f1: () => openWindow('help'), f2: () => openWindow('statistics'), f4: () => newEvent(), f5: () => openCalibration(panel === 'B' ? 'B' : 'A'), f6: () => openWindow('scaling') })[key]
      if (action) {
        event.preventDefault()
        action()
      }
    }
    window.addEventListener('keydown', shortcuts)
    return () => window.removeEventListener('keydown', shortcuts)
  })

  const visible = (target: Panel) => visibility[target] ?? { y1: true, y2: true }
  const addPanel = panels.find(target => !layout.includes(target) && (target !== 'system' || hasSystem))
  const menus: Record<string, MenuItem[]> = {
    File: [
      { name: 'Open', key: 'Ctrl+O', action: () => openWindow('open') },
      { name: 'Open interactive experiment', action: () => switchCase('experiment') },
      { name: 'Open O₂ calibration case', action: () => switchCase('calibration') },
    ],
    'Oroboros O2k': [], TIP2k: [], Protocols: [],
    Experiment: [
      { name: 'Add event', key: 'F4', action: () => newEvent() },
      { name: 'Apply malate', action: isExperiment ? () => applySubstrate('Malato') : undefined },
      { name: 'Apply ADP', action: isExperiment ? () => applySubstrate('ADP') : undefined },
    ],
    Calibration: chambers.map(chamber => ({ name: `${chamber}: Oxygen, O₂`, action: () => openCalibration(chamber) })),
    'Flux / Slope': [],
    Graph: [
      { name: 'Add', action: addPanel ? () => setCustomPanels([...layout, addPanel]) : undefined },
      { name: 'Delete bottom graph', action: layout.length > 1 ? () => {
        setCustomPanels(layout.slice(0, -1))
        if (panel === layout.at(-1)) setPanel(layout[0])
      } : undefined },
      { name: 'Select plots', key: 'Ctrl+F6', action: () => openWindow('plots'), divider: true },
      { name: 'Scaling', key: 'F6', action: () => openWindow('scaling') },
      { name: 'Info', action: () => openWindow('info') },
      { name: 'Synchronous time axes', checked: true, divider: true },
      { name: 'Autoscale time axis', action: () => setXRange([0, Math.max(20, time)]) },
      { name: 'Autoscale Y1 axis', action: () => autoScale('y1') },
      { name: 'Autoscale Y2 axis', action: () => autoScale('y2') },
      { name: 'Automatic pan', checked: pan, action: () => { setPan(!pan); setXRange(pan ? timeRange : null) } },
      { name: 'Mouse control: Zoom', key: 'Ctrl+Z', checked: mode === 'zoom', action: () => setMode('zoom'), divider: true },
      { name: 'Mouse control: Mark', key: 'Ctrl+M', checked: mode === 'mark', action: () => setMode('mark') },
      { name: 'Full screen', checked: full, action: () => setFull(!full), divider: true },
      { name: 'Display numerical value', checked: options.values, action: () => setOptions({ ...options, values: !options.values }) },
      { name: 'Options', action: () => openWindow('options') },
    ],
    Layout: [],
    Marks: [{ name: 'All marks in plot: Flux/flow', key: 'F2', action: () => openWindow('statistics') },
      { name: 'Show marks', checked: options.marks, action: () => setOptions({ ...options, marks: !options.marks }) }],
    '?': [{ name: 'Help', key: 'F1', action: () => openWindow('help') }],
  }

  const openDialog = dialog?.type
  const close = () => setDialog(null)
  const currentChamber = panel === 'B' ? 'B' : 'A'
  const statsSamples = useMemo(() => {
    if (!calibrations.A && !calibrations.B) return samples
    return samples.map(([t, a, b, system]): Sample => {
      function convert(values: Sample[1], chamber: Chamber): Sample[1] {
        const fit = calibrations[chamber]
        return fit && values[0] !== null ? [values[0] * fit.gain + fit.offset, values[1]] : values
      }
      return [t, convert(a, 'A'), convert(b, 'B'), system]
    })
  }, [samples, calibrations])

  return <div className="application">
    <header className="titlebar">
      <span className="app-icon" aria-hidden="true">◉</span>
      <span>DatLab (O2k P{instrument}) [{title}]</span>
      <span className="title-end">Simulador docente</span>
    </header>
    <nav ref={navigation} className="menubar" aria-label="Menús DatLab">
      {Object.entries(menus).map(([label, items]) => <div className="menu-slot" key={label}>
        <button className={menu === label ? 'menu-trigger selected' : 'menu-trigger'} disabled={!items.length} type="button"
          aria-expanded={menu === label} onClick={() => setMenu(menu === label ? '' : label)}
          onMouseEnter={() => { if (menu && items.length) setMenu(label) }}>{label}</button>
        {menu === label && <div className="menu-list">
          {items.map(item => <button type="button" key={item.name} disabled={!item.action} className={item.divider ? 'menu-divider' : ''}
            onClick={() => { setMenu(''); item.action?.() }}>
            <span aria-hidden="true">{item.checked ? '✓' : ''}</span><span>{item.name}</span><kbd>{item.key}</kbd>
          </button>)}
        </div>}
      </div>)}
    </nav>
    <main className="workspace">
      <div className="sessionbar">
        <label className="case-control">Caso <select aria-label="Caso" value={caseId} onChange={event => switchCase(event.target.value)}>
          <optgroup label="Prácticas"><option value="experiment">Respiración · Malato y ADP</option><option value="calibration">Calibración de O₂ · Aire y cero</option></optgroup>
          {recordings.length > 0 && <optgroup label="Registros de ejemplo">{recordings.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}</optgroup>}
        </select></label>
        <div className="transport">
          <button type="button" onClick={togglePlay}>{playing ? 'Ⅱ Pausar' : '▶ Iniciar'}</button>
          <button type="button" onClick={() => reset()} title="Reiniciar caso" aria-label="Reiniciar caso">↺</button>
          <select aria-label="Velocidad" value={speed} onChange={event => setSpeed(Number(event.target.value))}><option value={1}>1×</option><option value={5}>5×</option></select>
          <output aria-label="Tiempo simulado" className="timecode">{clock(time)}</output>
        </div>
        <div className="session-actions">
          {isExperiment && <>
            <select aria-label="Cámaras para la adición" value={scope} onChange={event => setScope(event.target.value as Scope)}><option value="Both">A + B</option><option>A</option><option>B</option></select>
            <button type="button" onClick={() => applySubstrate('Malato')}>+ Malato</button><button type="button" onClick={() => applySubstrate('ADP')}>+ ADP</button>
          </>}
          {isCalibration && <button type="button" onClick={() => openCalibration(currentChamber)}>O₂ calibration</button>}
          <button type="button" onClick={() => openWindow('help')}>Guía</button>
        </div>
      </div>
      <div className={`graphs ${availablePanels.length === 3 ? 'three' : ''}`}>
        {availablePanels.map(target => <Plot key={`${caseId}-${target}`} panel={target} label={target === 'system' ? 'System channels' : `Chamber ${target}`}
          samples={samples} timeRange={timeRange} axes={axesFor(target)} options={options} visible={visible(target)}
          active={panel === target} series={series} mode={mode} calibrate={calibratedValue(target)}
          marks={marks.filter(mark => mark.chamber === target && mark.end <= time)}
          events={events.filter(event => target === 'system' || event.scope === 'Both' || event.scope === target)}
          onSelect={nextSeries => { setPanel(target); if (nextSeries) setSeries(nextSeries) }}
          onScale={() => { setPanel(target); openWindow('scaling') }}
          onEditEvent={event => setDialog({ type: 'event', event, edit: true })} onEventAt={newEvent}
          onEditMark={mark => setDialog({ type: 'mark', mark })}
          onMark={(range, trim) => { if (target !== 'system') setMark(target, range, trim) }}
          onZoom={(range, y1, y2) => setScale(target, range, y1, y2)} />)}
      </div>
      <footer className="statusbar">
        <span className="chamber-label">{instrument}A</span><button type="button" className={calibrations.A ? 'calibrated' : ''} onClick={() => openCalibration('A')}>O₂<br />calib.</button>
        <span className="status-note" role="status">{notice || (isExperiment ? 'Modelo docente · Aplica malato y luego ADP' : isCalibration ? 'Datos sintéticos · Marca R1 (aire) y R0 (cero)' : `${recording?.synthetic ? 'Datos sintéticos' : 'Grabación de DatLab'} · Shift + arrastre para marcar`)}</span>
        <span className="status-mode">Mouse: {mode === 'mark' ? 'Mark' : 'Zoom'}</span>
        <button type="button" className={calibrations.B ? 'calibrated' : ''} onClick={() => openCalibration('B')}>O₂<br />calib.</button><span className="chamber-label">{instrument}B</span>
      </footer>
    </main>

    {openDialog === 'open' && <Window title="Open" onClose={close}>
      <div className="case-list">
        <button type="button" onClick={() => switchCase('experiment')}>Respiración mitocondrial · Malato y ADP</button>
        <button type="button" onClick={() => switchCase('calibration')}>Calibración de O₂ · Aire y cero</button>
        {recordings.map(item => <button type="button" key={item.id} onClick={() => switchCase(item.id)}>{item.title}</button>)}
      </div>
    </Window>}
    {openDialog === 'help' && <Window title="Guía de práctica" onClose={close} wide>
      <h2>Oxígeno y respiración a gran altitud</h2>
      <p>En La Paz, la menor presión atmosférica reduce la presión parcial del oxígeno inspirado. El O₂ pasa de los pulmones a la sangre y llega a las células, donde las mitocondrias lo utilizan para producir ATP. Oroboros O2k registra el consumo de O₂ de la muestra en cada cámara.</p>
      <ol>
        <li>Abre <strong>Respiración · Malato y ADP</strong>, inicia el reloj y aplica malato, seguido de ADP. Compara la pendiente de concentración azul y la respuesta roja entre cámaras.</li>
        <li>Selecciona Y1 o Y2 en la leyenda. Mantén <kbd>Shift</kbd> y arrastra para marcar un intervalo. Usa <kbd>F2</kbd> para comparar los valores. Añade eventos con <kbd>F4</kbd> o <kbd>Ctrl</kbd> + clic en la gráfica.</li>
        <li>Abre <strong>Calibración de O₂</strong>. En cada cámara, marca un tramo estable antes de <em>Close</em> y otro tras estabilizarse en <em>Zero</em>. Nómbralos R1 y R0. Abre <strong>Calibration</strong>, selecciona ambos y aplica el cálculo.</li>
      </ol>
      <div className="dialog-buttons"><button type="button" onClick={close}>Close</button></div>
    </Window>}
    {openDialog === 'info' && <Window title="Graph information" onClose={close}>
      <p>{title}</p><p>{recording?.source ?? (isCalibration ? 'Caso docente sintético de calibración con aire y cero.' : data.targetSource)}</p>
      <p>{samples.length} muestras visibles · {clock(time)}</p><div className="dialog-buttons"><button type="button" onClick={close}>Close</button></div>
    </Window>}
    {dialog?.type === 'event' && <EventForm event={dialog.event} close={close}
      save={event => { setEdits(previous => ({ ...previous, [event.id]: event })); close() }}
      remove={dialog.edit ? () => { setEdits(previous => ({ ...previous, [dialog.event.id]: null })); close() } : undefined} />}
    {dialog?.type === 'mark' && <MarkForm mark={dialog.mark} close={close}
      save={name => { setMarks(previous => previous.map(mark => mark.id === dialog.mark.id ? { ...mark, name } : mark)); close() }}
      remove={() => { setMarks(previous => previous.filter(mark => mark.id !== dialog.mark.id)); close() }} />}
    {openDialog === 'statistics' && <StatisticsWindow marks={marks.filter(mark => mark.end <= time)} samples={statsSamples} chamber={currentChamber} series={series} axesFor={axesFor} close={close} />}
    {openDialog === 'scaling' && <ScalingWindow time={timeRange} axes={axesFor(panel)} close={close} apply={(x, y1, y2) => { setScale(panel, x, y1, y2); close() }} />}
    {dialog?.type === 'calibrate' && <CalibrationWindow chamber={dialog.chamber} samples={samples} marks={marks.filter(mark => mark.end <= time)} close={close}
      apply={fit => {
        setCalibrations(previous => ({ ...previous, [dialog.chamber]: fit }))
        setYRanges(previous => ({ ...previous, [dialog.chamber]: { ...previous[dialog.chamber], y1: undefined } }))
        setNotice(`Cámara ${dialog.chamber} calibrada.`)
        close()
      }} />}
    {openDialog === 'options' && <Window title="Graph options" onClose={close}>
      <div className="checkbox-list">{(Object.keys(optionLabels) as Array<keyof GraphOptions>).map(key =>
        <label key={key}><input type="checkbox" checked={options[key]} onChange={e => setOptions({ ...options, [key]: e.target.checked })} />{optionLabels[key]}</label>)}
      </div><div className="dialog-buttons"><button type="button" onClick={close}>OK</button></div>
    </Window>}
    {openDialog === 'plots' && <Window title="Graph layout · Select plots" onClose={close}>
      <div className="checkbox-list">{layout.map(target => <fieldset key={target}><legend>{target === 'system' ? 'System channels' : `Chamber ${target}`}</legend>
        {axesFor(target).map((axis, i) => {
          const key: Series = i === 0 ? 'y1' : 'y2'
          return <label key={key}><input type="checkbox" checked={visible(target)[key]} onChange={e => {
            setVisibility({ ...visibility, [target]: { ...visible(target), [key]: e.target.checked } })
            if (!e.target.checked && panel === target && series === key) setSeries(key === 'y1' ? 'y2' : 'y1')
          }} />{axis.title}</label>
        })}</fieldset>)}</div>
      <div className="dialog-buttons"><button type="button" onClick={close}>OK</button></div>
    </Window>}
  </div>
}
