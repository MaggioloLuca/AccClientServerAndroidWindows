package com.accdash.app.model

import org.json.JSONException
import org.json.JSONObject

data class Tyre(val pressurePsi: Double, val coreTempC: Double)

/** One frame from the server (see docs/protocol.md). [tyres] is empty when ACC is off. */
data class Telemetry(val status: String, val flag: String, val tyres: Map<String, Tyre>) {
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
                Telemetry(o.optString("status", "off"), o.optString("flag", "none"), tyres)
            }
        } catch (e: JSONException) {
            null
        }
    }
}
