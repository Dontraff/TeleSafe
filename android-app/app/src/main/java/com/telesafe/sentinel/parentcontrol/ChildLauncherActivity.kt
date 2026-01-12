package com.telesafe.sentinel.parentcontrol

import android.content.Intent
import android.os.Bundle
import android.os.CountDownTimer
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.telesafe.sentinel.R
import com.telesafe.sentinel.databinding.ActivityChildLauncherBinding
import com.telesafe.sentinel.parentcontrol.service.AppUsageTrackerService
import com.telesafe.sentinel.parentcontrol.service.TimeLimitEnforcerService
import com.telesafe.sentinel.service.ApiService
import androidx.core.content.ContextCompat
import kotlinx.coroutines.launch
import kotlinx.coroutines.flow.collectLatest
import android.os.Build

class ChildLauncherActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityChildLauncherBinding
    private val apiService = ApiService()
    private var timeLimitEnforcerService: TimeLimitEnforcerService? = null
    private var appUsageTrackerService: AppUsageTrackerService? = null
    private var countDownTimer: CountDownTimer? = null
    
    private val childDeviceId: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("child_device_id", "device_${System.currentTimeMillis()}") ?: "device_${System.currentTimeMillis()}"
    }
    
    private val backendUrl: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
    }
    
    private var timeRemainingMinutes: Long = 165 // 2 часа 45 минут по умолчанию
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            binding = ActivityChildLauncherBinding.inflate(layoutInflater)
            setContentView(binding.root)
            
            setupUI()
            startServices()
            loadTimeLimit()
            startTimer()
            loadBatteryLevel()
        } catch (e: Exception) {
            android.util.Log.e("ChildLauncherActivity", "Fatal error in onCreate", e)
            android.widget.Toast.makeText(this, "Ошибка инициализации: ${e.message}", android.widget.Toast.LENGTH_LONG).show()
            finish()
        }
    }
    
    private fun setupUI() {
        binding.btnRequestTime.setOnClickListener {
            requestTime()
        }
        
        // Обработчики для приложений
        // TODO: Добавить обработчики для каждого приложения
    }
    
    private fun startServices() {
        // Запускаем сервис контроля времени
        val timeLimitIntent = Intent(this, TimeLimitEnforcerService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(timeLimitIntent)
        } else {
            startService(timeLimitIntent)
        }
        bindService(timeLimitIntent, object : android.content.ServiceConnection {
            override fun onServiceConnected(name: android.content.ComponentName?, service: android.os.IBinder?) {
                val binder = service as TimeLimitEnforcerService.LocalBinder
                timeLimitEnforcerService = binder.getService()
                observeTimeLimit()
            }
            
            override fun onServiceDisconnected(name: android.content.ComponentName?) {
                timeLimitEnforcerService = null
            }
        }, BIND_AUTO_CREATE)
        
        // Запускаем сервис мониторинга приложений
        val appUsageIntent = Intent(this, AppUsageTrackerService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(appUsageIntent)
        } else {
            startService(appUsageIntent)
        }
        bindService(appUsageIntent, object : android.content.ServiceConnection {
            override fun onServiceConnected(name: android.content.ComponentName?, service: android.os.IBinder?) {
                val binder = service as AppUsageTrackerService.LocalBinder
                appUsageTrackerService = binder.getService()
                observeAppUsage()
            }
            
            override fun onServiceDisconnected(name: android.content.ComponentName?) {
                appUsageTrackerService = null
            }
        }, BIND_AUTO_CREATE)
    }
    
    private fun observeTimeLimit() {
        timeLimitEnforcerService?.let { service ->
            lifecycleScope.launch {
                service.timeLimitStatus.collectLatest { statusMap ->
                    // Обновляем UI на основе статуса лимитов
                    statusMap["daily"]?.let { status ->
                        timeRemainingMinutes = status.remainingMinutes.toLong()
                        updateTimer()
                        
                        if (status.isBlocked) {
                            // Переходим на экран блокировки
                            startActivity(Intent(this@ChildLauncherActivity, LockScreenActivity::class.java))
                            finish()
                        }
                    }
                }
            }
        }
    }
    
    private fun observeAppUsage() {
        appUsageTrackerService?.let { service ->
            lifecycleScope.launch {
                service.totalUsageToday.collectLatest { totalUsage ->
                    // Обновляем прогресс использования
                    val totalMinutes = (totalUsage / 60000).toInt()
                    val usedHours = totalMinutes / 60
                    val usedMinutes = totalMinutes % 60
                    binding.tvUsedToday.text = "${usedHours}ч ${usedMinutes}м"
                    
                    // Обновляем прогресс-бар (предполагаем лимит 5 часов = 300 минут)
                    val limitMinutes = 300
                    val progress = ((totalMinutes.toFloat() / limitMinutes) * 100).toInt().coerceIn(0, 100)
                    binding.progressUsage.progress = progress
                }
            }
        }
    }
    
    private fun loadTimeLimit() {
        lifecycleScope.launch {
            val settings = apiService.getParentControlSettings(backendUrl, childDeviceId)
            settings?.let {
                val dailyLimit = it.optInt("daily_time_limit", 300) // 5 часов по умолчанию
                // TODO: Вычислить оставшееся время на основе текущего использования
                timeRemainingMinutes = dailyLimit.toLong()
                updateTimer()
            }
        }
    }
    
    private fun startTimer() {
        countDownTimer?.cancel()
        countDownTimer = object : CountDownTimer(timeRemainingMinutes * 60000, 60000) {
            override fun onTick(millisUntilFinished: Long) {
                timeRemainingMinutes = millisUntilFinished / 60000
                updateTimer()
            }
            
            override fun onFinish() {
                // Время закончилось - переходим на экран блокировки
                startActivity(Intent(this@ChildLauncherActivity, LockScreenActivity::class.java))
                finish()
            }
        }.start()
    }
    
    private fun updateTimer() {
        val hours = (timeRemainingMinutes / 60).toInt()
        val minutes = (timeRemainingMinutes % 60).toInt()
        
        binding.tvTimeRemaining.text = String.format(java.util.Locale.getDefault(), "%d:%02d", hours, minutes)
        
        val timeText = when {
            hours > 0 -> "$hours ${if (hours == 1) "час" else "часа"} $minutes ${if (minutes == 1) "минута" else "минут"}"
            else -> "$minutes ${if (minutes == 1) "минута" else "минут"}"
        }
        binding.tvTimeRemainingText.text = timeText
    }
    
    private fun requestTime() {
        lifecycleScope.launch {
            binding.btnRequestTime.isEnabled = false
            binding.btnRequestTime.text = "Отправка..."
            
            val response = apiService.requestTime(
                backendUrl = backendUrl,
                childDeviceId = childDeviceId,
                requestedMinutes = 15,
                reason = "Нужно закончить домашнее задание"
            )
            
            if (response?.optBoolean("approved", false) == true) {
                val grantedMinutes = response.optInt("granted_minutes", 15)
                timeRemainingMinutes += grantedMinutes
                startTimer()
                
                binding.btnRequestTime.text = "✓ Запрос отправлен маме!"
                binding.btnRequestTime.setBackgroundColor(ContextCompat.getColor(this@ChildLauncherActivity, R.color.success))
                
                Toast.makeText(this@ChildLauncherActivity, "Мама одобрила запрос!", Toast.LENGTH_SHORT).show()
            } else {
                binding.btnRequestTime.text = "🙏 Попросить еще 15 минут"
                binding.btnRequestTime.isEnabled = true
                Toast.makeText(this@ChildLauncherActivity, "Запрос отправлен, ожидайте ответа", Toast.LENGTH_SHORT).show()
            }
        }
    }
    
    private fun loadBatteryLevel() {
        // TODO: Получить уровень батареи из системы
        val batteryLevel = 85 // Заглушка
        binding.tvBatteryLevel.text = "$batteryLevel%"
    }
    
    override fun onDestroy() {
        super.onDestroy()
        countDownTimer?.cancel()
    }
}

