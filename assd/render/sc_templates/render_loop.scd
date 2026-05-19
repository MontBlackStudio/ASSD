// ASSD SuperDirt render spike template
// Status: scaffold only. This is the boot/recording side for the future real renderer.
// The missing bridge is: Strudel pattern evaluation -> OSC/Tidal messages -> SuperDirt.

s.options.numBuffers = 1024 * 256;
s.options.memSize = 8192 * 32;
s.options.numWireBufs = 128;
s.options.maxNodes = 1024 * 32;
s.options.numOutputBusChannels = 2;
s.options.numInputBusChannels = 2;

s.waitForBoot {
    "ASSD: server booted".postln;

    ~dirt = SuperDirt(2, s);
    ~dirt.loadSoundFiles;
    s.sync;
    ~dirt.start(57120, [0, 0]);
    "ASSD: SuperDirt started on port 57120".postln;

    // Future recording shape:
    // s.prepareForRecord("/tmp/assd-render.wav", numChannels: 2);
    // s.record;
    // ... drive pattern via OSC for N seconds ...
    // s.stopRecording;
    // 0.exit;
};
