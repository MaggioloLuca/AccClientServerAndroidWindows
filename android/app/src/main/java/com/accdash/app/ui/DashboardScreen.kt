package com.accdash.app.ui

import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.keyframes
import androidx.compose.animation.core.rememberInfiniteTransition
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
import androidx.compose.runtime.getValue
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
import com.accdash.app.model.Theme
import com.accdash.app.model.Tyre
import com.accdash.app.net.Conn
import com.accdash.app.net.UiState

// Colours and ranges come from the server's theme.ini (see model/Theme.kt for the defaults).
private val Tabular = TextStyle(fontFeatureSettings = "tnum")
private val FLAGS = setOf("blue", "yellow", "black", "white", "checkered", "penalty", "green", "orange")

private fun tempColor(th: Theme, c: Double) = when {
    c < th.num("tyres.temp_cold_max") -> th.color("tyres.color_cold")
    c <= th.num("tyres.temp_ok_max") -> th.color("tyres.color_ok")
    c <= th.num("tyres.temp_hot_max") -> th.color("tyres.color_warm")
    else -> th.color("tyres.color_hot")
}

private fun pressureColor(th: Theme, psi: Double): Color {
    val lo = th.num("tyres.pressure_min")
    val hi = th.num("tyres.pressure_max")
    val margin = th.num("tyres.pressure_warn_margin")
    return when {
        psi in lo..hi -> th.color("tyres.pressure_ok")
        psi in (lo - margin)..(hi + margin) -> th.color("tyres.pressure_warn")
        else -> th.color("tyres.pressure_bad")
    }
}

private fun sectorColor(th: Theme, state: String) = when (state) {
    "purple" -> th.color("sectors.session_best")
    "green" -> th.color("sectors.personal_best")
    "yellow" -> th.color("sectors.slower")
    else -> th.color("sectors.pending")
}

/** Frozen lap time colour: same rules as the sectors, red when the lap is invalid. */
private fun lapTimeColor(th: Theme, state: String) = when (state) {
    "invalid" -> th.color("laptime.invalid")
    "live" -> Color.White
    else -> sectorColor(th, state)
}

/** 1 while off; blinks between visible and dim (about 1.2 Hz) while [active]. */
@Composable
private fun flashAlpha(active: Boolean): Float {
    val transition = rememberInfiniteTransition(label = "flash")
    val a by transition.animateFloat(
        initialValue = 1f, targetValue = 0.12f,
        animationSpec = infiniteRepeatable(keyframes {
            durationMillis = 800
            1f at 0
            1f at 399
            0.12f at 400
            0.12f at 799
        }),
        label = "flashAlpha",
    )
    return if (active) a else 1f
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
                else -> Dashboard(t, state.theme)
            }
        }
    }
}

@Composable
private fun Message(text: String) =
    Text(text, color = Color.Gray, fontSize = 24.sp, textAlign = TextAlign.Center)

@Composable
private fun Dashboard(t: Telemetry, th: Theme) {
    Row(Modifier.fillMaxSize(), horizontalArrangement = Arrangement.spacedBy(24.dp)) {
        TyreGrid(t, th, Modifier.weight(1f))
        RightPanel(t, th, Modifier.weight(1f))
    }
}

