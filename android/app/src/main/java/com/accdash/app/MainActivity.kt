package com.accdash.app

import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.lifecycle.lifecycleScope
import com.accdash.app.net.TelemetryClient
import com.accdash.app.ui.DashboardScreen
import com.accdash.app.ui.theme.ACCDashboardTheme

class MainActivity : ComponentActivity() {
    private lateinit var client: TelemetryClient

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        WindowCompat.getInsetsController(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
        client = TelemetryClient(applicationContext)
        setContent {
            ACCDashboardTheme {
                val state by client.state.collectAsState()
                DashboardScreen(state)
            }
        }
    }

    override fun onStart() {
        super.onStart()
        client.start(lifecycleScope)
    }

    override fun onStop() {
        client.stop()
        super.onStop()
    }
}
