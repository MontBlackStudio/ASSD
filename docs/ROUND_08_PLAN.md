# ROUND 08 PLAN — Auditoría y plan para mejores samples

## Resumen de la auditoría

El pipeline funciona end-to-end, pero hay un fallo estructural que limita la
calidad y rompe el aprendizaje:

**El audio renderizado NO corresponde al código Strudel del candidato.**

- `strudel_generator.py` produce código Strudel (texto): es lo que se guarda,
  se muestra, se puntúa y se promociona al corpus.
- `render/events.py` genera una línea de eventos SuperDirt *aparte*, derivada
  del `Intent`. Ignora el código Strudel (solo lo usa como semilla del RNG).
- Resultado: marcar `star`/`canonical` guarda código que nunca sonó. El bucle
  de feedback es cosmético.

### Problemas de musicalidad (prioridad de esta ronda)

1. `slice()` del Strudel nunca se ejecuta → el amen se dispara entero N veces
   (machine-gun), no troceado.
2. Sin cuantización a rejilla: `break_step` es float continuo → hits a destiempo.
3. Tempo incorrecto: `port_cps` hardcodeado a 135 bpm (`smoke.py:166`) ignora
   `intent.bpm`. Render de un intent de 162 bpm detectado a ~80 bpm.
4. Scheduling por `time.sleep` de Python mientras SC graba → jitter, nunca
   sample-accurate.
5. `_pick_break_sample` puede elegir el sample de bajo (`jvbass`) como break.
6. `swing` y `humanization` del intent no se aplican al render.

### Otros hallazgos

- `generate_candidate(intent, examples, idx)` nunca usa `examples`: la
  recuperación del corpus no influye en la generación.
- El análisis no retroalimenta nada: no hay score objetivo vs `spectral_target`,
  ni auto-rechazo, ni re-generación. Toda la selección es manual.
- Loudness inconsistente (peak-only, sin objetivo LUFS; default 0.35 vs 0.9).
- `expand_mock` 100% regex con campos hardcodeados; sin adaptador LLM.

## Decisión arquitectónica

**Bridge Strudel real headless → OSC con timetags → SuperDirt → WAV.**

Motivo: Strudel ya implementa `slice`/`chop`/swing/euclid correctamente, así que
la musicalidad rítmica se resuelve de raíz, y el audio pasa a ser un render del
código real (cierra el bucle). Los timetags OSC eliminan el jitter. El `doctor()`
ya comprueba `node`/`npm`, la arquitectura ya lo anticipaba.

El adaptador actual (`render/events.py`) se degrada a fallback "legacy" para
entornos sin Node.

## Plan por fases

### Fase 0 — Saneamiento rápido (de-risk)
- Derivar `port_cps` de `intent.bpm` (eliminar el 135 hardcodeado).
- Normalización única basada en LUFS (objetivo p. ej. -14 LUFS, true-peak < -1 dB).
- Refactorizar `metrics.py` (una línea gigante) a forma legible.
- Marcar `render/events.py` como motor `legacy-events`.

### Fase 1 — Bridge Strudel real (núcleo)
- Subproyecto Node: `@strudel/core`, `@strudel/transpiler`, `@strudel/mini` + OSC.
- Evaluador headless: transpila el código, hace `queryArc` de N ciclos y emite
  haps (begin/end, value: s, gain, speed, slice, note, lpf, resonance...).
- Mapear controles Strudel → parámetros SuperDirt.
- Enviar como bundles OSC con timetags NTP → scsynth agenda sample-accurate.
- Orquestador Python: arranca jack+`render_record.scd` (ya funciona), lanza el
  bridge Node, graba, para y limpia procesos.
- Esto sustituye `build_superdirt_events` en la ruta de render. El `slice()`
  ahora trocea el amen de verdad → musicalidad rítmica resuelta.

### Fase 2 — Calidad del generador para ritmo
- `strudel_generator` emite patrones musicalmente válidos: troceo real de breaks
  (`slice`/`chop` + euclidean), swing vía `.swingBy`, humanización vía nudge/gain
  jitter, densidad mapeada a euclid, bass/acid en orbits separados, `setcps`
  correcto desde bpm.
- Usar `examples` del corpus como few-shot real (ahora sí importa porque el
  código se renderiza): plantillas de frase desde entradas canónicas.

### Fase 3 — Cierre del bucle / selección automática
- Score objetivo de ajuste: análisis (bpm, sub_energy, low_mid, harshness, lufs)
  vs `intent.spectral_target` y bpm. Auto-marcar fuera de objetivo.
- Re-generación opcional: generar más variantes, quedarse con top-K por score.

### Fase 4 — Validación
- Tests golden: renderizar un patrón conocido y aseverar bpm detectado dentro de
  tolerancia, alineación a rejilla y LUFS en banda.

## Orden de ejecución sugerido

Fase 0 → Fase 1 (entrega el mayor salto de calidad) → Fase 2 → Fase 3 → Fase 4.
No tocar UI hasta que el render fiel + selección funcionen.
