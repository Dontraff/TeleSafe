package com.telesafe.sentinel.parentcontrol.data.local.database

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import com.telesafe.sentinel.parentcontrol.data.local.dao.AppUsageDao
import com.telesafe.sentinel.parentcontrol.data.local.dao.LocationDao
import com.telesafe.sentinel.parentcontrol.data.local.entities.AppUsageEntity
import com.telesafe.sentinel.parentcontrol.data.local.entities.LocationEntity

/**
 * Главная база данных для модуля родительского контроля
 */
@Database(
    entities = [
        LocationEntity::class,
        AppUsageEntity::class
    ],
    version = 1,
    exportSchema = false
)
abstract class ParentControlDatabase : RoomDatabase() {
    abstract fun locationDao(): LocationDao
    abstract fun appUsageDao(): AppUsageDao

    companion object {
        @Volatile
        private var INSTANCE: ParentControlDatabase? = null

        fun getDatabase(context: Context): ParentControlDatabase {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    ParentControlDatabase::class.java,
                    "parent_control_database"
                )
                    .fallbackToDestructiveMigration()
                    .build()
                INSTANCE = instance
                instance
            }
        }
    }
}

