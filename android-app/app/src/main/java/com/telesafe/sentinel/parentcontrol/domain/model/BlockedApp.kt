package com.telesafe.sentinel.parentcontrol.domain.model

import java.util.Date

/**
 * Модель заблокированного приложения
 */
data class BlockedApp(
    val packageName: String,
    val appName: String,
    val blockedAt: Date,
    val reason: String? = null
)

