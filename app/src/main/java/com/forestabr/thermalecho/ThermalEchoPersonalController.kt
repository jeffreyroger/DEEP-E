package com.forestabr.thermalecho

import android.content.Context
import android.os.Build
import kotlin.math.max
import kotlin.math.min

class ThermalEchoPersonalController(val context: Context) {
    
    // Components
    val thermalModel = ThermalModel()
    val powerModel = PowerModel()
    val phoneProfiler = PhoneProfiler(context)
    val telemetryCollector = TelemetryCollector(context, thermalModel, phoneProfiler)
    val sessionLogger = SessionLogger(phoneProfiler)
    
    // Inference (Robust init)
    private var deepEInference: DeepEInference? = null
    
    init {
        try {
            deepEInference = DeepEInference(context)
        } catch (e: Exception) {
            // "NEVER crash on missing TFLite (fallback BOLA)"
            // Fallback logic handled in selectBitrate
            deepEInference = null
        }
    }

    // 8. FINAL DECISION FUSION (SINGLE FUNCTION)
    fun selectBitrate(state: ABRState): Int {
        // 1. PERSONALIZATION FLOOR (long-term learning)
        val profile = phoneProfiler.getProfile(Build.MODEL)
        val personalFloor = profile?.optimal_bitrate_idx ?: 3  // Conservative default
        
        // 2. DEEP-E RL (network optimal)
        val rlAction = deepEInference?.predict(state) ?: 3 // Fallback if TFLite missing
        
        // 3. ECHOTHROTTLE (instant safety)
        val finalAction = echoThrottleDecision(state, rlAction, personalFloor)
        
        // 4. LEARN (async, post-session)
        sessionLogger.log(state, finalAction)
        
        val safeMax = profile?.safe_max_bitrate_idx ?: 6
        // Bound result
        return finalAction.coerceIn(personalFloor, safeMax)
    }

    // 7. ECHOTHROTTLE (CORE SAFETY LAYER)
    private fun echoThrottleDecision(state: ABRState, rlAction: Int, personalFloor: Int): Int {
        // Android 5s thermal forecast (CRITICAL)
        val headroom5s = state.thermalHeadroom  // 0.0-1.0
        
        val thermalFactor = when {
            headroom5s < 0.50f -> 0.50f  // EMERGENCY: 50% throttle
            headroom5s < 0.75f -> 0.70f  // WARNING: 30% throttle  
            headroom5s < 0.90f -> 0.85f  // CAUTION: 15% throttle
            else -> 1.00f                // SAFE
        }
        
        // Physics forecast forecast (3 steps = 6s ahead)
        val candidateBitrate = (max(personalFloor, rlAction).toFloat() * thermalFactor).toInt()
        
        // Denormalize temp for forecast
        // normalized = (T - 25) / 35 -> T = norm * 35 + 25
        val currentT = state.normalizedTemp * 35f + 25f
        
        val projectedT = thermalModel.forecastTemperature(
            currentT,
            powerModel.totalPower(candidateBitrate, currentT, true),
            stepsAhead = 3
        )
        
        // Hard veto if projected > 57C (95% of wall)
        return if (projectedT > 57.0f) {
            max(personalFloor, candidateBitrate - 1) 
        } else {
            candidateBitrate
        }
    }
}
