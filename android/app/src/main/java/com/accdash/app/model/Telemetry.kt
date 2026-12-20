package com.accdash.app.model

import org.json.JSONArray
import org.json.JSONException
import org.json.JSONObject

data class Tyre(val pressurePsi: Double, val coreTempC: Double)

/** [grip]: green | fast | optimum | greasy | damp | wet | flooded (null if unknown). */
data class Env(val airC: Double, val trackC: Double, val grip: String?)

/** One lap; times in ms, [splits] are sector times (null = not completed). */
data class Lap(val ms: Int?, val splits: List<Int?>, val invalid: Boolean)

/** [state]: pending | yellow | green | purple (decided by the server). */
data class Sector(val ms: Int?, val state: String)

/** The big lap time: running lap, or the finished lap while [frozen] (state: live|purple|green|yellow|invalid). */
data class LapTime(val ms: Int?, val frozen: Boolean, val state: String)

data class Laps(
    val deltaMs: Int?,
    val lapTime: LapTime?,
    val current: Lap?,
    val last: Lap?,
    val best: Lap?,
    val sessionBest: Lap?,
    val sectors: List<Sector>,
)

/** One frame from the server (see docs/protocol.md). [tyres] is empty when ACC is off. */
data class Telemetry(
    val status: String,
    val flag: String,
    val tyres: Map<String, Tyre>,
    val env: Env?,
    val laps: Laps?,
) {
    companion object {
        val WHEELS = listOf("FL", "FR", "RL", "RR")

        fun parse(text: String): Telemetry? = try {
            val o = JSONObject(text)
            if (o.optInt("v") != 1 || o.optString("type") != "telemetry") {
                null
            } else {
                val tyres = HashMap<String, Tyre>()
                o.optJSONObject("tyres")?.let { t ->
                    for (w in WHEELS) {
                        t.optJSONObject(w)?.let {
                            tyres[w] = Tyre(it.getDouble("pressure_psi"), it.getDouble("core_temp_c"))
                        }
                    }
                }
                Telemetry(
                    status = o.optString("status", "off"),
                    flag = o.optString("flag", "none"),
                    tyres = tyres,
                    env = o.optJSONObject("env")?.let { Env(it.getDouble("air_c"), it.getDouble("track_c"), it.optString("grip").ifEmpty { null }) },
                    laps = o.optJSONObject("laps")?.let(::parseLaps),
                )
            }
        } catch (e: JSONException) {
            null
        }

        private fun JSONObject.intOrNull(key: String): Int? =
            if (!has(key) || isNull(key)) null else getInt(key)

        private fun JSONArray.intOrNull(i: Int): Int? = if (isNull(i)) null else getInt(i)

        private fun parseLap(o: JSONObject?): Lap? {
            if (o == null) return null
            val arr = o.optJSONArray("splits")
            val splits = if (arr == null) emptyList() else List(arr.length()) { arr.intOrNull(it) }
            return Lap(o.intOrNull("ms"), splits, o.optBoolean("invalid"))
        }

        private fun parseLaps(o: JSONObject): Laps {
            val sec = o.optJSONArray("sectors")
            val sectors = if (sec == null) emptyList() else List(sec.length()) {
                val s = sec.getJSONObject(it)
                Sector(s.intOrNull("ms"), s.optString("state", "pending"))
            }
            return Laps(
                deltaMs = o.intOrNull("delta_ms"),
                lapTime = o.optJSONObject("lap_time")?.let {
                    LapTime(it.intOrNull("ms"), it.optBoolean("frozen"), it.optString("state", "live"))
                },
                current = parseLap(o.optJSONObject("current")),
                last = parseLap(o.optJSONObject("last")),
                best = parseLap(o.optJSONObject("best")),
                sessionBest = parseLap(o.optJSONObject("session_best")),
                sectors = sectors,
            )
        }
    }
}
