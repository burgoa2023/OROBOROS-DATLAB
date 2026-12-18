import { addSubstrate, advance, createRun } from './simulation.ts'
import type { Recording, Targets } from './simulation.ts'

type CaseBundle = { recordings: Recording[]; targets: Targets; targetSource: string }

const local = import.meta.glob<CaseBundle>('./cases.json', { eager: true, import: 'default' })['./cases.json']

function publicDemo(): CaseBundle {
  const targets: Targets = {
    A: { initialOxygen: 195, flux: [9, 22, 58] },
    B: { initialOxygen: 189, flux: [11, 26, 65] },
  }
  const baseline = advance(createRun(targets), 84, targets)
  const malate = addSubstrate(baseline, 'Both', 'Malato', 'demo-malate')!
  const adpA = addSubstrate(advance(malate, 130, targets), 'A', 'ADP', 'demo-adp-a')!
  const adpB = addSubstrate(advance(adpA, 44, targets), 'B', 'ADP', 'demo-adp-b')!
  const duration = 600
  const run = advance(adpB, duration - 258, targets)
  return {
    targets,
    targetSource: 'Modelo docente con parámetros sintéticos de respiración.',
    recordings: [{
      id: 'demo-recording', title: 'Ejemplo docente · Respiration', source: 'Trazas sintéticas de ejemplo.',
      synthetic: true, duration, samples: run.samples, events: run.events,
      axes: [
        { title: 'O₂ concentration', unit: 'µM', range: [100, 220] },
        { title: 'O₂ slope neg.', unit: 'pmol/(s·mL)', range: [0, 80] },
      ],
    }],
  }
}

export default local ?? publicDemo()
