package com.jarvis.speech;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class PcmRecordingTest {
    private ByteBuffer recording() {
        ByteBuffer wav = ByteBuffer.allocate(44 + 3200).order(ByteOrder.LITTLE_ENDIAN);
        wav.putInt(0x46464952).putInt(wav.capacity()-8).putInt(0x45564157);
        wav.putInt(0x20746d66).putInt(16).putShort((short) 1).putShort((short) 1);
        wav.putInt(16000).putInt(32000).putShort((short) 2).putShort((short) 16);
        return wav.putInt(0x61746164).putInt(3200);
    }

    @Test void silenceAndClicksNeverReachWhisper() {
        var wav = recording();
        assertFalse(PcmRecording.hasSignal(wav.array()));
        wav.putShort(Short.MIN_VALUE);
        assertFalse(PcmRecording.hasSignal(wav.array()));
        for (int i = 0; i < 200; i++) wav.putShort((short) (i % 2 == 0 ? -300 : 300));
        assertTrue(PcmRecording.hasSignal(wav.array()));
    }

    @Test void rejectsInvalidChannelCountAndTruncatedData() {
        assertThrows(IllegalArgumentException.class, () -> PcmRecording.hasSignal(new byte[3]));
        assertThrows(IllegalArgumentException.class, () -> PcmRecording.hasSignal(recording().putShort(22, (short)2).array()));
        assertThrows(IllegalArgumentException.class, () -> PcmRecording.hasSignal(recording().putInt(40, Integer.MAX_VALUE).array()));
        assertThrows(IllegalArgumentException.class, () -> PcmRecording.hasSignal(recording().putInt(40, 3199).array()));
    }
}
