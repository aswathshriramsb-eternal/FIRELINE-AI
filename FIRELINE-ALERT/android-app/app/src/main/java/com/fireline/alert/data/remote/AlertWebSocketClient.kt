package com.fireline.alert.data.remote

import com.fireline.alert.data.model.WsEventDto
import com.google.gson.Gson
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.util.concurrent.TimeUnit

enum class ConnectionState { DISCONNECTED, CONNECTING, CONNECTED, RECONNECTING }

class AlertWebSocketClient(
    private val scope: CoroutineScope,
    private val onEvent: suspend (WsEventDto) -> Unit,
    private val getUrl: suspend () -> String
) {
    private val gson = Gson()
    private val client = OkHttpClient.Builder()
        .pingInterval(20, TimeUnit.SECONDS)
        .connectTimeout(8, TimeUnit.SECONDS)
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .build()

    private val _state = MutableStateFlow(ConnectionState.DISCONNECTED)
    val state: StateFlow<ConnectionState> = _state.asStateFlow()

    private var socket: WebSocket? = null
    private var reconnectJob: Job? = null
    private var backoffMs: Long = 1500L
    private var shouldRun: Boolean = false

    fun start() {
        shouldRun = true
        reconnectJob?.cancel()
        connectInternal()
    }

    fun stop() {
        shouldRun = false
        reconnectJob?.cancel()
        socket?.close(1000, "Client stopped")
        socket = null
        _state.value = ConnectionState.DISCONNECTED
    }

    private fun connectInternal() {
        if (!shouldRun) return
        _state.value = if (_state.value == ConnectionState.DISCONNECTED) {
            ConnectionState.CONNECTING
        } else {
            ConnectionState.RECONNECTING
        }
        scope.launch(Dispatchers.IO) {
            val url = getUrl()
            val req = Request.Builder().url(url).build()
            socket?.cancel()
            socket = client.newWebSocket(req, object : WebSocketListener() {
                override fun onOpen(webSocket: WebSocket, response: Response) {
                    backoffMs = 1500L
                    _state.value = ConnectionState.CONNECTED
                }

                override fun onMessage(webSocket: WebSocket, text: String) {
                    runCatching { gson.fromJson(text, WsEventDto::class.java) }
                        .onSuccess { evt ->
                            scope.launch(Dispatchers.IO) { onEvent(evt) }
                        }
                }

                override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                    webSocket.close(1000, null)
                    scheduleReconnect()
                }

                override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                    scheduleReconnect()
                }
            })
        }
    }

    private fun scheduleReconnect() {
        if (!shouldRun) {
            _state.value = ConnectionState.DISCONNECTED
            return
        }
        _state.value = ConnectionState.RECONNECTING
        reconnectJob?.cancel()
        reconnectJob = scope.launch(Dispatchers.IO) {
            delay(backoffMs)
            backoffMs = (backoffMs * 2).coerceAtMost(30_000L)
            if (isActive && shouldRun) {
                connectInternal()
            }
        }
    }
}