// ---------------------------------------------------------------- tyres
@Composable
private fun TyreGrid(t: Telemetry, th: Theme, modifier: Modifier) {
    Column(modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(20.dp)) {
        for (row in listOf(listOf("FL", "FR"), listOf("RL", "RR"))) {
            Row(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(20.dp)) {
                for (w in row) TyreCard(t.tyres[w], th, Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun TyreCard(tyre: Tyre?, th: Theme, modifier: Modifier) {
    Box(
        modifier.fillMaxSize().background(
            tyre?.let { tempColor(th, it.coreTempC) } ?: th.color("sectors.pending"),
            RoundedCornerShape(20.dp),
        ),
        contentAlignment = Alignment.Center,
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(
                tyre?.let { "%.0f° C".format(it.coreTempC) } ?: "–",
                color = th.color("tyres.card_text"), fontSize = 48.sp, fontWeight = FontWeight.ExtraBold,
            )
            // pressure sits on a black pill so its own colour (ok / off-window) stays readable
            Text(
                tyre?.let { "%.1f psi".format(it.pressurePsi) } ?: "–",
                color = tyre?.let { pressureColor(th, it.pressurePsi) } ?: Color.Gray,
                fontSize = 26.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.padding(top = 6.dp)
                    .background(Color.Black, RoundedCornerShape(50)).padding(horizontal = 14.dp, vertical = 3.dp),
            )
        }
    }
}

// ---------------------------------------------------------------- right column
@Composable
private fun RightPanel(t: Telemetry, th: Theme, modifier: Modifier) {
    val laps = t.laps
    Column(modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        FlagBanner(t.flag, th)
        Info(t, laps, Modifier.weight(1f))
        val lt = laps?.lapTime
        val frozen = lt?.frozen == true
        val flash = flashAlpha(frozen)
        Text(
            lapTime(lt?.ms ?: laps?.current?.ms),
            color = if (frozen) lapTimeColor(th, lt!!.state).copy(alpha = flash) else Color.White,
            fontSize = 64.sp, fontWeight = FontWeight.Bold, style = Tabular,
            textAlign = TextAlign.Center, modifier = Modifier.fillMaxWidth(),
        )
        Delta(laps?.deltaMs, th)
        Row(Modifier.fillMaxWidth().height(72.dp), horizontalArrangement = Arrangement.spacedBy(14.dp)) {
            for (i in 0 until 3) SectorBox(laps?.sectors?.getOrNull(i), th, Modifier.weight(1f))
        }
    }
}

@Composable
private fun Info(t: Telemetry, laps: Laps?, modifier: Modifier) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
        t.env?.let {
            val grip = it.grip?.let { g -> "   " + g.uppercase() } ?: ""
            InfoLine("AT %.0f°   TR %.0f°%s".format(it.airC, it.trackC, grip))
        }
        laps?.best?.let { InfoLine("PB   ${lapTime(it.ms)}    ${splitsText(it)}") }
        laps?.sessionBest?.let { InfoLine("FASTEST   ${lapTime(it.ms)}    ${splitsText(it)}") }
    }
}

@Composable
private fun InfoLine(text: String) =
    Text(text, color = Color(0xFFB0B0B0), fontSize = 17.sp, style = Tabular, modifier = Modifier.padding(vertical = 2.dp))

@Composable
private fun Delta(deltaMs: Int?, th: Theme) {
    val bg = when {
        deltaMs == null -> th.color("delta.neutral")
        deltaMs < 0 -> th.color("delta.ahead")
        deltaMs > 0 -> th.color("delta.behind")
        else -> th.color("delta.neutral")
    }
    Box(Modifier.fillMaxWidth().height(84.dp).background(bg, RoundedCornerShape(16.dp)), contentAlignment = Alignment.Center) {
        Text(
            deltaMs?.let { "%+.2f".format(it / 1000.0) } ?: "—",
            color = th.color("delta.text"), fontSize = 54.sp, fontWeight = FontWeight.ExtraBold, style = Tabular,
        )
    }
}

@Composable
private fun SectorBox(sector: Sector?, th: Theme, modifier: Modifier) {
    Box(
        modifier.fillMaxSize().background(sectorColor(th, sector?.state ?: "pending"), RoundedCornerShape(16.dp)),
        contentAlignment = Alignment.Center,
    ) {
        if (sector?.ms != null) {
            Text(sectorTime(sector.ms), color = th.color("sectors.text"), fontSize = 24.sp, fontWeight = FontWeight.Bold, style = Tabular)
        }
    }
}

@Composable
private fun FlagBanner(flag: String, th: Theme) {
    val known = flag in FLAGS
    Box(
        Modifier.fillMaxWidth().height(76.dp)
            .background(if (known) th.color("flags.${flag}_bg") else Color.Transparent, RoundedCornerShape(14.dp)),
        contentAlignment = Alignment.Center,
    ) {
        if (known) Text("${flag.uppercase()} FLAG", color = th.color("flags.${flag}_text"), fontSize = 36.sp, fontWeight = FontWeight.ExtraBold)
    }
}
