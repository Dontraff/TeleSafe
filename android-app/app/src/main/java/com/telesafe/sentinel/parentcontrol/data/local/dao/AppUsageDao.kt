package com.telesafe.sentinel.parentcontrol.data.local.dao

import androidx.room.*
import com.telesafe.sentinel.parentcontrol.data.local.entities.AppUsageEntity
import kotlinx.coroutines.flow.Flow

/**
 * DAO для работы со статистикой использования приложений
 */
@Dao
interface AppUsageDao {
    @Query("SELECT * FROM app_usage WHERE date = :date")
    fun getUsageByDate(date: String): Flow<List<AppUsageEntity>>

    @Query("SELECT * FROM app_usage WHERE date >= :startDate AND date <= :endDate")
    fun getUsageByDateRange(startDate: String, endDate: String): Flow<List<AppUsageEntity>>

    @Query("SELECT * FROM app_usage WHERE packageName = :packageName AND date = :date")
    suspend fun getAppUsageByDate(packageName: String, date: String): AppUsageEntity?

    @Query("SELECT * FROM app_usage WHERE synced = 0 ORDER BY date ASC LIMIT :limit")
    suspend fun getUnsyncedUsage(limit: Int = 100): List<AppUsageEntity>

    @Query("SELECT packageName, SUM(usageTime) as totalTime FROM app_usage WHERE date = :date GROUP BY packageName ORDER BY totalTime DESC LIMIT :limit")
    suspend fun getTopAppsByDate(date: String, limit: Int = 10): List<AppUsageSummary>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertUsage(usage: AppUsageEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertUsageList(usageList: List<AppUsageEntity>)

    @Update
    suspend fun updateUsage(usage: AppUsageEntity)

    @Query("UPDATE app_usage SET synced = 1 WHERE id IN (:ids)")
    suspend fun markAsSynced(ids: List<Long>)

    @Query("DELETE FROM app_usage WHERE date < :beforeDate")
    suspend fun deleteOldUsage(beforeDate: String)

    @Query("DELETE FROM app_usage")
    suspend fun deleteAllUsage()
}

/**
 * Вспомогательный класс для агрегации данных
 */
data class AppUsageSummary(
    val packageName: String,
    val totalTime: Long
)

