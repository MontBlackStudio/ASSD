# ROUND 08 REPORT — Fase 0 + Fase 1: render fiel a Strudel

## Objetivo

Atacar el fallo de raíz detectado en la auditoría (`ROUND_08_PLAN.md`): el audio
renderizado no derivaba del código Strudel del candidato, y el render rítmico era
musicalmente pobre (sin troceo real, sin rejilla, tempo incorrecto, jitter).

## Fase 0 — Saneamiento (hecho)

- `run_superdirt_render` ahora recibe `bpm` y deriva `port_cps` del intent en vez
  del 135 hardcodeado (`assd/render/smoke.py`).
- Normalización por loudness integrada (LUFS, objetivo -14, true-peak < -1 dB) en
  lugar de peak crudo (`assd/render/postprocess.py: normalize_loudness`).
- `assd/analysis/metrics.py` refactorizado a forma legible (helper `_band_ratio`).
- El motor `superdirt` queda documentado como fallback "legacy".

## Fase 1 — Bridge Strudel real (hecho)

Nuevo motor de render `strudel` que evalúa el código Strudel de verdad:

```
código Strudel -> @strudel/transpiler + @strudel/core (headless)
              -> timeline de eventos (mini-notation, slice, swing, euclid)
              -> bundles OSC con timetags (sample-accurate)
              -> SuperDirt -> WAV grabado
```

Archivos:

- `bridge/strudel_eval.mjs`: evaluador headless. Lee código por stdin, evalúa
  N ciclos y emite el timeline como JSON. `console.log` se redirige a stderr para
  mantener stdout limpio.
- `bridge/package.json`: `@strudel/{core,mini,transpiler}` fijados a `1.1.0`
  (el 1.2.6 tiene una dependencia rota con `@kabelsalat/web`).
- `assd/render/strudel_bridge.py`: `StrudelBridgeRenderEngine` + `run_strudel_eval`.
- `assd/render/smoke.py`: bundles OSC con timetag NTP (`build_osc_bundle`,
  `send_dirt_bundle`) y mapeo genérico de controles (`controls_to_osc_args`).
- CLI: `--engine strudel` en `generate`/`render`.

### Ganancia clave

El `slice()` ahora trocea el break de verdad y los onsets caen en rejilla. Test:
un `s("amen*8").slice(8, "0..7")` produce 8 slices de amen con `begin`
0.0, 0.125, ... 0.875 y tiempos alineados a corcheas del compás.

## Tests

`tests/test_strudel_bridge.py` (mapeo OSC, bundle/timetag, troceo real vía Node)
más actualizaciones en los tests de normalización y firma `bpm`.

```
uv run pytest -q  ->  22 passed
```

## Verificado / no verificado aquí

- Verificado: evaluación Strudel real, troceo en rejilla, JSON limpio, OSC/bundles,
  normalización LUFS, suite completa.
- No verificable en este entorno (sin `sclang`/`scsynth`/`jack`): la grabación de
  audio SuperDirt. Se valida localmente con `cd bridge && npm install` y
  `uv run assd generate ... --engine strudel --render --analyze`.

## Fase 2 — Generador rítmico de calidad (hecho)

`assd/generation/strudel_generator.py` reescrito para emitir loops musicalmente
fuertes y válidos en Strudel real:

- Troceo real del break con `.slice(N, "<secuencia>")`: N de 8 a 16 según
  `break_density`, secuencia con stutters y rests deterministas para que groove
  en vez de ametrallar un solo hit.
- `.swingBy(swing/3, 8)` desde `intent.drums.swing` y ghost retriggers vía
  `.sometimesBy(...).speed(2)`.
- Kick euclidiano (`bd.euclid(k,16)`) para jungle, four-on-floor para techno.
- Bajo sub y acid en orbits separados (`.orbit(1)` / `.orbit(2)`); pads en
  `.orbit(3)` solo si no están prohibidos.
- Few-shot real: `_corpus_signal` extrae el break preferido y la densidad media
  de los ejemplos recuperados y los aplica al candidato (ahora importa porque el
  código se renderiza).

Verificado contra el bridge: los 3 variants evalúan y trocean el amen de verdad
(múltiples offsets `begin` distintos), con bajo/acid en sus orbits.

```
uv run pytest -q  ->  26 passed
```

## Fase 3 — Score objetivo y auto-selección (hecho)

`assd/analysis/fit.py`: `score_fit(intent, analysis)` puntúa cada candidato (0..1)
comparando el análisis con el intent en 5 dimensiones ponderadas: tempo
(octave-aware), loudness (hacia -14 LUFS), sub, brillo (centroide) y harshness.
Marca `on_target` si supera 0.6.

Integración CLI:

- `generate --analyze` calcula el fit, lo guarda en el `.analysis.json` y en la DB,
  y añade `ranking` + `selected` al manifest.
- `analyze` recalcula fit (carga el intent de la generación).
- Nuevo comando `select <gid> --top N`: rankea por fit y muestra los mejores.
- `review` muestra el fit y la marca on/off-target.

Las mappings intent->medida son heurísticas transparentes: priorizan un ranking
relativo consistente entre candidatos del mismo intent, no calibración absoluta.

## Fase 4 — Tests golden (hecho)

- `tests/test_fit.py`: tempo octave-aware, on-target supera a off-target,
  orden de `rank_candidates`.
- `tests/test_golden.py`: invariante de rejilla del bridge (un break sin swing
  cae exacto en la rejilla de slices) y end-to-end `generate -> analyze -> fit
  -> select` que rankea y elige un candidato.

```
uv run pytest -q  ->  31 passed
```

## Estado final de la ronda

Fases 0-4 completas. Pipeline con render fiel a Strudel, generador rítmico,
normalización LUFS, scoring objetivo y auto-selección, todo cubierto por tests.

## Siguiente

Adaptador de intent vía Claude y, solo después, evaluar UI.
