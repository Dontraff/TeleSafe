package com.telesafe.sentinel

import android.app.Application
import android.util.Log

class TelesafeApplication : Application() {
    
    override fun onCreate() {
        super.onCreate()
        
        try {
            // Инициализация приложения
            Log.d("TelesafeApplication", "Application started")
        } catch (e: Exception) {
            Log.e("TelesafeApplication", "Error in onCreate", e)
        }
    }
}

