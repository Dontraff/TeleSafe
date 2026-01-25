package com.telesafe.guard

import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        requestNotificationPermissionIfNeeded()
        setContent {
            TeleSafeRoot(
                onOpenAccessibility = { openAccessibilitySettings() },
                onOpenNotificationAccess = { openNotificationListenerSettings() }
            )
        }
    }

    private fun openAccessibilitySettings() {
        startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
    }

    private fun openNotificationListenerSettings() {
        startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
    }

    private fun requestNotificationPermissionIfNeeded() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return
        val permission = android.Manifest.permission.POST_NOTIFICATIONS
        val granted = ContextCompat.checkSelfPermission(this, permission) == PackageManager.PERMISSION_GRANTED
        if (!granted) {
            ActivityCompat.requestPermissions(this, arrayOf(permission), 1001)
        }
    }
}

@Composable
private fun TeleSafeRoot(
    onOpenAccessibility: () -> Unit,
    onOpenNotificationAccess: () -> Unit
) {
    MaterialTheme {
        Surface(modifier = Modifier.fillMaxSize()) {
            val safeModeState = remember { mutableStateOf(TeleSafeConfig.safeMode) }

            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(24.dp),
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(
                    text = "TeleSafe Guard",
                    style = MaterialTheme.typography.headlineMedium
                )
                Text(
                    text = "Включи специальные возможности и доступ к уведомлениям, чтобы TeleSafe мог предупреждать о рисках.",
                    modifier = Modifier.padding(top = 16.dp, bottom = 24.dp)
                )
                Button(onClick = onOpenAccessibility) {
                    Text("Открыть настройки специальных возможностей")
                }

                // кнопка к настройкам доступа к уведомлениям
                Button(
                    onClick = onOpenNotificationAccess,
                    modifier = Modifier.padding(top = 12.dp)
                ) {
                    Text("Открыть доступ к уведомлениям (Notification Listener)")
                }

                // Safe mode переключатель
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(top = 24.dp),
                    verticalArrangement = Arrangement.Top,
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(
                        text = "Safe mode: только уведомления (без чтения экрана)",
                        modifier = Modifier.padding(bottom = 8.dp)
                    )
                    Switch(
                        checked = safeModeState.value,
                        onCheckedChange = { enabled ->
                            safeModeState.value = enabled
                            TeleSafeConfig.safeMode = enabled
                        }
                    )
                }
            }
        }
    }
}

