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

        // Лёгкий rule-based фильтр: выходим, если явно безопасно
        val ruleBased = ruleBasedRisk(contextText)
        if (ruleBased.score <= 0f) return

        // Если локальной модели нет, используем rule-based как fallback
        if (classifier == null) {
            val risk = RiskResult(
                riskScore = ruleBased.score,
                category = "social_engineering",
                reason = ruleBased.reason
            )
            if (risk.riskScore >= riskThreshold) {
                notificationHelper.showRiskNotification(packageName, risk)
            }
            return
        }

        val pred = withContext(Dispatchers.Default) {
            // Ограничим длину, чтобы не кормить модель огромным текстом
            val trimmed = if (contextText.length > 1000) {
                contextText.takeLast(1000)
            } else {
                contextText
            }
            classifier.predict(trimmed)
        }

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

    private data class RuleBasedResult(
        val score: Float,
        val reason: String
    )

    private fun ruleBasedRisk(text: String): RuleBasedResult {
        val t = text.lowercase()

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

        val hits = keywords.filter { it in t }
        val hasKod = "код" in t || "смс" in t
        val hasDigits = Regex("\\d{4,8}").containsMatchIn(t)

        var score = 0f
        val reasons = mutableListOf<String>()

        if (hits.isNotEmpty()) {
            score += (0.15f * hits.size).coerceAtMost(0.6f)
            reasons.add("ключевые слова: ${hits.take(4).joinToString(", ")}")
        }
        if (hasKod && hasDigits) {
            score = maxOf(score, 0.7f)
            reasons.add("код + 4-8 цифр")
        }

        if (score <= 0f) {
            return RuleBasedResult(0f, "rule_based:none")
        }
        return RuleBasedResult(score.coerceIn(0f, 1f), "rule_based:${reasons.joinToString("; ")}")
    }
}

