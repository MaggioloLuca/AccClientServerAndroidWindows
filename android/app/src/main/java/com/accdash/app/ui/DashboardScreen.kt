package com.accdash.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.accdash.app.model.Lap
import com.accdash.app.model.Laps
import com.accdash.app.model.Sector
import com.accdash.app.model.Telemetry
import com.accdash.app.model.Tyre
import com.accdash.app.net.Conn
import com.accdash.app.net.UiState

// Tune these to your car/compound. Pressure in PSI, temperature in Celsius.
private const val PRESSURE_MIN_OK = 26.8
private const val PRESSURE_MAX_OK = 27.8
private const val PRESSURE_WARN = 1.0   // within this of the window = orange, beyond = red
private const val TEMP_COLD = 75.0      // below = blue
private const val TEMP_OK_MAX = 95.0    // 75..95 = green
private const val TEMP_HOT = 105.0      // 95..105 = yellow, above = red

private val Blue = Color(0xFF6FD3FF)
private val Green = Color(0xFF5BFF6E)
private val Yellow = Color(0xFFFFEA5F)
private val Red = Color(0xFFFF5A5A)
private val Purple = Color(0xFFFF55FF)
private val Gray = Color(0xFFD9D9D9)
private val Orange = Color(0xFFFFA726)
private val Tabular = TextStyle(fontFeatureSettings = "tnum")

private fun tempColor(c: Double) = when {
    c < TEMP_COLD -> Blue
    c <= TEMP_OK_MAX -> Green
    c <= TEMP_HOT -> Yellow
    else -> Red
}

private fun pressureColor(psi: Double) = when {
    psi in PRESSURE_MIN_OK..PRESSURE_MAX_OK -> Green
    psi in (PRESSURE_MIN_OK - PRESSURE_WARN)..(PRESSURE_MAX_OK + PRESSURE_WARN) -> Orange
    else -> Red
}

private fun sectorColor(state: String) = when (state) {
    "purple" -> Purple
    "green" -> Green
    "yellow" -> Yellow
    else -> Gray
}

/** 88800 -> "1:28.800"; null -> "-:--.---" */
private fun lapTime(ms: Int?): String {
    if (ms == null) return "-:--.---"
    return "%d:%02d.%03d".format(ms / 60000, ms / 1000 % 60, ms % 1000)
}

/** 29100 -> "29.100" */
private fun sectorTime(ms: Int?) = if (ms == null) "--.---" else "%.3f".format(ms / 1000.0)

private fun splitsText(lap: Lap?) =
    if (lap == null) "" else (0 until 3).joinToString("  ·  ") { sectorTime(lap.splits.getOrNull(it)) }

@Composable
fun DashboardScreen(state: UiState) {
    Surface(color = Color.Black, modifier = Modifier.fillMaxSize()) {
        Box(Modifier.safeDrawingPadding().padding(16.dp), contentAlignment = Alignment.Center) {
            val t = state.telemetry
            when {
                state.conn is Conn.Searching -> Message("Searching for the ACC server…")
                state.conn is Conn.Connecting -> Message("Connecting to ${state.conn.host}…")
                t == null || t.status == "off" -> Message("Waiting for ACC…")
                else -> Dashboard(t)
            }
        }
    }
}

@Composable
private fun Message(text: String) =
    Text(text, color = Color.Gray, fontSize = 24.sp, textAlign = TextAlign.Center)

@Composable
private fun Dashboard(t: Telemetry) {
    Row(Modifier.fillMaxSize(), horizontalArrangement = Arrangement.spacedBy(24.dp)) {
        TyreGrid(t, Modifier.weight(1f))
        RightPanel(t, Modifier.weight(1f))
    }
}

