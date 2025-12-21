package com.telesafe.sentinel.parentcontrol.data.remote.api

import com.telesafe.sentinel.parentcontrol.data.remote.dto.*
import retrofit2.http.*

/**
 * API интерфейс для родительского контроля
 */
interface ParentControlApi {

    /**
     * Получить настройки родительского контроля
     */
    @GET("/api/parent-control/settings")
    suspend fun getSettings(
        @Query("child_device_id") childDeviceId: String
    ): ApiResponse<ParentControlSettingsDto>

    /**
     * Обновить настройки родительского контроля
     */
    @POST("/api/parent-control/settings")
    suspend fun updateSettings(
        @Body settings: ParentControlSettingsDto
    ): ApiResponse<Unit>

    /**
     * Отправить текущее местоположение
     */
    @POST("/api/parent-control/location")
    suspend fun sendLocation(
        @Body location: LocationDto
    ): ApiResponse<Unit>

    /**
     * Получить историю местоположений
     */
    @GET("/api/parent-control/location/history")
    suspend fun getLocationHistory(
        @Query("child_device_id") childDeviceId: String,
        @Query("start_date") startDate: String,
        @Query("end_date") endDate: String
    ): ApiResponse<List<LocationDto>>

    /**
     * Отправить отчет об использовании приложений
     */
    @POST("/api/parent-control/app-usage")
    suspend fun sendAppUsage(
        @Body appUsage: AppUsageReportDto
    ): ApiResponse<Unit>

    /**
     * Получить отчет об использовании приложений
     */
    @GET("/api/parent-control/app-usage/report")
    suspend fun getAppUsageReport(
        @Query("child_device_id") childDeviceId: String,
        @Query("start_date") startDate: String,
        @Query("end_date") endDate: String
    ): ApiResponse<AppUsageReportDto>

    /**
     * Создать уведомление для родителя
     */
    @POST("/api/parent-control/alerts")
    suspend fun createAlert(
        @Body alert: AlertDto
    ): ApiResponse<Unit>

    /**
     * Получить список уведомлений
     */
    @GET("/api/parent-control/alerts")
    suspend fun getAlerts(
        @Query("child_device_id") childDeviceId: String,
        @Query("unread_only") unreadOnly: Boolean = false
    ): ApiResponse<List<AlertDto>>

    /**
     * Отметить уведомление как прочитанное
     */
    @PUT("/api/parent-control/alerts/{alert_id}/read")
    suspend fun markAlertAsRead(
        @Path("alert_id") alertId: Long
    ): ApiResponse<Unit>

    /**
     * Обработать запрос ребенка на дополнительное время
     */
    @POST("/api/parent-control/time-request")
    suspend fun requestTime(
        @Body request: TimeRequestDto
    ): ApiResponse<TimeRequestResponseDto>
}

/**
 * Общий формат ответа API
 */
data class ApiResponse<T>(
    val ok: Boolean,
    val data: T? = null,
    val error: String? = null,
    val message: String? = null
)

