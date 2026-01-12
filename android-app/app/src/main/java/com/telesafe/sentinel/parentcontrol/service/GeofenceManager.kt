package com.telesafe.sentinel.parentcontrol.service

import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import androidx.core.content.ContextCompat
import android.Manifest
import com.google.android.gms.location.*
import com.telesafe.sentinel.parentcontrol.domain.model.Geofence as GeofenceModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/**
 * Менеджер для управления геозонами (виртуальными границами)
 */
class GeofenceManager(private val context: Context) {

    private val geofencingClient: GeofencingClient = LocationServices.getGeofencingClient(context)
    private val pendingIntent: PendingIntent by lazy {
        val intent = Intent(context, GeofenceBroadcastReceiver::class.java)
        PendingIntent.getBroadcast(
            context,
            0,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
    }

    private val _geofenceEvents = MutableStateFlow<List<GeofenceEvent>>(emptyList())
    val geofenceEvents: StateFlow<List<GeofenceEvent>> = _geofenceEvents

    private val activeGeofences = mutableListOf<GeofenceModel>()

    /**
     * Добавить геозону для отслеживания
     */
    fun addGeofence(geofence: GeofenceModel, onSuccess: () -> Unit, onError: (Exception) -> Unit) {
        // Проверяем разрешения
        if (ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) 
            != PackageManager.PERMISSION_GRANTED) {
            onError(SecurityException("Требуется разрешение ACCESS_FINE_LOCATION"))
            return
        }
        
        val geofenceRequest = Geofence.Builder()
            .setRequestId(geofence.id)
            .setCircularRegion(
                geofence.latitude,
                geofence.longitude,
                geofence.radius
            )
            .setExpirationDuration(Geofence.NEVER_EXPIRE)
            .setTransitionTypes(
                Geofence.GEOFENCE_TRANSITION_ENTER or
                Geofence.GEOFENCE_TRANSITION_EXIT
            )
            .build()

        val geofencingRequest = GeofencingRequest.Builder()
            .setInitialTrigger(GeofencingRequest.INITIAL_TRIGGER_ENTER)
            .addGeofence(geofenceRequest)
            .build()

        geofencingClient.addGeofences(geofencingRequest, pendingIntent)
            .addOnSuccessListener {
                activeGeofences.add(geofence)
                onSuccess()
            }
            .addOnFailureListener { exception ->
                onError(exception)
            }
    }

    /**
     * Удалить геозону
     */
    fun removeGeofence(geofenceId: String, onSuccess: () -> Unit, onError: (Exception) -> Unit) {
        geofencingClient.removeGeofences(listOf(geofenceId))
            .addOnSuccessListener {
                activeGeofences.removeAll { it.id == geofenceId }
                onSuccess()
            }
            .addOnFailureListener { exception ->
                onError(exception)
            }
    }

    /**
     * Удалить все геозоны
     */
    fun removeAllGeofences(onSuccess: () -> Unit, onError: (Exception) -> Unit) {
        val geofenceIds = activeGeofences.map { it.id }
        if (geofenceIds.isEmpty()) {
            onSuccess()
            return
        }

        geofencingClient.removeGeofences(geofenceIds)
            .addOnSuccessListener {
                activeGeofences.clear()
                onSuccess()
            }
            .addOnFailureListener { exception ->
                onError(exception)
            }
    }

    /**
     * Обработать событие геозоны
     */
    fun handleGeofenceEvent(geofenceTransition: Int, triggeringGeofences: List<Geofence>) {
        val eventType = when (geofenceTransition) {
            Geofence.GEOFENCE_TRANSITION_ENTER -> GeofenceEventType.ENTER
            Geofence.GEOFENCE_TRANSITION_EXIT -> GeofenceEventType.EXIT
            else -> return
        }

        triggeringGeofences.forEach { geofence ->
            val geofenceModel = activeGeofences.find { it.id == geofence.requestId }
            if (geofenceModel != null) {
                val event = GeofenceEvent(
                    geofence = geofenceModel,
                    eventType = eventType,
                    timestamp = System.currentTimeMillis()
                )
                val currentEvents = _geofenceEvents.value.toMutableList()
                currentEvents.add(event)
                _geofenceEvents.value = currentEvents
            }
        }
    }

    /**
     * Получить список активных геозон
     */
    fun getActiveGeofences(): List<GeofenceModel> {
        return activeGeofences.toList()
    }
}

/**
 * Тип события геозоны
 */
enum class GeofenceEventType {
    ENTER,  // Вход в геозону
    EXIT    // Выход из геозоны
}

/**
 * Событие геозоны
 */
data class GeofenceEvent(
    val geofence: GeofenceModel,
    val eventType: GeofenceEventType,
    val timestamp: Long
)

/**
 * BroadcastReceiver для обработки событий геозон
 */
class GeofenceBroadcastReceiver : android.content.BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val geofencingEvent = GeofencingEvent.fromIntent(intent) ?: return
        if (geofencingEvent.hasError()) {
            return
        }

        val geofenceTransition = geofencingEvent.geofenceTransition
        val triggeringGeofences = geofencingEvent.triggeringGeofences ?: return

        // Получаем GeofenceManager и обрабатываем событие
        // В реальной реализации нужно использовать Dependency Injection
        // или передавать через Intent
        // TODO: Реализовать обработку событий геозон
    }
}

