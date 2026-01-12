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
 * Упрощенная версия только для ИИ-контроля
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
}