// ---------------------------------------------------------------- tyres
@Composable
private fun TyreGrid(t: Telemetry, modifier: Modifier) {
    Column(modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(20.dp)) {
        for (row in listOf(listOf("FL", "FR"), listOf("RL", "RR"))) {
            Row(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(20.dp)) {
                for (w in row) TyreCard(t.tyres[w], Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun TyreCard(tyre: Tyre?, modifier: Modifier) {
    Box(
        modifier.fillMaxSize().background(tyre?.let { tempColor(it.coreTempC) } ?: Gray, RoundedCornerShape(20.dp)),
        contentAlignment = Alignment.Center,
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(
                tyre?.let { "%.0f° C".format(it.coreTempC) } ?: "–",
                color = Color.Black, fontSize = 48.sp, fontWeight = FontWeight.ExtraBold,
            )
            // pressure sits on a black pill so its own colour (ok / off-window) stays readable
            Text(
                tyre?.let { "%.1f psi".format(it.pressurePsi) } ?: "–",
                color = tyre?.let { pressureColor(it.pressurePsi) } ?: Color.Gray,
                fontSize = 26.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(top = 6.dp)
                    .background(Color.Black, RoundedCornerShape(50)).padding(horizontal = 14.dp, vertical = 3.dp),
            )
        }
    }
}

// ---------------------------------------------------------------- right column
@Composable
private fun RightPanel(t: Telemetry, modifier: Modifier) {
    val laps = t.laps
    Column(modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        FlagBanner(t.flag)
        Info(t, laps, Modifier.weight(1f))
        Text(
            lapTime(laps?.current?.ms),
            color = Color.White, fontSize = 64.sp, fontWeight = FontWeight.Bold, style = Tabular,
            textAlign = TextAlign.Center, modifier = Modifier.fillMaxWidth(),
        )
        Delta(laps?.deltaMs)
        Row(Modifier.fillMaxWidth().height(72.dp), horizontalArrangement = Arrangement.spacedBy(14.dp)) {
            for (i in 0 until 3) SectorBox(laps?.sectors?.getOrNull(i), Modifier.weight(1f))
        }
    }
}

@Composable
private fun Info(t: Telemetry, laps: Laps?, modifier: Modifier) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
        t.env?.let {
            InfoLine("AIR %.0f°   TRACK %.0f°".format(it.airC, it.trackC))
        }
        laps?.best?.let { InfoLine("PB   ${lapTime(it.ms)}    ${splitsText(it)}") }
        laps?.sessionBest?.let { InfoLine("FASTEST   ${lapTime(it.ms)}    ${splitsText(it)}") }
    }
}

@Composable
private fun InfoLine(text: String) =
    Text(text, color = Color(0xFFB0B0B0), fontSize = 17.sp, style = Tabular, modifier = Modifier.padding(vertical = 2.dp))

@Composable
private fun Delta(deltaMs: Int?) {
    val bg = when {
        deltaMs == null -> Gray
        deltaMs < 0 -> Green
        deltaMs > 0 -> Red
        else -> Gray
    }
    Box(Modifier.fillMaxWidth().height(84.dp).background(bg, RoundedCornerShape(16.dp)), contentAlignment = Alignment.Center) {
        Text(
            deltaMs?.let { "%+.2f".format(it / 1000.0) } ?: "—",
            color = Color.Black, fontSize = 54.sp, fontWeight = FontWeight.ExtraBold, style = Tabular,
        )
    }
}

@Composable
private fun SectorBox(sector: Sector?, modifier: Modifier) {
    Box(
        modifier.fillMaxSize().background(sectorColor(sector?.state ?: "pending"), RoundedCornerShape(16.dp)),
        contentAlignment = Alignment.Center,
    ) {
        if (sector?.ms != null) {
            Text(sectorTime(sector.ms), color = Color.Black, fontSize = 24.sp, fontWeight = FontWeight.Bold, style = Tabular)
        }
    }
}

@Composable
private fun FlagBanner(flag: String) {
    val (bg, fg) = when (flag) {
        "blue" -> Color(0xFF1E66F5) to Color.White
        "yellow" -> Yellow to Color.Black
        "black" -> Color(0xFF202020) to Color.White
        "white" -> Color.White to Color.Black
        "checkered" -> Color.White to Color.Black
        "penalty" -> Color(0xFF8E24AA) to Color.White
        "green" -> Color(0xFF2E7D32) to Color.White
        "orange" -> Color(0xFFF57C00) to Color.Black
        else -> Color.Transparent to Color.Transparent
    }
    Box(
        Modifier.fillMaxWidth().height(76.dp).background(bg, RoundedCornerShape(14.dp)),
        contentAlignment = Alignment.Center,
    ) {
        if (flag != "none") Text("${flag.uppercase()} FLAG", color = fg, fontSize = 36.sp, fontWeight = FontWeight.ExtraBold)
    }
}
