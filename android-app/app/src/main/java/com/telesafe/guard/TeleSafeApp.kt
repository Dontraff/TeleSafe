package com.telesafe.guard

import android.app.Application
import com.telesafe.guard.BuildConfig
import timber.log.Timber

class TeleSafeApp : Application() {
    override fun onCreate() {
        super.onCreate()
        if (BuildConfig.DEBUG) {
            Timber.plant(Timber.DebugTree())
        }
    }
}

