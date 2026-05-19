// ASSD real SuperDirt record script.
// Environment variables:
//   ASSD_RENDER_OUT=/absolute/path.wav
//   ASSD_RENDER_SECONDS=6
//   ASSD_SUPERDIRT_PORT=57120

var outPath = "ASSD_RENDER_OUT".getenv;
var seconds = ("ASSD_RENDER_SECONDS".getenv ? "6").asFloat;
var port = ("ASSD_SUPERDIRT_PORT".getenv ? "57120").asInteger;

if(outPath.isNil) {
    "ASSD_RENDER_ERROR: ASSD_RENDER_OUT is missing".postln;
    1.exit;
};

s.options.numBuffers = 1024 * 256;
s.options.memSize = 8192 * 32;
s.options.numWireBufs = 128;
s.options.maxNodes = 1024 * 32;
s.options.numOutputBusChannels = 2;
s.options.numInputBusChannels = 2;
s.options.sampleRate = 48000;

s.waitForBoot {
    "ASSD_RENDER: server booted".postln;
    ~dirt = SuperDirt(2, s);
    ~dirt.loadSoundFiles;
    s.sync;
    ~dirt.start(port, [0, 0]);
    "ASSD_RENDER: SuperDirt listening on port %".format(port).postln;

    s.prepareForRecord(outPath, numChannels: 2);
    s.sync;
    s.record;
    "ASSD_RENDER_READY: recording % seconds to %".format(seconds, outPath).postln;

    Routine {
        seconds.wait;
        "ASSD_RENDER: stopping recording".postln;
        s.stopRecording;
        0.5.wait;
        "ASSD_RENDER_DONE: %".format(outPath).postln;
        0.exit;
    }.play;
};
