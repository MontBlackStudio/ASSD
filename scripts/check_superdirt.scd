// Diagnose whether SuperDirt is visible to sclang.
// Run with: sclang /home/chris/ASSD/scripts/check_superdirt.scd

"ASSD: checking SuperDirt class visibility".postln;
if(SuperDirt.notNil) {
    "ASSD: SuperDirt class exists".postln;
} {
    "ASSD: SuperDirt class is MISSING".postln;
};
0.exit;
