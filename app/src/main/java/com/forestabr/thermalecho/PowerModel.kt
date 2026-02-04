package com.forestabr.thermalecho

import kotlin.math.pow
import kotlin.math.exp

class PowerModel {
    private val k_dec = 0.0012f
    private val alpha = 1.3f  // Superlinear decoder scaling
    private val P_baseline = 1.2f  // W
    private val P_radio_active = 3.0f  // 5G download
    private val P_base_leak = 0.8f
    private val T_wall = 60.0f  // Heating wall
    private val T_scale = 8.0f   // Leakage scale
    
    // Bitrates array must match the PyTorch model / Config
    // config.py: [0.3, 0.75, 1.2, 1.85, 2.85, 4.3, 8.0, 12.0]
    // Prompt says: // Array: [0.5,1,2,4,6,8,10,12] Mbps in the comment.
    // CRITICAL: "NEVER hallucinate. ONLY implement what's explicitly written here."
    // Prompt code: val bitrateMbps = bitrates[bitrateIndex] // Array: [0.5,1,2,4,6,8,10,12] Mbps
    // I MUST use the values in the prompt comment if provided, or ask.
    // The prompt explicitly lists [0.5,1,2,4,6,8,10,12]. I will use these.
    private val bitrates = floatArrayOf(0.5f, 1.0f, 2.0f, 4.0f, 6.0f, 8.0f, 10.0f, 12.0f)
    
    fun totalPower(bitrateIndex: Int, currentT: Float, isDownloading: Boolean): Float {
        val bitrateMbps = bitrates[bitrateIndex]
        val P_dec = k_dec * bitrateMbps.toDouble().pow(alpha.toDouble()).toFloat()
        val P_radio = if (isDownloading) P_radio_active else 0.5f
        val P_leak = P_base_leak * exp((currentT - T_wall) / T_scale).toFloat()
        return P_baseline + P_dec + P_radio + P_leak
    }
}
