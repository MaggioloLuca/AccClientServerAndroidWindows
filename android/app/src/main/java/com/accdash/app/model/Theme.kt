package com.accdash.app.model

import androidx.compose.ui.graphics.Color
import org.json.JSONException
import org.json.JSONObject

/**
 * Colours and ranges, keyed "section.key" exactly like the server's theme.ini.
 * [values] holds only what the server sent; anything missing or invalid uses [DEFAULTS].
 */
data class Theme(private val values: Map<String, String> = emptyMap()) {
    fun color(key: String): Color =
        parse(values[key]) ?: parse(DEFAULTS[key]) ?: Color.Magenta // magenta = unknown key (a bug)

    fun num(key: String): Double =
        values[key]?.toDoubleOrNull() ?: DEFAULTS.getValue(key).toDouble()

    companion object {
        fun fromJson(text: String): Theme? = try {
            val root = JSONObject(text)
            val map = HashMap<String, String>()
            for (section in root.keys()) {
                val s = root.optJSONObject(section) ?: continue
                for (key in s.keys()) map["$section.$key"] = s.get(key).toString()
            }
            Theme(map)
        } catch (e: JSONException) {
            null
        }

        private fun parse(s: String?): Color? = s?.let {
            try {
                Color(android.graphics.Color.parseColor(it))
            } catch (e: IllegalArgumentException) {
                null
            }
        }

        /** Must mirror server/theme.ini. */
        val DEFAULTS: Map<String, String> = buildMap {
            for ((flag, bg, text) in listOf(
                Triple("blue", "#1E66F5", "#FFFFFF"),
                Triple("yellow", "#FFEA5F", "#000000"),
                Triple("black", "#202020", "#FFFFFF"),
                Triple("white", "#FFFFFF", "#000000"),
                Triple("checkered", "#FFFFFF", "#000000"),
                Triple("penalty", "#8E24AA", "#FFFFFF"),
                Triple("green", "#2E7D32", "#FFFFFF"),
                Triple("orange", "#F57C00", "#000000"),
            )) {
                put("flags.${flag}_bg", bg)
                put("flags.${flag}_text", text)
            }
            put("tyres.temp_cold_max", "75")
            put("tyres.temp_ok_max", "95")
            put("tyres.temp_hot_max", "105")
            put("tyres.color_cold", "#6FD3FF")
            put("tyres.color_ok", "#5BFF6E")
            put("tyres.color_warm", "#FFEA5F")
            put("tyres.color_hot", "#FF5A5A")
            put("tyres.card_text", "#000000")
            put("tyres.pressure_min", "26.8")
            put("tyres.pressure_max", "27.8")
            put("tyres.pressure_warn_margin", "1.0")
            put("tyres.pressure_ok", "#5BFF6E")
            put("tyres.pressure_warn", "#FFA726")
            put("tyres.pressure_bad", "#FF5A5A")
            put("delta.ahead", "#5BFF6E")
            put("delta.behind", "#FF5A5A")
            put("delta.neutral", "#D9D9D9")
            put("delta.text", "#000000")
            put("laptime.invalid", "#FF5A5A")
            put("sectors.pending", "#D9D9D9")
            put("sectors.slower", "#FFEA5F")
            put("sectors.personal_best", "#5BFF6E")
            put("sectors.session_best", "#FF55FF")
            put("sectors.text", "#000000")
        }
    }
}
