package com.telesafe.sentinel.parentcontrol.data.repository

import android.content.Context
import android.location.Location
import com.telesafe.sentinel.parentcontrol.data.local.database.ParentControlDatabase
import com.telesafe.sentinel.parentcontrol.data.local.entities.LocationEntity
import com.telesafe.sentinel.parentcontrol.data.local.entities.AppUsageEntity
import com.telesafe.sentinel.parentcontrol.data.local.repository.LocalDataRepository
import com.telesafe.sentinel.service.ApiService
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.*

/**
 * Главный репозиторий для родительского контроля
 * Объединяет локальные и удаленные данные
 */
class ParentControlRepository(
    private val context: Context,
    private val apiService: ApiService,
    private val backendUrl: String,
    private val childDeviceId: String
) {
    private val database = ParentControlDatabase.getDatabase(context)
    private val localRepository = LocalDataRepository(
        database.locationDao(),
        database.appUsageDao()
    )
    
    /**
     * Сохранить местоположение локально и отправить на сервер
     */
    suspend fun saveLocation(location: Location) {
        val locationEntity = LocationEntity(
            latitude = location.latitude,
            longitude = location.longitude,
            accuracy = location.accuracy,
            timestamp = System.currentTimeMillis(),
            synced = false
        )
        
        // Сохраняем локально
        localRepository.insertLocation(locationEntity)
        
        // Отправляем на сервер
        val timestamp = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
            timeZone = TimeZone.getTimeZone("UTC")
        }.format(Date(locationEntity.timestamp))
        
        val success = apiService.sendLocation(
            backendUrl = backendUrl,
            childDeviceId = childDeviceId,
            latitude = location.latitude,
            longitude = location.longitude,
            accuracy = location.accuracy,
            timestamp = timestamp
        )
        
        if (success) {
            // Помечаем как синхронизированное
            localRepository.markLocationsAsSynced(listOf(locationEntity.id))
        }
    }
    
    /**
     * Получить историю местоположений
     */
    fun getLocationHistory(startTime: Long, endTime: Long): Flow<List<LocationEntity>> {
        return localRepository.getLocationsByTimeRange(startTime, endTime)
    }
    
    /**
     * Сохранить использование приложений
     */
    suspend fun saveAppUsage(usage: List<AppUsageEntity>) {
        // Сохраняем локально
        localRepository.insertUsageList(usage)
        
        // Отправляем на сервер
        val date = SimpleDateFormat("yyyy-MM-dd", Locale.getDefault()).format(Date())
        val usageList = usage.map { 
            Triple(it.packageName, it.appName, (it.usageTime / 1000).toInt()) 
        }
        
        val success = apiService.sendAppUsage(
            backendUrl = backendUrl,
            childDeviceId = childDeviceId,
            date = date,
            usage = usageList
        )
        
        if (success) {
            // Помечаем как синхронизированные
            val ids = usage.map { it.id }
            localRepository.markUsageAsSynced(ids)
        }
    }
    
    /**
     * Получить настройки родительского контроля
     */
    suspend fun getSettings(): JSONObject? {
        return apiService.getParentControlSettings(backendUrl, childDeviceId)
    }
    
    /**
     * Обновить настройки
     */
    suspend fun updateSettings(settings: JSONObject): Boolean {
        return apiService.updateParentControlSettings(backendUrl, settings)
    }
    
    /**
     * Получить уведомления
     */
    suspend fun getAlerts(unreadOnly: Boolean = false): List<JSONObject> {
        return apiService.getAlerts(backendUrl, childDeviceId, unreadOnly)
    }
    
    /**
     * Создать уведомление
     */
    suspend fun createAlert(
        alertType: String,
        message: String,
        severity: String
    ): Boolean {
        return apiService.createAlert(backendUrl, childDeviceId, alertType, message, severity)
    }
    
    /**
     * Запросить дополнительное время
     */
    suspend fun requestTime(requestedMinutes: Int, reason: String?): JSONObject? {
        return apiService.requestTime(backendUrl, childDeviceId, requestedMinutes, reason)
    }
    
    /**
     * Синхронизировать несинхронизированные данные
     */
    suspend fun syncUnsyncedData() {
        // Синхронизируем местоположения
        val unsyncedLocations = localRepository.getUnsyncedLocations(100)
        unsyncedLocations.forEach { location ->
            val timestamp = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
                timeZone = TimeZone.getTimeZone("UTC")
            }.format(Date(location.timestamp))
            
            val success = apiService.sendLocation(
                backendUrl = backendUrl,
                childDeviceId = childDeviceId,
                latitude = location.latitude,
                longitude = location.longitude,
                accuracy = location.accuracy,
                timestamp = timestamp
            )
            
            if (success) {
                localRepository.markLocationsAsSynced(listOf(location.id))
            }
        }
        
        // Синхронизируем использование приложений
        val unsyncedUsage = localRepository.getUnsyncedUsage(100)
        if (unsyncedUsage.isNotEmpty()) {
            val date = SimpleDateFormat("yyyy-MM-dd", Locale.getDefault()).format(Date())
            val usageList = unsyncedUsage.map { 
                Triple(it.packageName, it.appName, (it.usageTime / 1000).toInt()) 
            }
            
            val success = apiService.sendAppUsage(
                backendUrl = backendUrl,
                childDeviceId = childDeviceId,
                date = date,
                usage = usageList
            )
            
            if (success) {
                val ids = unsyncedUsage.map { it.id }
                localRepository.markUsageAsSynced(ids)
            }
        }
    }
}

