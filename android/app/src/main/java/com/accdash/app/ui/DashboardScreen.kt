package com.accdash.app.ui

import androidx.compose.foundation.BorderStroke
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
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
private const val TEMP_HOT = 105.0      // 95..105 = orange, above = red

private val Cold = Color(0xFF4FC3F7)
private val Good = Color(0xFF66BB6A)
private val Warn = Color(0xFFFFA726)
private val Bad = Color(0xFFEF5350)

private fun tempColor(c: Double) = when {
    c < TEMP_COLD -> Cold
    c <= TEMP_OK_MAX -> Good
    c <= TEMP_HOT -> Warn
    else -> Bad
}

private fun pressureColor(psi: Double) = when {
    psi in PRESSURE_MIN_OK..PRESSURE_MAX_OK -> Good
    psi in (PRESSURE_MIN_OK - PRESSURE_WARN)..(PRESSURE_MAX_OK + PRESSURE_WARN) -> Warn
    else -> Bad
}

@Composable
fun DashboardScreen(state: UiState) {
    Surface(color = Color.Black, modifier = Modifier.fillMaxSize()) {
        Column(Modifier.safeDrawingPadding().padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            FlagBanner(state.telemetry?.flag ?: "none")
            Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
                val t = state.telemetry
                when {
                    state.conn is Conn.Searching -> Message("Searching for the ACC server…")
                    state.conn is Conn.Connecting -> Message("Connecting to ${state.conn.host}…")
                    t == null || t.status == "off" -> Message("Waiting for ACC…")
                    else -> TyreGrid(t)
                }
            }
        }
    }
}

@Composable
private fun Message(text: String) =
    Text(text, color = Color.Gray, fontSize = 24.sp, textAlign = TextAlign.Center)

@Composable
private fun TyreGrid(t: Telemetry) {
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        for (row in listOf(listOf("FL", "FR"), listOf("RL", "RR"))) {
            Row(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                for (w in row) TyreCard(w, t.tyres[w], Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun TyreCard(wheel: String, tyre: Tyre?, modifier: Modifier) {
    val tc = tyre?.let { tempColor(it.coreTempC) } ?: Color.DarkGray
    Surface(
        modifier = modifier.fillMaxSize(),
        color = Color(0xFF14181C),
        shape = RoundedCornerShape(16.dp),
        border = BorderStroke(3.dp, tc),
    ) {
        Column(Modifier.padding(8.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
            Text(wheel, color = Color.Gray, fontSize = 16.sp)
            Text(
                tyre?.let { "%.0f°C".format(it.coreTempC) } ?: "–",
                color = tc, fontSize = 56.sp, fontWeight = FontWeight.Bold,
            )
            Text(
                tyre?.let { "%.1f psi".format(it.pressurePsi) } ?: "–",
                color = tyre?.let { pressureColor(it.pressurePsi) } ?: Color.DarkGray,
                fontSize = 36.sp, fontWeight = FontWeight.SemiBold,
            )
        }
    }
}

@Composable
private fun FlagBanner(flag: String) {
    val (bg, fg) = when (flag) {
        "blue" -> Color(0xFF1E66F5) to Color.White
        "yellow" -> Color(0xFFFFD600) to Color.Black
        "black" -> Color(0xFF202020) to Color.White
        "white" -> Color.White to Color.Black
        "checkered" -> Color.White to Color.Black
        "penalty" -> Color(0xFF8E24AA) to Color.White
        "green" -> Color(0xFF2E7D32) to Color.White
        "orange" -> Color(0xFFF57C00) to Color.Black
        else -> Color.Transparent to Color.Transparent
    }
    Box(
        Modifier.fillMaxWidth().height(52.dp).background(bg, RoundedCornerShape(10.dp)),
        contentAlignment = Alignment.Center,
    ) {
        if (flag != "none") Text("${flag.uppercase()} FLAG", color = fg, fontSize = 26.sp, fontWeight = FontWeight.Bold)
    }
}
