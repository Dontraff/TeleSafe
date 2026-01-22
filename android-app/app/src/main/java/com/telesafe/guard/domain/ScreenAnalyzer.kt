package com.telesafe.guard.domain

import android.content.Context
import com.telesafe.guard.notifications.NotificationHelper
import com.telesafe.guard.ml.OnnxTextClassifier
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.ArrayDeque

data class RiskResult(
    val riskScore: Float,
    val category: String,
    val reason: String
)

class ScreenAnalyzer(
    private val notificationHelper: NotificationHelper,
    context: Context
) {

    private val classifier = runCatching { OnnxTextClassifier(context) }.getOrNull()
    private val riskThreshold = 0.6f
    private val recentBuffer = ArrayDeque<String>()
    private val maxBufferLines = 20

    fun shouldAnalyzePackage(pkg: String): Boolean {
        // MVP: только Telegram
        return pkg == "org.telegram.messenger"
    }

    suspend fun processScreenText(text: String, packageName: String) {
        // Обновляем контекст: небольшой буфер последних строк
        val contextText = updateAndGetContext(text)

        // Лёгкий rule-based фильтр: дергаем нейросеть только если есть триггеры
        if (!looksSuspicious(contextText)) return

        val pred = withContext(Dispatchers.Default) {
            // Ограничим длину, чтобы не кормить модель огромным текстом
            val trimmed = if (contextText.length > 1000) {
                contextText.takeLast(1000)
            } else {
                contextText
            }
            classifier?.predict(trimmed)
        } ?: return

        // ВАЖНО: id->label должен совпадать с LABELS в train_soceng_bert.py
        // 0 normal
        // 1 social_engineering
        // 2 bank_fraud
        // 3 tech_support_scam
        // 4 urgent_family_scam
        val label = when (pred.labelId) {
            2 -> "bank_fraud"
            3 -> "tech_support_scam"
            4 -> "urgent_family_scam"
            1 -> "social_engineering"
            else -> "normal"
        }

        // Risk score = 1 - P(normal)
        val normalProb = pred.probs.getOrNull(0) ?: 0f
        val riskScore = (1f - normalProb).coerceIn(0f, 1f)
        val risk = RiskResult(riskScore = riskScore, category = label, reason = "local_onnx")

        if (risk.riskScore >= riskThreshold) {
            notificationHelper.showRiskNotification(packageName, risk)
        }
    }

    private fun updateAndGetContext(newText: String): String {
        val lines = newText.lines()
            .map { it.trim() }
            .filter { it.isNotEmpty() }
        for (line in lines) {
            recentBuffer.addLast(line)
        }
        while (recentBuffer.size > maxBufferLines) {
            recentBuffer.removeFirst()
        }
        return recentBuffer.joinToString(separator = "\n")
    }

    private fun looksSuspicious(text: String): Boolean {
        val t = text.lowercase()

        // Ключевые слова/паттерны для быстрого отсечения "нормального" чата
        val keywords = listOf(
            "код из смс",
            "смс-код",
            "одноразовый код",
            "пароль",
            "подтвердить перевод",
            "отменить перевод",
            "служба безопасности",
            "банк",
            "переведи на карту",
            "срочно переведи",
            "мама попала в аварию",
            "папа попал в аварию",
            "anydesk",
            "teamviewer"
        )
        if (keywords.any { it in t }) return true

        // Есть ли "код" + 4-8 цифр рядом (очень грубо, но быстро)
        val hasKod = "код" in t || "смс" in t
        val hasDigits = Regex("\\d{4,8}").containsMatchIn(t)
        if (hasKod && hasDigits) return true

        // По умолчанию считаем безопасным и не грузим модель
        return false
    }
}

