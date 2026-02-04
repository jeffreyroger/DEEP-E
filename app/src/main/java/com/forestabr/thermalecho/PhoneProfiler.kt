package com.forestabr.thermalecho

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import android.os.Build
import kotlin.math.max
import kotlin.math.min

data class SessionData(
    val avg_bitrate_idx: Int,
    val duration_min: Float,
    val battery_delta: Float,      // Negative %
    val max_temp: Float,
    val stalls_count: Int,
    val user_skipped: Boolean
)

data class DeviceProfile(
    val device_model: String,
    var optimal_bitrate_idx: Int = 3,
    var safe_max_bitrate_idx: Int = 5,
    var thermal_efficiency: Float = 0.5f,
    var battery_drain_per_mbps: Float = 0.1f,
    var safe_max_temp: Float = 55.0f,
    var sessions: Int = 0,
    var last_updated: Long = 0
)

class PhoneProfiler(context: Context) : SQLiteOpenHelper(context, "phone_profiles.db", null, 1) {

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("""
            CREATE TABLE profiles (
                device_model TEXT PRIMARY KEY,
                optimal_bitrate_idx INTEGER DEFAULT 3,
                safe_max_bitrate_idx INTEGER DEFAULT 5,
                thermal_efficiency REAL DEFAULT 0.5,
                battery_drain_per_mbps REAL DEFAULT 0.1,
                safe_max_temp REAL DEFAULT 55.0,
                sessions INTEGER DEFAULT 0,
                last_updated INTEGER
            )
        """)
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {}

    fun getProfile(model: String = Build.MODEL): DeviceProfile? {
        val db = readableDatabase
        val cursor = db.query(
            "profiles", null, "device_model = ?", arrayOf(model),
            null, null, null
        )
        
        return if (cursor.moveToFirst()) {
            val p = DeviceProfile(
                device_model = cursor.getString(0),
                optimal_bitrate_idx = cursor.getInt(1),
                safe_max_bitrate_idx = cursor.getInt(2),
                thermal_efficiency = cursor.getFloat(3),
                battery_drain_per_mbps = cursor.getFloat(4),
                safe_max_temp = cursor.getFloat(5),
                sessions = cursor.getInt(6),
                last_updated = cursor.getLong(7)
            )
            cursor.close()
            p
        } else {
            cursor.close()
            null
        }
    }
    
    private fun createDefault(model: String): DeviceProfile {
        val p = DeviceProfile(model)
        val values = ContentValues().apply {
            put("device_model", p.device_model)
            put("optimal_bitrate_idx", p.optimal_bitrate_idx)
            put("safe_max_bitrate_idx", p.safe_max_bitrate_idx)
            put("thermal_efficiency", p.thermal_efficiency)
            put("battery_drain_per_mbps", p.battery_drain_per_mbps)
            put("safe_max_temp", p.safe_max_temp)
            put("sessions", p.sessions)
            put("last_updated", System.currentTimeMillis())
        }
        writableDatabase.insert("profiles", null, values)
        return p
    }
    
    fun saveProfile(p: DeviceProfile) {
        val values = ContentValues().apply {
            put("optimal_bitrate_idx", p.optimal_bitrate_idx)
            put("safe_max_bitrate_idx", p.safe_max_bitrate_idx)
            put("thermal_efficiency", p.thermal_efficiency)
            put("battery_drain_per_mbps", p.battery_drain_per_mbps)
            put("safe_max_temp", p.safe_max_temp)
            put("sessions", p.sessions)
            put("last_updated", System.currentTimeMillis())
        }
        writableDatabase.update("profiles", values, "device_model = ?", arrayOf(p.device_model))
    }

    fun updateProfile(session: SessionData) {
        val model = Build.MODEL
        val profile = getProfile(model) ?: createDefault(model)
        
        // Battery efficiency learning
        val drain_rate = session.battery_delta / session.duration_min
        if (drain_rate > 1.2f) {  // Unhealthy
            profile.optimal_bitrate_idx = max(1, profile.optimal_bitrate_idx - 1)
            profile.thermal_efficiency *= 0.9f
        } else if (drain_rate < 0.4f && session.max_temp < 52f) {
            profile.optimal_bitrate_idx = min(6, profile.optimal_bitrate_idx + 1)
            profile.thermal_efficiency *= 1.05f
        }
        
        // Thermal wall learning
        if (session.max_temp > 62f) {
            profile.safe_max_bitrate_idx = max(2, profile.safe_max_bitrate_idx - 1)
        }
        
        profile.sessions++
        saveProfile(profile)
    }
    
    // Device Sigma Classification
    fun getSigma(model: String = Build.MODEL): Float = when {
        model.contains("Pixel", ignoreCase=true) -> 1.0f
        model.contains("Galaxy S", ignoreCase=true) -> 1.1f
        model.contains("iPad|Tab", ignoreCase=true) -> 0.6f
        model.contains("Fold|Flip", ignoreCase=true) -> 1.3f
        else -> 1.0f
    }
}
