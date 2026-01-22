package com.telesafe.guard.accessibility

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import com.telesafe.guard.TeleSafeConfig
import com.telesafe.guard.domain.ScreenAnalyzer
import com.telesafe.guard.notifications.NotificationHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class TeleSafeAccessibilityService : AccessibilityService() {

    private val scope = CoroutineScope(Dispatchers.IO)
    private lateinit var analyzer: ScreenAnalyzer

    override fun onServiceConnected() {
        super.onServiceConnected()
        analyzer = ScreenAnalyzer(
            notificationHelper = NotificationHelper(this),
            context = this
        )
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        // В safe mode не трогаем экран, работаем только по уведомлениям
        if (TeleSafeConfig.safeMode) return

        if (event == null) return
        val source = event.source ?: return
        val packageName = event.packageName?.toString() ?: return

        if (!analyzer.shouldAnalyzePackage(packageName)) return

        val text = collectText(source)
        if (text.isBlank()) return

        scope.launch {
            analyzer.processScreenText(text, packageName)
        }
    }

    override fun onInterrupt() {
        // no-op
    }

    private fun collectText(root: AccessibilityNodeInfo): String {
        val sb = StringBuilder()
        fun traverse(node: AccessibilityNodeInfo?) {
            if (node == null) return
            val t = node.text?.toString()
            if (!t.isNullOrBlank()) {
                sb.appendLine(t)
            }
            for (i in 0 until node.childCount) {
                traverse(node.getChild(i))
            }
        }
        traverse(root)
        return sb.toString()
    }
}

