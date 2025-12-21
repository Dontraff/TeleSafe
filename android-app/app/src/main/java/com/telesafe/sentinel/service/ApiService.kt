package com.telesafe.sentinel.service

import android.util.Log
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.TimeUnit

/**
 * Сервис для взаимодействия с бэкенд API
 */
class ApiService {
    
    companion object {
        private const val TAG = "ApiService"
        private val JSON = "application/json; charset=utf-8".toMediaType()
    }
    
    private val client = OkHttpClient.Builder()
        .connectTimeout(30, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .writeTimeout(30, TimeUnit.SECONDS)
        .build()
    
    /**
     * Сохраняет конфигурацию ребенка в бэкенд
     */
    suspend fun saveChildConfig(
        backendUrl: String,
        apiId: Long,
        apiHash: String,
        phone: String,
        sessionString: String?
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("api_id", apiId)
                put("api_hash", apiHash)
                put("phone", phone)
                if (sessionString != null) {
                    put("session_string", sessionString)
                }
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/child/config")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            if (success) {
                Log.d(TAG, "Конфигурация успешно сохранена")
            } else {
                Log.e(TAG, "Ошибка сохранения: ${response.code} - ${response.body?.string()}")
            }
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при сохранении конфигурации", e)
            false
        }
    }
    
    /**
     * Запускает мониторинг
     */
    suspend fun startMonitoring(backendUrl: String): Boolean = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder()
                .url("$backendUrl/api/child/start")
                .post("".toRequestBody(JSON))
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при запуске мониторинга", e)
            false
        }
    }
    
    /**
     * Останавливает мониторинг
     */
    suspend fun stopMonitoring(backendUrl: String): Boolean = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder()
                .url("$backendUrl/api/child/stop")
                .post("".toRequestBody(JSON))
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при остановке мониторинга", e)
            false
        }
    }
    
    /**
     * Получает статус мониторинга
     */
    suspend fun getStatus(backendUrl: String): String? = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder()
                .url("$backendUrl/api/child/status")
                .get()
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            body
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при получении статуса", e)
            null
        }
    }
    
    // ========== Родительский контроль ==========
    
    /**
     * Получает настройки родительского контроля
     */
    suspend fun getParentControlSettings(
        backendUrl: String,
        childDeviceId: String
    ): JSONObject? = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/settings?child_device_id=$childDeviceId")
                .get()
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            if (response.isSuccessful && body != null) {
                JSONObject(body)
            } else {
                null
            }
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при получении настроек родительского контроля", e)
            null
        }
    }
    
    /**
     * Обновляет настройки родительского контроля
     */
    suspend fun updateParentControlSettings(
        backendUrl: String,
        settings: JSONObject
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val requestBody = settings.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/settings")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при обновлении настроек", e)
            false
        }
    }
    
    /**
     * Отправляет местоположение
     */
    suspend fun sendLocation(
        backendUrl: String,
        childDeviceId: String,
        latitude: Double,
        longitude: Double,
        accuracy: Float,
        timestamp: String
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("latitude", latitude)
                put("longitude", longitude)
                put("accuracy", accuracy)
                put("timestamp", timestamp)
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/location")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при отправке местоположения", e)
            false
        }
    }
    
    /**
     * Получает историю местоположений
     */
    suspend fun getLocationHistory(
        backendUrl: String,
        childDeviceId: String,
        startDate: String,
        endDate: String
    ): List<JSONObject> = withContext(Dispatchers.IO) {
        try {
            val url = "$backendUrl/api/parent-control/location/history?child_device_id=$childDeviceId&start_date=$startDate&end_date=$endDate"
            val request = Request.Builder()
                .url(url)
                .get()
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            if (response.isSuccessful && body != null) {
                val json = JSONObject(body)
                val locationsArray = json.optJSONArray("locations")
                val locations = mutableListOf<JSONObject>()
                if (locationsArray != null) {
                    for (i in 0 until locationsArray.length()) {
                        locations.add(locationsArray.getJSONObject(i))
                    }
                }
                locations
            } else {
                emptyList()
            }
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при получении истории местоположений", e)
            emptyList()
        }
    }
    
    /**
     * Отправляет отчет об использовании приложений
     */
    suspend fun sendAppUsage(
        backendUrl: String,
        childDeviceId: String,
        date: String,
        usage: List<Triple<String, String, Int>> // packageName, appName, usageTime
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val usageArray = org.json.JSONArray()
            usage.forEach { (packageName, appName, usageTime) ->
                usageArray.put(JSONObject().apply {
                    put("package_name", packageName)
                    put("app_name", appName)
                    put("usage_time", usageTime)
                })
            }
            
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("date", date)
                put("usage", usageArray)
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/app-usage")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при отправке отчета об использовании", e)
            false
        }
    }
    
    /**
     * Создает уведомление
     */
    suspend fun createAlert(
        backendUrl: String,
        childDeviceId: String,
        alertType: String,
        message: String,
        severity: String
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("alert_type", alertType)
                put("message", message)
                put("severity", severity)
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/alerts")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при создании уведомления", e)
            false
        }
    }
    
    /**
     * Получает список уведомлений
     */
    suspend fun getAlerts(
        backendUrl: String,
        childDeviceId: String,
        unreadOnly: Boolean = false
    ): List<JSONObject> = withContext(Dispatchers.IO) {
        try {
            val url = "$backendUrl/api/parent-control/alerts?child_device_id=$childDeviceId&unread_only=$unreadOnly"
            val request = Request.Builder()
                .url(url)
                .get()
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            if (response.isSuccessful && body != null) {
                val json = JSONObject(body)
                val alertsArray = json.optJSONArray("alerts")
                val alerts = mutableListOf<JSONObject>()
                if (alertsArray != null) {
                    for (i in 0 until alertsArray.length()) {
                        alerts.add(alertsArray.getJSONObject(i))
                    }
                }
                alerts
            } else {
                emptyList()
            }
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при получении уведомлений", e)
            emptyList()
        }
    }
    
    /**
     * Отправляет запрос на дополнительное время
     */
    suspend fun requestTime(
        backendUrl: String,
        childDeviceId: String,
        requestedMinutes: Int,
        reason: String? = null
    ): JSONObject? = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("requested_minutes", requestedMinutes)
                if (reason != null) {
                    put("reason", reason)
                }
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/time-request")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            if (response.isSuccessful && body != null) {
                JSONObject(body)
            } else {
                null
            }
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при запросе времени", e)
            null
        }
    }
    
    // ========== Дополнительные функции ==========
    
    /**
     * Получить список заблокированных приложений
     */
    suspend fun getBlockedApps(
        backendUrl: String,
        childDeviceId: String
    ): List<String> = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/blocked-apps?child_device_id=$childDeviceId")
                .get()
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            if (response.isSuccessful && body != null) {
                val json = JSONObject(body)
                val appsArray = json.optJSONArray("blocked_apps")
                val apps = mutableListOf<String>()
                if (appsArray != null) {
                    for (i in 0 until appsArray.length()) {
                        apps.add(appsArray.getString(i))
                    }
                }
                apps
            } else {
                emptyList()
            }
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при получении заблокированных приложений", e)
            emptyList()
        }
    }
    
    /**
     * Заблокировать приложение
     */
    suspend fun blockApp(
        backendUrl: String,
        childDeviceId: String,
        packageName: String
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("package_name", packageName)
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/blocked-apps")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при блокировке приложения", e)
            false
        }
    }
    
    /**
     * Разблокировать приложение
     */
    suspend fun unblockApp(
        backendUrl: String,
        childDeviceId: String,
        packageName: String
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("package_name", packageName)
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/blocked-apps")
                .delete(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при разблокировке приложения", e)
            false
        }
    }
    
    /**
     * Добавить время ребенку
     */
    suspend fun addTimeToChild(
        backendUrl: String,
        childDeviceId: String,
        additionalMinutes: Int,
        reason: String? = null
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("additional_minutes", additionalMinutes)
                if (reason != null) {
                    put("reason", reason)
                }
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/add-time")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при добавлении времени", e)
            false
        }
    }
    
    /**
     * Заблокировать устройство
     */
    suspend fun lockDevice(
        backendUrl: String,
        childDeviceId: String,
        lockDurationMinutes: Int = 0
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("lock_duration_minutes", lockDurationMinutes)
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/device-lock")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при блокировке устройства", e)
            false
        }
    }
    
    /**
     * Разблокировать устройство
     */
    suspend fun unlockDevice(
        backendUrl: String,
        childDeviceId: String
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("child_device_id", childDeviceId)
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/device-unlock")
                .post(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при разблокировке устройства", e)
            false
        }
    }
    
    /**
     * Получить статистику
     */
    suspend fun getStatistics(
        backendUrl: String,
        childDeviceId: String,
        date: String? = null
    ): JSONObject? = withContext(Dispatchers.IO) {
        try {
            val url = if (date != null) {
                "$backendUrl/api/parent-control/statistics?child_device_id=$childDeviceId&date=$date"
            } else {
                "$backendUrl/api/parent-control/statistics?child_device_id=$childDeviceId"
            }
            
            val request = Request.Builder()
                .url(url)
                .get()
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            if (response.isSuccessful && body != null) {
                JSONObject(body)
            } else {
                null
            }
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при получении статистики", e)
            null
        }
    }
    
    /**
     * Получить запросы на время
     */
    suspend fun getTimeRequests(
        backendUrl: String,
        childDeviceId: String,
        status: String? = null
    ): List<JSONObject> = withContext(Dispatchers.IO) {
        try {
            val url = if (status != null) {
                "$backendUrl/api/parent-control/time-requests?child_device_id=$childDeviceId&status=$status"
            } else {
                "$backendUrl/api/parent-control/time-requests?child_device_id=$childDeviceId"
            }
            
            val request = Request.Builder()
                .url(url)
                .get()
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string()
            
            response.close()
            if (response.isSuccessful && body != null) {
                val json = JSONObject(body)
                val requestsArray = json.optJSONArray("requests")
                val requests = mutableListOf<JSONObject>()
                if (requestsArray != null) {
                    for (i in 0 until requestsArray.length()) {
                        requests.add(requestsArray.getJSONObject(i))
                    }
                }
                requests
            } else {
                emptyList()
            }
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при получении запросов на время", e)
            emptyList()
        }
    }
    
    /**
     * Одобрить запрос на время
     */
    suspend fun approveTimeRequest(
        backendUrl: String,
        requestId: Int,
        grantedMinutes: Int,
        parentResponse: String? = null
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                put("granted_minutes", grantedMinutes)
                if (parentResponse != null) {
                    put("parent_response", parentResponse)
                }
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/time-request/$requestId/approve")
                .put(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при одобрении запроса", e)
            false
        }
    }
    
    /**
     * Отклонить запрос на время
     */
    suspend fun rejectTimeRequest(
        backendUrl: String,
        requestId: Int,
        parentResponse: String? = null
    ): Boolean = withContext(Dispatchers.IO) {
        try {
            val json = JSONObject().apply {
                if (parentResponse != null) {
                    put("parent_response", parentResponse)
                }
            }
            
            val requestBody = json.toString().toRequestBody(JSON)
            val request = Request.Builder()
                .url("$backendUrl/api/parent-control/time-request/$requestId/reject")
                .put(requestBody)
                .addHeader("Content-Type", "application/json")
                .build()
            
            val response = client.newCall(request).execute()
            val success = response.isSuccessful
            
            response.close()
            success
        } catch (e: Exception) {
            Log.e(TAG, "Ошибка при отклонении запроса", e)
            false
        }
    }
}

