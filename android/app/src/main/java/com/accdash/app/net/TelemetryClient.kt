package com.accdash.app.net

import android.content.Context
import com.accdash.app.model.Telemetry
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.coroutines.resume

sealed interface Conn {
    data object Searching : Conn
    data class Connecting(val host: String) : Conn
    data object Connected : Conn
}

data class UiState(val conn: Conn = Conn.Searching, val telemetry: Telemetry? = null)

/** Discovers the server, keeps a WebSocket open to it and reconnects forever. */
class TelemetryClient(context: Context) {
    private val discovery = Discovery(context)
    private val http = OkHttpClient.Builder()
        .pingInterval(5, TimeUnit.SECONDS)
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .build()
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state.asStateFlow()
    private var job: Job? = null

    fun start(scope: CoroutineScope) {
        if (job?.isActive == true) return
        job = scope.launch {
            var endpoint: Endpoint? = null
            while (isActive) {
                val ep = endpoint ?: run {
                    _state.value = UiState(Conn.Searching)
                    discovery.endpoints().first()
                }
                _state.value = UiState(Conn.Connecting(ep.host))
                val wasOpen = connect(ep)
                endpoint = if (wasOpen) ep else null // never opened: server moved, rediscover
                _state.value = UiState(Conn.Connecting(ep.host))
                delay(1500)
            }
        }
    }

    fun stop() {
        job?.cancel()
        job = null
    }

    /** Suspends until the socket closes. Returns true if it had opened. */
    private suspend fun connect(ep: Endpoint): Boolean = suspendCancellableCoroutine { cont ->
        val opened = AtomicBoolean(false)
        val ws = http.newWebSocket(Request.Builder().url(ep.url).build(), object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                opened.set(true)
                _state.update { it.copy(conn = Conn.Connected) }
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                Telemetry.parse(text)?.let { t -> _state.update { it.copy(telemetry = t) } }
            }

            override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                webSocket.close(1000, null)
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                if (cont.isActive) cont.resume(opened.get())
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                if (cont.isActive) cont.resume(opened.get())
            }
        })
        cont.invokeOnCancellation { ws.cancel() }
    }
}
