package com.forestabr.thermalecho

import java.nio.FloatBuffer

data class ABRState(
    val throughputHistory: FloatArray,  // Last 10 chunks (kbps), smooth w/ EMA α=0.3
    val bufferLevel: Float,             // Seconds of video buffered
    val decodingTimeMs: Float,          // MediaCodec avg decode time per frame
    val normalizedTemp: Float,          // (currentT - 25) / 35 → 0-1 range
    val dT_dt: Float,                   // ThermalModel.updateDTdt()
    val batterySoc: Float,              // 0.0-1.0
    val thermalHeadroom: Float,         // PowerManager.getThermalHeadroom(5.0f)
    val thermalStatus: Int,             // PowerManager.THERMAL_STATUS_NONE=0...SEVERE=4
    val isCharging: Boolean,
    val deviceSigma: Float              // From DeviceProfiler.getSigma()
) {
    // Helper to serialize to FloatBuffer for TFLite
    // Input format: [throughput_history(10), buffer, decode_time, temp, dTdt, soc, headroom, status, charging, sigma]
    fun toInputBuffer(buffer: FloatBuffer) {
        buffer.rewind()
        // Throughput history (10 items)
        for (tp in throughputHistory) {
            buffer.put(tp)
        }
        buffer.put(bufferLevel)
        buffer.put(decodingTimeMs)
        buffer.put(normalizedTemp)
        buffer.put(dT_dt)
        buffer.put(batterySoc)
        buffer.put(thermalHeadroom)
        buffer.put(thermalStatus.toFloat())
        buffer.put(if (isCharging) 1.0f else 0.0f)
        buffer.put(deviceSigma)
    }

    override fun equals(other: Any?): Boolean {
        if (this === other) return true
        if (javaClass != other?.javaClass) return false

        other as ABRState

        if (!throughputHistory.contentEquals(other.throughputHistory)) return false
        if (bufferLevel != other.bufferLevel) return false
        if (decodingTimeMs != other.decodingTimeMs) return false
        if (normalizedTemp != other.normalizedTemp) return false
        if (dT_dt != other.dT_dt) return false
        if (batterySoc != other.batterySoc) return false
        if (thermalHeadroom != other.thermalHeadroom) return false
        if (thermalStatus != other.thermalStatus) return false
        if (isCharging != other.isCharging) return false
        if (deviceSigma != other.deviceSigma) return false

        return true
    }

    override fun hashCode(): Int {
        var result = throughputHistory.contentHashCode()
        result = 31 * result + bufferLevel.hashCode()
        result = 31 * result + decodingTimeMs.hashCode()
        result = 31 * result + normalizedTemp.hashCode()
        result = 31 * result + dT_dt.hashCode()
        result = 31 * result + batterySoc.hashCode()
        result = 31 * result + thermalHeadroom.hashCode()
        result = 31 * result + thermalStatus
        result = 31 * result + isCharging.hashCode()
        result = 31 * result + deviceSigma.hashCode()
        return result
    }
}
