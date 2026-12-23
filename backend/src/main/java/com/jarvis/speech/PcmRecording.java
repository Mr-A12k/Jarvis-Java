package com.jarvis.speech;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** Parse the browser's mono 16 kHz PCM before handing bytes to the native decoder. */
final class PcmRecording {
    private PcmRecording() {}

    static boolean hasSignal(byte[] audio) {
        var wav = ByteBuffer.wrap(audio).order(ByteOrder.LITTLE_ENDIAN);
        if (audio.length < 44 || wav.getInt() != 0x46464952 || wav.getInt() != audio.length - 8
                || wav.getInt() != 0x45564157) throw invalid();
        boolean formatSeen = false;
        boolean dataSeen = false;
        int activeSamples = 0;
        while (wav.remaining() >= 8) {
            int type = wav.getInt();
            int length = wav.getInt();
            if (length < 0 || length > wav.remaining() || length + (length & 1) > wav.remaining())
                throw invalid();
            int next = wav.position() + length + (length & 1);
            if (type == 0x20746d66) { // fmt
                if (formatSeen || length < 16 || wav.getShort() != 1 || wav.getShort() != 1
                        || wav.getInt() != 16000 || wav.getInt() != 32000
                        || wav.getShort() != 2 || wav.getShort() != 16) throw invalid();
                formatSeen = true;
            } else if (type == 0x61746164) { // data
                if (!formatSeen || dataSeen || (length & 1) != 0) throw invalid();
                dataSeen = true;
                // Ignore digital silence and isolated clicks, including the first microphone pop.
                while (wav.position() < next && activeSamples < 160) {
                    if (Math.abs((int) wav.getShort()) >= 64) activeSamples++;
                }
            }
            wav.position(next);
        }
        if (wav.hasRemaining() || !dataSeen) throw invalid();
        return activeSamples >= 160;
    }

    private static IllegalArgumentException invalid() {
        return new IllegalArgumentException("Expected mono 16 kHz, 16-bit PCM WAV audio.");
    }
}
