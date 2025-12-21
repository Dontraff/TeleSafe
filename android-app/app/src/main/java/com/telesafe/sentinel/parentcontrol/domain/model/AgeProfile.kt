package com.telesafe.sentinel.parentcontrol.domain.model

/**
 * Возрастной профиль для настройки родительского контроля
 */
enum class AgeProfile(val displayName: String) {
    PRESCHOOLER("Дошкольник (3-6 лет)"),
    ELEMENTARY("Младший школьник (7-10 лет)"),
    MIDDLE_SCHOOL("Средний школьник (11-13 лет)"),
    TEENAGER("Подросток (14-17 лет)")
}

/**
 * Предустановленные настройки для возрастного профиля
 */
data class AgeProfileSettings(
    val profile: AgeProfile,
    val dailyTimeLimit: Int, // минуты
    val bedtimeStart: String, // HH:mm
    val bedtimeEnd: String,   // HH:mm
    val webFilterEnabled: Boolean,
    val appBlockingEnabled: Boolean,
    val strictTelegramMonitoring: Boolean,
    val allowSocialMedia: Boolean,
    val allowGames: Boolean,
    val maxGameTime: Int? = null // минуты в день для игр
) {
    companion object {
        fun getDefault(profile: AgeProfile): AgeProfileSettings {
            return when (profile) {
                AgeProfile.PRESCHOOLER -> AgeProfileSettings(
                    profile = profile,
                    dailyTimeLimit = 60,
                    bedtimeStart = "20:00",
                    bedtimeEnd = "07:00",
                    webFilterEnabled = true,
                    appBlockingEnabled = true,
                    strictTelegramMonitoring = true,
                    allowSocialMedia = false,
                    allowGames = true,
                    maxGameTime = 30
                )
                AgeProfile.ELEMENTARY -> AgeProfileSettings(
                    profile = profile,
                    dailyTimeLimit = 90,
                    bedtimeStart = "21:00",
                    bedtimeEnd = "07:00",
                    webFilterEnabled = true,
                    appBlockingEnabled = true,
                    strictTelegramMonitoring = true,
                    allowSocialMedia = false,
                    allowGames = true,
                    maxGameTime = 60
                )
                AgeProfile.MIDDLE_SCHOOL -> AgeProfileSettings(
                    profile = profile,
                    dailyTimeLimit = 120,
                    bedtimeStart = "22:00",
                    bedtimeEnd = "07:00",
                    webFilterEnabled = true,
                    appBlockingEnabled = false,
                    strictTelegramMonitoring = true,
                    allowSocialMedia = true,
                    allowGames = true,
                    maxGameTime = 90
                )
                AgeProfile.TEENAGER -> AgeProfileSettings(
                    profile = profile,
                    dailyTimeLimit = 180,
                    bedtimeStart = "23:00",
                    bedtimeEnd = "07:00",
                    webFilterEnabled = false,
                    appBlockingEnabled = false,
                    strictTelegramMonitoring = false,
                    allowSocialMedia = true,
                    allowGames = true,
                    maxGameTime = 120
                )
            }
        }
    }
}

