package com.accdash.app.net

import android.content.Context
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.net.wifi.WifiManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.merge
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import org.json.JSONException
import org.json.JSONObject
import java.io.IOException
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.Inet4Address
import java.net.InetSocketAddress

data class Endpoint(val host: String, val port: Int, val path: String = "/live") {
    val url get() = "ws://$host:$port$path"
}

/** Finds the server via mDNS (`_accdash._tcp`) and the UDP beacon on port 47800, whichever answers first. */
class Discovery(context: Context) {
    private val app = context.applicationContext

    fun endpoints(): Flow<Endpoint> = merge(mdns(), beacon())

    private fun mdns(): Flow<Endpoint> = callbackFlow {
        val nsd = app.getSystemService(Context.NSD_SERVICE) as NsdManager
        val listener = object : NsdManager.DiscoveryListener {
            override fun onServiceFound(info: NsdServiceInfo) {
                @Suppress("DEPRECATION")
                nsd.resolveService(info, object : NsdManager.ResolveListener {
                    override fun onResolveFailed(si: NsdServiceInfo, errorCode: Int) {}
                    override fun onServiceResolved(si: NsdServiceInfo) {
                        val host = si.host as? Inet4Address ?: return
                        trySend(Endpoint(host.hostAddress!!, si.port))
                    }
                })
            }
            override fun onServiceLost(info: NsdServiceInfo) {}
            override fun onDiscoveryStarted(serviceType: String) {}
            override fun onDiscoveryStopped(serviceType: String) {}
            override fun onStartDiscoveryFailed(serviceType: String, errorCode: Int) {}
            override fun onStopDiscoveryFailed(serviceType: String, errorCode: Int) {}
        }
        runCatching { nsd.discoverServices("_accdash._tcp", NsdManager.PROTOCOL_DNS_SD, listener) }
        awaitClose { runCatching { nsd.stopServiceDiscovery(listener) } }
    }

    private fun beacon(): Flow<Endpoint> = callbackFlow {
        val wifi = app.applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
        val lock = wifi.createMulticastLock("accdash").apply { setReferenceCounted(false) }
        runCatching { lock.acquire() }
        val socket = try {
            DatagramSocket(null).apply {
                reuseAddress = true
                bind(InetSocketAddress(BEACON_PORT))
            }
        } catch (e: IOException) {
            runCatching { lock.release() }
            close()
            return@callbackFlow
        }
        val job = launch(Dispatchers.IO) {
            val buf = ByteArray(512)
            while (isActive) {
                try {
                    val p = DatagramPacket(buf, buf.size)
                    socket.receive(p)
                    val o = JSONObject(String(p.data, 0, p.length))
                    if (o.has("accdash")) {
                        trySend(Endpoint(p.address.hostAddress!!, o.getInt("port"), o.optString("path", "/live")))
                    }
                } catch (e: JSONException) {
                    // not ours
                } catch (e: IOException) {
                    break // socket closed
                }
            }
        }
        awaitClose {
            socket.close()
            job.cancel()
            runCatching { lock.release() }
        }
    }.flowOn(Dispatchers.IO)

    companion object {
        const val BEACON_PORT = 47800
    }
}
