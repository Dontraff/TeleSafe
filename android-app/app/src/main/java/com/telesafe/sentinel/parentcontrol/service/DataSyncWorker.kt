package com.telesafe.sentinel.parentcontrol.service

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.telesafe.sentinel.parentcontrol.data.local.database.ParentControlDatabase
import com.telesafe.sentinel.parentcontrol.data.local.repository.LocalDataRepository
import com.telesafe.sentinel.service.ApiService
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.text.SimpleDateFormat
import java.util.*

/**
 * Worker для периодической синхронизации данных с бекендом
 */
class DataSyncWorker(
    context: Context,
    params: WorkerParameters
) : CoroutineWorker(context, params) {
    
    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        try {
            val prefs = applicationContext.getSharedPreferences("settings", Context.MODE_PRIVATE)
            // Для эмулятора: http://10.0.2.2:8020, для реального устройства: http://YOUR_IP:8020
            val backendUrl = prefs.getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
            val childDeviceId = prefs.getString("child_device_id", "device_${System.currentTimeMillis()}") 
                ?: "device_${System.currentTimeMillis()}"
            
            val apiService = ApiService()
            val database = ParentControlDatabase.getDatabase(applicationContext)
            val localRepository = LocalDataRepository(
                database.locationDao(),
                database.appUsageDao()
            )
            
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
            
            Result.success()
        } catch (e: Exception) {
            Result.retry()
        }
    }
}

