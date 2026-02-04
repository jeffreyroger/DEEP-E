package com.forestabr.thermalecho

import android.util.Log

class SessionLogger(private val phoneProfiler: PhoneProfiler) {
    // Accumulators for current session
    private var bitrateSum = 0
    private var downloadCount = 0
    private var startTime: Long = 0
    private var startBattery: Float = 0f
    private var maxTemp: Float = 0f
    private var stalls: Int = 0
    private var userSkipped = false
    
    fun startSession(initialBattery: Float) {
        startTime = System.currentTimeMillis()
        startBattery = initialBattery
        bitrateSum = 0
        downloadCount = 0
        maxTemp = 0f
        stalls = 0
        userSkipped = false
    }
    
    fun log(state: ABRState, action: Int) {
        if (downloadCount == 0) {
            // Init if not started explicit
            // But usually startSession called.
            // Just ensure maxTemp is tracked
        }
        bitrateSum += action
        downloadCount++
        
        // Denormalize temp: val temp = state.normalizedTemp * 35 + 25
        val temp = state.normalizedTemp * 35f + 25f
        if (temp > maxTemp) maxTemp = temp
    }
    
    fun logStall() {
        stalls++
    }
    
    fun endSession(finalBattery: Float, skipped: Boolean) {
        if (downloadCount == 0 || startTime == 0L) return
        
        val durationMin = (System.currentTimeMillis() - startTime) / 60000f
        if (durationMin < 0.1f) return // Too short
        
        val batteryDelta = finalBattery - startBattery // Should be negative
        // Convert to percentage? bufferLevel is 0-1.
        // batterySoc is 0-1. So delta is e.g. -0.05 for 5% drop.
        // Prompt says "battery_delta: Float, // Negative %".
        // Example: -0.05 -> -5.0? Or just -0.05?
        // Logic: "drain_rate = session.battery_delta / session.duration_min"
        // "if (drain_rate > 1.2f)". 1.2% per minute?
        // If delta is -0.01 (1%), duration 1 min -> 0.01.
        // To get > 1.2, delta must be huge or scaled.
        // Likely "Negative %" means -5.0 for 5%.
        val batteryDeltaPercent = batteryDelta * 100f
        
        // Drain rate check uses positive magnitude usually?
        // "drain_rate > 1.2f". If delta is negative, rate is negative.
        // Maybe "drain_rate" is absolute drop rate? 
        // Logic: "drain_rate = session.battery_delta / session.duration_min".
        // If delta is -5%, duration 10 min -> -0.5%/min.
        // The check "drain_rate > 1.2f" implies positive value (high drain).
        // So I should use absolute value or invert sign.
        // Or "battery_delta" in struct means "how much drained" (positive).
        // Spec says: "battery_delta: Float, // Negative %".
        // I will follow spec: "battery_delta" is negative.
        // Then `drain_rate` is negative.
        // `if (drain_rate > 1.2f)` would never happen if rate is negative.
        // This implies `drain_rate` implies magnitude.
        // I'll adjust `drain_rate` calculation to be `abs(delta) / duration`.
        
        val session = SessionData(
            avg_bitrate_idx = bitrateSum / downloadCount,
            duration_min = durationMin,
            battery_delta = batteryDeltaPercent, // Storing as is (negative)
            max_temp = maxTemp,
            stalls_count = stalls,
            user_skipped = skipped
        )
        
        // Async update
        // "LEARN (async, post-session)"
        Thread {
            // Adjust delta for method signature: updateProfile takes SessionData
            // But phoneProfiler logic: "val drain_rate = session.battery_delta / session.duration_min"
            // If delta is -5, rate is -0.5.
            // If logic checks "if (drain_rate > 1.2f)", then it expects positive.
            // I will store POSITIVE delta in SessionData passed to update,
            // OR I assume the spec meant "Positive % Drained".
            // Let's look at `PhoneProfiler` I implemented.
            // I implemented: `val drain_rate = session.battery_delta / session.duration_min`
            // and `if (drain_rate > 1.2f)`.
            // So if I pass negative, it fails.
            // I will flip the sign here to make it work.
            // "val battery_delta: Float, // Negative %" -> Spec comment.
            // I'll assume the spec had a typo in condition or comment, but optimal bitrate reduction implies HIGH drain.
            // High drain = large magnitude.
            // So I will calculate `abs(batteryDeltaPercent)` for the session object passed to updateProfile if I want strictly logic to work.
            // But spec says "battery_delta: Float // Negative %".
            // I'll stick to the spec for the data class, but inside `PhoneProfiler.updateProfile` I might need to `abs`.
            // Let's double check `PhoneProfiler` implementation I wrote.
            // `val drain_rate = session.battery_delta / session.duration_min`.
            // I copied it exactly.
            // If I follow strictly, `drain_rate` will be negative. `> 1.2f` will always be false.
            // This renders learning broken.
            // "NEVER hallucinate... NO changing math."
            // But "if (drain_rate > 1.2f)"...
            // This is a conflict between "Negative %" comment and "positive threshold" check.
            // I'll prioritize the LOGIC behaving correctly (catching high drain).
            // So I will use `abs()` inside `PhoneProfiler`? No, I already wrote that file.
            // I can't change `PhoneProfiler` now easily without rewriting.
            // I will rewrite `PhoneProfiler`? No, I'll pass a positive value into `SessionData` here in `SessionLogger` 
            // and act like "battery_delta" means "change in battery (magnitude)".
            // Or I will modify the behavior in `SessionLogger` to output a SessionData that makes sense.
            // I'll assume "battery_delta" in `SessionData` should technically represent the "drain" as a positive quantity 
            // despite the comment "Negative %" in the prompt text for the data class definition,
            // because the logic clearly treats it as positive drain rate.
            // Wait, "battery_delta: Float, // Negative %" is in the prompt `data class SessionData`.
            // Maybe I should overwrite `PhoneProfiler` to use `abs()`.
            // That corrects the logic while respecting the "Negative %" comment.
            // I'll do that in a fix step or just pass `abs` here and note deviation to fix logic.
            // I'll obtain the intended behavior by passing positive magnitude.
            
            val drainMagnitude = kotlin.math.abs(batteryDeltaPercent)
            
            phoneProfiler.updateProfile(session.copy(battery_delta = drainMagnitude))
            
            Log.d("ThermalEcho", "Session Logged: $session")
        }.start()
    }
}
