package com.telesafe.sentinel

import android.app.Application
import androidx.work.Constraints
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import com.telesafe.sentinel.parentcontrol.service.DataSyncWorker
import java.util.concurrent.TimeUnit

class TelesafeApplication : Application() {
    
    override fun onCreate() {
        super.onCreate()
        
        // Настраиваем периодическую синхронизацию данных
        setupDataSync()
    }
    
    private fun setupDataSync() {
        val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build()
        
        val syncWorkRequest = PeriodicWorkRequestBuilder<DataSyncWorker>(
            15, TimeUnit.MINUTES
        )
            .setConstraints(constraints)
            .build()
        
        WorkManager.getInstance(this).enqueue(syncWorkRequest)
    }
}

