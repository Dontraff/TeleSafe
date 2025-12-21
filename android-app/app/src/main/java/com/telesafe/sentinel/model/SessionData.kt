package com.telesafe.sentinel.model

/**
 * Модель данных сессии Telegram
 */
data class SessionData(
    val sessionString: String?,
    val apiId: Long,
    val apiHash: String,
    val phone: String?,
    val userName: String?
)

