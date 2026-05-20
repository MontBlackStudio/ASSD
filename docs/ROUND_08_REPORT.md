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

## Siguiente

Fase 2 (generador rítmico de calidad + few-shot real del corpus) y Fase 3
(score objetivo análisis-vs-intent y auto-selección).
