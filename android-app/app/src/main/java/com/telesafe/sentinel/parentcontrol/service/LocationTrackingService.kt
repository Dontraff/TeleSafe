package com.telesafe.sentinel.parentcontrol.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.location.Location
import android.os.Binder
import android.os.Build
import android.os.IBinder
import android.os.Looper
import androidx.core.app.NotificationCompat
import com.google.android.gms.location.*
import com.telesafe.sentinel.MainActivity
import com.telesafe.sentinel.R
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

/**
 * Сервис для отслеживания местоположения устройства в реальном времени
 */
class LocationTrackingService : Service() {

    private val binder = LocalBinder()
    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private lateinit var fusedLocationClient: FusedLocationProviderClient
    private lateinit var locationRequest: LocationRequest
    private lateinit var locationCallback: LocationCallback

    private val _currentLocation = MutableStateFlow<Location?>(null)
    val currentLocation: StateFlow<Location?> = _currentLocation

    private val _locationHistory = MutableStateFlow<List<Location>>(emptyList())
    val locationHistory: StateFlow<List<Location>> = _locationHistory

    private val locationHistoryList = mutableListOf<Location>()

    inner class LocalBinder : Binder() {
        fun getService(): LocationTrackingService = this@LocationTrackingService
    }

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        fusedLocationClient = LocationServices.getFusedLocationProviderClient(this)
        setupLocationRequest()
        setupLocationCallback()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startForeground(NOTIFICATION_ID, createNotification())
        startLocationUpdates()
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder = binder

    override fun onDestroy() {
        super.onDestroy()
        stopLocationUpdates()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Отслеживание местоположения",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Отслеживание местоположения устройства"
            }
            val notificationManager = getSystemService(NotificationManager::class.java)
            notificationManager.createNotificationChannel(channel)
        }
    }

    private fun createNotification(): Notification {
        val intent = Intent(this, MainActivity::class.java)
        val pendingIntent = PendingIntent.getActivity(
            this, 0, intent,
            PendingIntent.FLAG_IMMUTABLE
        )

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("Telesafe: Отслеживание местоположения")
            .setContentText("Отслеживание активно")
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentIntent(pendingIntent)
            .setOngoing(true)
            .build()
    }

    private fun setupLocationRequest() {
        locationRequest = LocationRequest.Builder(
            Priority.PRIORITY_HIGH_ACCURACY,
            LOCATION_UPDATE_INTERVAL_MS
        )
            .setMinUpdateIntervalMillis(MIN_UPDATE_INTERVAL_MS)
            .setMaxUpdateDelayMillis(MAX_UPDATE_DELAY_MS)
            .build()
    }

    private fun setupLocationCallback() {
        locationCallback = object : LocationCallback() {
            override fun onLocationResult(locationResult: LocationResult) {
                locationResult.lastLocation?.let { location ->
                    _currentLocation.value = location
                    addToHistory(location)
                }
            }
        }
    }

    private fun startLocationUpdates() {
        try {
            val locationRequest = LocationRequest.Builder(
                Priority.PRIORITY_HIGH_ACCURACY,
                LOCATION_UPDATE_INTERVAL_MS
            )
                .setMinUpdateIntervalMillis(MIN_UPDATE_INTERVAL_MS)
                .setMaxUpdateDelayMillis(MAX_UPDATE_DELAY_MS)
                .build()

            val locationSettingsRequest = LocationSettingsRequest.Builder()
                .addLocationRequest(locationRequest)
                .build()

            val settingsClient = LocationServices.getSettingsClient(this)
            settingsClient.checkLocationSettings(locationSettingsRequest)
                .addOnSuccessListener {
                    fusedLocationClient.requestLocationUpdates(
                        locationRequest,
                        locationCallback,
                        Looper.getMainLooper()
                    )
                }
        } catch (e: SecurityException) {
            e.printStackTrace()
        }
    }

    private fun stopLocationUpdates() {
        fusedLocationClient.removeLocationUpdates(locationCallback)
    }

    private fun addToHistory(location: Location) {
        locationHistoryList.add(location)
        // Ограничиваем историю последними 1000 точками
        if (locationHistoryList.size > MAX_HISTORY_SIZE) {
            locationHistoryList.removeAt(0)
        }
        _locationHistory.value = locationHistoryList.toList()
        
        // Сохраняем в локальную БД
        serviceScope.launch {
            try {
                val database = com.telesafe.sentinel.parentcontrol.data.local.database.ParentControlDatabase.getDatabase(this@LocationTrackingService)
                val locationEntity = com.telesafe.sentinel.parentcontrol.data.local.entities.LocationEntity(
                    latitude = location.latitude,
                    longitude = location.longitude,
                    accuracy = location.accuracy,
                    timestamp = System.currentTimeMillis(),
                    synced = false
                )
                database.locationDao().insertLocation(locationEntity)
                
                // TODO: Получить адрес из координат через Geocoder
                // Пока используем координаты
                val locationText = "${location.latitude}, ${location.longitude}"
                
                // Отправляем на сервер (через репозиторий или напрямую)
                // Это будет сделано через DataSyncWorker
            } catch (e: Exception) {
                android.util.Log.e("LocationTrackingService", "Ошибка сохранения в БД", e)
            }
        }
    }

    /**
     * Получить последнее известное местоположение
     */
    fun getLastKnownLocation(callback: (Location?) -> Unit) {
        try {
            fusedLocationClient.lastLocation.addOnSuccessListener { location ->
                callback(location)
            }
        } catch (e: SecurityException) {
            callback(null)
        }
    }

    /**
     * Очистить историю местоположений
     */
    fun clearHistory() {
        locationHistoryList.clear()
        _locationHistory.value = emptyList()
    }

    companion object {
        private const val CHANNEL_ID = "location_tracking_channel"
        private const val NOTIFICATION_ID = 1001
        private const val LOCATION_UPDATE_INTERVAL_MS = 30000L // 30 секунд
        private const val MIN_UPDATE_INTERVAL_MS = 10000L // 10 секунд
        private const val MAX_UPDATE_DELAY_MS = 60000L // 1 минута
        private const val MAX_HISTORY_SIZE = 1000
    }
}

