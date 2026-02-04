package com.forestabr.thermalecho

class ThermalModel {
    private val Rth = 0.12f  // K/W (calibrated)
    private val Cth = 450.0f // J/K
    private val tau = Rth * Cth  // Thermal time constant
    private val T_ambient = 25.0f // °C
    
    // State for dT/dt smoothing
    // Assuming dt = 0.1s for updateDTdt as per python implementation 10Hz?
    // Prompt says "StepsAhead... dt: Float = 2.0f // 2s per segment" for forecast
    // For updateDTdt, it seems to be called at 50ms interval (Telemetry Sources 50ms cadence).
    // The prompt shows: fun updateDTdt(newT: Float, alpha: Float = 0.1f): Float
    // It references "dt" inside the function but dt is not passed. I will assume dt is a member or constant.
    // Given 50ms cadence, dt = 0.05f.
    // Wait, the prompt code snippet shows:
    // fun updateDTdt(newT: Float, alpha: Float = 0.1f): Float {
    //     dTdt_ema = alpha * ((newT - prevT) / dt) + (1f - alpha) * dTdt_ema
    //     prevT = newT
    //     return dTdt_ema
    // }
    // I need to define prevT, dTdt_ema and dt.
    // Telemetry Sources say "50ms cadence". So dt = 0.05f? Or is it the 100ms from the original paper?
    // Let's use 0.05f (50ms) as per "Telemetry Sources (50ms cadence)".

    private var prevT: Float = 25.0f
    private var dTdt_ema: Float = 0.0f
    private val dt_telemetry: Float = 0.05f // 50ms for telemetry updates

    fun forecastTemperature(
        currentT: Float, 
        P_total: Float, 
        stepsAhead: Int = 3,
        dt: Float = 2.0f  // 2s per segment
    ): Float {
        var T = currentT
        repeat(stepsAhead) {
            T = T + ((P_total * Rth - (T - T_ambient)) * dt) / tau
        }
        return T
    }
    
    // dT/dt smoothing (exponential moving average)
    fun updateDTdt(newT: Float, alpha: Float = 0.1f): Float {
        dTdt_ema = alpha * ((newT - prevT) / dt_telemetry) + (1f - alpha) * dTdt_ema
        prevT = newT
        return dTdt_ema
    }
    
    // Helper to start state
    fun reset(initialT: Float) {
        prevT = initialT
        dTdt_ema = 0.0f
    }
}
