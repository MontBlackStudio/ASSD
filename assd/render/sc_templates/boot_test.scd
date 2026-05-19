// ASSD SuperDirt boot test.
// Starts SuperDirt, prints readiness, then exits cleanly.
// Requires a running JACK server. For headless testing use:
//   jackd -d dummy -r 48000 -p 1024

s.options.numBuffers = 1024 * 256;
s.options.memSize = 8192 * 32;
s.options.numWireBufs = 128;
s.options.maxNodes = 1024 * 32;
s.options.numOutputBusChannels = 2;
s.options.numInputBusChannels = 2;

s.waitForBoot {
    "ASSD_BOOT_TEST: server booted".postln;
    ~dirt = SuperDirt(2, s);
    ~dirt.loadSoundFiles;
    s.sync;
    ~dirt.start(57120, [0, 0]);
    "ASSD_BOOT_TEST: SuperDirt started on port 57120".postln;
    1.0.wait;
    "ASSD_BOOT_TEST: exiting".postln;
    0.exit;
};
