// Install SuperDirt quark for ASSD.
// Run with: sclang /home/chris/ASSD/scripts/install_superdirt.scd

"ASSD: installing SuperDirt quark".postln;
Quarks.checkForUpdates({
    "ASSD: Quarks updated, installing SuperDirt".postln;
    Quarks.install("SuperDirt");
    "ASSD: SuperDirt install command finished".postln;
    "ASSD: recompile will happen on next sclang start; exiting".postln;
    0.exit;
});
