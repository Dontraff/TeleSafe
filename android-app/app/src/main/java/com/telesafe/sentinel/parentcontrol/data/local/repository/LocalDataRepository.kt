package com.telesafe.sentinel.parentcontrol.data.local.repository

import com.telesafe.sentinel.parentcontrol.data.local.dao.AppUsageDao
import com.telesafe.sentinel.parentcontrol.data.local.dao.LocationDao
import com.telesafe.sentinel.parentcontrol.data.local.entities.AppUsageEntity
import com.telesafe.sentinel.parentcontrol.data.local.entities.LocationEntity
import kotlinx.coroutines.flow.Flow

/**
 * Репозиторий для работы с локальными данными
 */
class LocalDataRepository(
    private val locationDao: LocationDao,
    private val appUsageDao: AppUsageDao
) {
    // Location methods
    fun getAllLocations(): Flow<List<LocationEntity>> = locationDao.getAllLocations()
    
    fun getLocationsByTimeRange(startTime: Long, endTime: Long): Flow<List<LocationEntity>> =
        locationDao.getLocationsByTimeRange(startTime, endTime)
    
    suspend fun getUnsyncedLocations(limit: Int = 100): List<LocationEntity> =
        locationDao.getUnsyncedLocations(limit)
    
    suspend fun getLastLocation(): LocationEntity? = locationDao.getLastLocation()
    
    suspend fun insertLocation(location: LocationEntity): Long = locationDao.insertLocation(location)
    
    suspend fun insertLocations(locations: List<LocationEntity>) = locationDao.insertLocations(locations)
    
    suspend fun markLocationsAsSynced(ids: List<Long>) = locationDao.markAsSynced(ids)
    
    suspend fun deleteOldLocations(beforeTime: Long) = locationDao.deleteOldLocations(beforeTime)
    
    // App Usage methods
    fun getUsageByDate(date: String): Flow<List<AppUsageEntity>> = appUsageDao.getUsageByDate(date)
    
    fun getUsageByDateRange(startDate: String, endDate: String): Flow<List<AppUsageEntity>> =
        appUsageDao.getUsageByDateRange(startDate, endDate)
    
    suspend fun getAppUsageByDate(packageName: String, date: String): AppUsageEntity? =
        appUsageDao.getAppUsageByDate(packageName, date)
    
    suspend fun getUnsyncedUsage(limit: Int = 100): List<AppUsageEntity> =
        appUsageDao.getUnsyncedUsage(limit)
    
    suspend fun getTopAppsByDate(date: String, limit: Int = 10) =
        appUsageDao.getTopAppsByDate(date, limit)
    
    suspend fun insertUsage(usage: AppUsageEntity): Long = appUsageDao.insertUsage(usage)
    
    suspend fun insertUsageList(usageList: List<AppUsageEntity>) = appUsageDao.insertUsageList(usageList)
    
    suspend fun markUsageAsSynced(ids: List<Long>) = appUsageDao.markAsSynced(ids)
    
    suspend fun deleteOldUsage(beforeDate: String) = appUsageDao.deleteOldUsage(beforeDate)
}

