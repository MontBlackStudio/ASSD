// ASSD Strudel headless evaluator.
//
// Reads Strudel code from stdin, evaluates the *real* pattern (mini-notation,
// slice, swing, euclid, etc.) via @strudel/transpiler + @strudel/core, queries
// a fixed number of cycles, and prints a JSON event timeline to stdout.
//
// Usage: node strudel_eval.mjs --bpm 162 --cycles 8 < candidate.strudel
//
// One cycle == one bar (the generator uses setcps(bpm/60/4)), so cps = bpm/240
// and a cycle lasts 240/bpm seconds. Timing here is the ground truth; the Python
// side schedules these events via OSC bundles with timetags for sample accuracy.

// @strudel/core prints a banner via console.log on load; keep stdout pure JSON
// by routing all library logging to stderr before importing it (dynamic imports).
console.log = (...a) => process.stderr.write(a.join(' ') + '\n');

const core = await import('@strudel/core');
const miniMod = await import('@strudel/mini');
const { transpiler } = await import('@strudel/transpiler');

const { evalScope, controls, evaluate } = core;

function parseArgs(argv) {
  const args = { bpm: 135, cycles: 8 };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--bpm') args.bpm = parseFloat(argv[++i]);
    else if (argv[i] === '--cycles') args.cycles = parseInt(argv[++i], 10);
  }
  return args;
}

function readStdin() {
  return new Promise((resolve, reject) => {
    let data = '';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (chunk) => (data += chunk));
    process.stdin.on('end', () => resolve(data));
    process.stdin.on('error', reject);
  });
}

async function main() {
  const { bpm, cycles } = parseArgs(process.argv.slice(2));
  const code = await readStdin();

  // Headless stubs for REPL-only globals. Tempo is taken from --bpm, so these
  // transport calls are intentionally inert.
  const stubs = { setcps: () => {}, setCps: () => {}, setcpm: () => {}, setCpm: () => {}, hush: () => {} };
  await evalScope(core, miniMod, { ...controls, ...stubs });
  const { pattern } = await evaluate(code, transpiler);

  const cps = bpm / 240.0;
  const haps = pattern
    .queryArc(0, cycles)
    .filter((hap) => hap.hasOnset && hap.hasOnset())
    .sort((a, b) => a.whole.begin.valueOf() - b.whole.begin.valueOf());

  const events = haps.map((hap) => {
    const beginCycle = hap.whole.begin.valueOf();
    const endCycle = hap.whole.end.valueOf();
    const value = typeof hap.value === 'object' && hap.value !== null ? hap.value : { s: hap.value };
    return {
      cycle: beginCycle,
      time_seconds: beginCycle / cps,
      duration_seconds: (endCycle - beginCycle) / cps,
      controls: value,
    };
  });

  process.stdout.write(
    JSON.stringify({ bpm, cycles, cps, event_count: events.length, events }, null, 2),
  );
}

main().catch((err) => {
  process.stderr.write('ASSD_STRUDEL_ERROR: ' + (err && err.stack ? err.stack : String(err)) + '\n');
  process.exit(1);
});
