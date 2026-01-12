package com.telesafe.sentinel.parentcontrol

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.google.android.material.bottomnavigation.BottomNavigationView
import com.telesafe.sentinel.R
import com.telesafe.sentinel.databinding.ActivityParentDashboardBinding
import androidx.recyclerview.widget.LinearLayoutManager
import com.telesafe.sentinel.parentcontrol.adapter.EventAdapter
import com.telesafe.sentinel.parentcontrol.adapter.EventItem
import com.telesafe.sentinel.parentcontrol.data.repository.ParentControlRepository
import com.telesafe.sentinel.parentcontrol.service.LocationTrackingService
import com.telesafe.sentinel.parentcontrol.service.ParentControlService
import com.telesafe.sentinel.service.ApiService
import com.telesafe.sentinel.service.LocationService
import kotlinx.coroutines.launch
import kotlinx.coroutines.flow.collectLatest
import android.os.Build

class ParentDashboardActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityParentDashboardBinding
    private val apiService = ApiService()
    private val locationService = LocationService(this)
    private var locationTrackingService: LocationTrackingService? = null
    private lateinit var repository: ParentControlRepository
    private lateinit var eventAdapter: EventAdapter
    
    private val childDeviceId: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("child_device_id", "device_${System.currentTimeMillis()}") ?: "device_${System.currentTimeMillis()}"
    }
    
    private val backendUrl: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
    }
    
    companion object {
        private const val LOCATION_PERMISSION_CODE = 1001
    }
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            binding = ActivityParentDashboardBinding.inflate(layoutInflater)
            setContentView(binding.root)
            
            repository = ParentControlRepository(this, apiService, backendUrl, childDeviceId)
            
            setupUI()
            setupRecyclerView()
            checkPermissions()
            startServices()
            loadData()
        } catch (e: Exception) {
            android.util.Log.e("ParentDashboardActivity", "Fatal error in onCreate", e)
            android.widget.Toast.makeText(this, "Ошибка инициализации: ${e.message}", android.widget.Toast.LENGTH_LONG).show()
            finish()
        }
    }
    
    private fun setupRecyclerView() {
        eventAdapter = EventAdapter()
        binding.recyclerViewEvents.layoutManager = LinearLayoutManager(this)
        binding.recyclerViewEvents.adapter = eventAdapter
    }
    
    private fun setupUI() {
        // Bottom Navigation
        binding.bottomNavigation.setOnItemSelectedListener { item ->
            when (item.itemId) {
                R.id.nav_home -> {
                    // Уже на главной
                    true
                }
                R.id.nav_profile -> {
                    startActivity(Intent(this, ChildProfileActivity::class.java))
                    true
                }
                R.id.nav_rules -> {
                    startActivity(Intent(this, RulesSettingsActivity::class.java))
                    true
                }
                R.id.nav_settings -> {
                    // TODO: Открыть настройки
                    true
                }
                else -> false
            }
        }
        
        // Кнопки быстрых действий
        binding.btnAddTime.setOnClickListener {
            showAddTimeDialog()
        }
        
        binding.btnCall.setOnClickListener {
            // Звонок ребенку через Intent
            val intent = Intent(Intent.ACTION_DIAL)
            // TODO: Получить номер телефона из настроек
            startActivity(intent)
        }
        
        binding.btnLock.setOnClickListener {
            showLockDeviceDialog()
        }
        
        binding.btnSettings.setOnClickListener {
            startActivity(Intent(this, RulesSettingsActivity::class.java))
        }
        
        binding.btnLocationDetails.setOnClickListener {
            startActivity(Intent(this, ChildProfileActivity::class.java))
        }
        
        binding.btnNotifications.setOnClickListener {
            startActivity(Intent(this, NotificationsActivity::class.java))
        }
        
        binding.btnViewAllEvents.setOnClickListener {
            // TODO: Показать все события
            Toast.makeText(this, "Все события", Toast.LENGTH_SHORT).show()
        }
    }
    
    private fun checkPermissions() {
        val permissions = mutableListOf<String>()
        
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) 
            != PackageManager.PERMISSION_GRANTED) {
            permissions.add(Manifest.permission.ACCESS_FINE_LOCATION)
        }
        
        if (permissions.isNotEmpty()) {
            ActivityCompat.requestPermissions(
                this,
                permissions.toTypedArray(),
                LOCATION_PERMISSION_CODE
            )
        }
    }
    
    private fun startServices() {
        // Запускаем главный сервис родительского контроля
        val serviceIntent = Intent(this, ParentControlService::class.java)
        serviceIntent.action = ParentControlService.ACTION_START
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(serviceIntent)
        } else {
            startService(serviceIntent)
        }
        
        // Запускаем отслеживание местоположения
        val locationIntent = Intent(this, LocationTrackingService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(locationIntent)
        } else {
            startService(locationIntent)
        }
        
        // Подключаемся к LocationTrackingService
        bindService(locationIntent, object : android.content.ServiceConnection {
            override fun onServiceConnected(name: android.content.ComponentName?, service: android.os.IBinder?) {
                val binder = service as LocationTrackingService.LocalBinder
                locationTrackingService = binder.getService()
                observeLocation()
            }
            
            override fun onServiceDisconnected(name: android.content.ComponentName?) {
                locationTrackingService = null
            }
        }, BIND_AUTO_CREATE)
        
        // Запускаем мониторинг Telegram
        val telegramMonitorIntent = Intent(this, com.telesafe.sentinel.parentcontrol.service.TelegramMonitorService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(telegramMonitorIntent)
        } else {
            startService(telegramMonitorIntent)
        }
    }
    
    private fun observeLocation() {
        locationTrackingService?.let { service ->
            lifecycleScope.launch {
                service.currentLocation.collectLatest { location ->
                    location?.let { updateLocation(it) }
                }
            }
        }
    }
    
    private fun updateLocation(location: Location) {
        // Обновляем UI
        binding.tvLocationStatus.text = "Сейчас: Школа №15" // TODO: Получить адрес из координат
        
        // Сохраняем через репозиторий
        lifecycleScope.launch {
            repository.saveLocation(location)
        }
    }
    
    private fun loadData() {
        lifecycleScope.launch {
            // Загружаем настройки
            val settings = apiService.getParentControlSettings(backendUrl, childDeviceId)
            
            // Загружаем статистику
            loadStatistics()
            
            // Загружаем последние события
            loadRecentEvents()
        }
        
        // Периодически обновляем данные каждые 30 секунд
        lifecycleScope.launch {
            while (true) {
                kotlinx.coroutines.delay(30000) // 30 секунд
                loadRecentEvents()
                loadStatistics()
            }
        }
    }
    
    private suspend fun loadStatistics() {
        // Загружаем статистику из бекенда
        val stats = apiService.getStatistics(backendUrl, childDeviceId)
        stats?.let {
            val statistics = it.optJSONObject("statistics")
            statistics?.let { stat ->
                // Батарея
                val battery = stat.optInt("battery_level", -1)
                if (battery > 0) {
                    binding.tvBatteryLevel.text = "$battery%"
                } else {
                    binding.tvBatteryLevel.text = "—"
                }
                
                // Время онлайн
                val onlineTime = stat.optJSONObject("online_time")
                onlineTime?.let { time ->
                    val hours = time.optInt("hours", 0)
                    val minutes = time.optInt("minutes", 0)
                    binding.tvOnlineTime.text = "${hours}ч ${minutes}м"
                } ?: run {
                    binding.tvOnlineTime.text = "0ч 0м"
                }
                
                // Угрозы
                val threats = stat.optInt("threats_count", 0)
                binding.tvThreatsCount.text = threats.toString()
            }
        } ?: run {
            // Заглушки если нет данных
            binding.tvBatteryLevel.text = "—"
            binding.tvOnlineTime.text = "0ч 0м"
            binding.tvThreatsCount.text = "0"
        }
    }
    
    private fun showAddTimeDialog() {
        val builder = android.app.AlertDialog.Builder(this)
        val inflater = layoutInflater
        val dialogView = inflater.inflate(android.R.layout.simple_list_item_1, null)
        
        val input = android.widget.EditText(this)
        input.hint = "Минуты"
        input.inputType = android.text.InputType.TYPE_CLASS_NUMBER
        
        builder.setTitle("Добавить время")
        builder.setMessage("Сколько минут добавить?")
        builder.setView(input)
        
        builder.setPositiveButton("Добавить") { _, _ ->
            val minutes = input.text.toString().toIntOrNull() ?: 0
            if (minutes > 0) {
                lifecycleScope.launch {
                    val success = apiService.addTimeToChild(
                        backendUrl = backendUrl,
                        childDeviceId = childDeviceId,
                        additionalMinutes = minutes,
                        reason = "Родитель добавил время"
                    )
                    if (success) {
                        Toast.makeText(this@ParentDashboardActivity, "Добавлено $minutes минут", Toast.LENGTH_SHORT).show()
                        loadData()
                    } else {
                        Toast.makeText(this@ParentDashboardActivity, "Ошибка", Toast.LENGTH_SHORT).show()
                    }
                }
            } else {
                Toast.makeText(this, "Введите корректное число", Toast.LENGTH_SHORT).show()
            }
        }
        
        builder.setNegativeButton("Отмена", null)
        builder.show()
    }
    
    private fun showLockDeviceDialog() {
        val builder = android.app.AlertDialog.Builder(this)
        builder.setTitle("Блокировка устройства")
        builder.setMessage("Заблокировать устройство ребенка?")
        
        builder.setPositiveButton("Заблокировать") { _, _ ->
            lifecycleScope.launch {
                val success = apiService.lockDevice(
                    backendUrl = backendUrl,
                    childDeviceId = childDeviceId,
                    lockDurationMinutes = 0 // 0 = до разблокировки родителем
                )
                if (success) {
                    Toast.makeText(this@ParentDashboardActivity, "Устройство заблокировано", Toast.LENGTH_SHORT).show()
                } else {
                    Toast.makeText(this@ParentDashboardActivity, "Ошибка блокировки", Toast.LENGTH_SHORT).show()
                }
            }
        }
        
        builder.setNegativeButton("Отмена", null)
        builder.show()
    }
    
    private suspend fun loadRecentEvents() {
        // Загружаем уведомления
        val alerts = repository.getAlerts(unreadOnly = true)
        
        // Показываем уведомления через NotificationService
        val notificationService = com.telesafe.sentinel.parentcontrol.service.NotificationService(this)
        alerts.forEach { alert ->
            val severity = alert.optString("severity", "medium")
            val alertType = alert.optString("alert_type", "")
            val message = alert.optString("message", "")
            val alertId = alert.optLong("id", 0)
            
            // Показываем только критические и высокие уведомления
            if (severity in listOf("critical", "high")) {
                val title = when (alertType) {
                    "telegram_fraud" -> "⚠️ Мошенничество в Telegram"
                    "telegram_bullying" -> "⚠️ Буллинг в Telegram"
                    "telegram_grooming" -> "🚨 Опасный контакт"
                    "dangerous_file" -> "🚨 Опасный файл"
                    "suspicious_telegram" -> "⚠️ Подозрительное сообщение"
                    else -> "Уведомление Telesafe"
                }
                notificationService.showThreatAlert(title, message, severity, alertId)
            }
        }
        
        // Преобразуем уведомления в события
        val events = alerts.take(3).map { alert ->
            val alertType = alert.optString("alert_type", "")
            val icon = when (alertType) {
                "low_battery" -> android.R.drawable.ic_lock_idle_low_battery
                "geofence_exit" -> android.R.drawable.ic_menu_mylocation
                "telegram_fraud", "telegram_bullying", "telegram_grooming", "dangerous_file" -> android.R.drawable.ic_dialog_alert
                "suspicious_telegram" -> android.R.drawable.ic_dialog_info
                else -> android.R.drawable.ic_dialog_info
            }
            val iconColor = when (alert.optString("severity", "medium")) {
                "critical", "high" -> ContextCompat.getColor(this@ParentDashboardActivity, R.color.error)
                "medium" -> ContextCompat.getColor(this@ParentDashboardActivity, R.color.warning)
                else -> ContextCompat.getColor(this@ParentDashboardActivity, R.color.info)
            }
            
            EventItem(
                icon = icon,
                title = alert.optString("message", ""),
                description = getAlertDescription(alertType),
                time = formatTime(alert.optString("timestamp", "")),
                iconColor = iconColor
            )
        }
        
        // Добавляем заглушки если событий мало
        if (events.isEmpty()) {
            val defaultEvents = listOf(
                EventItem(
                    icon = android.R.drawable.ic_menu_mylocation,
                    title = "Прибыла в школу",
                    description = "08:15, Школа №15",
                    time = "1ч назад",
                    iconColor = ContextCompat.getColor(this@ParentDashboardActivity, R.color.success)
                ),
                EventItem(
                    icon = android.R.drawable.ic_menu_recent_history,
                    title = "Включено устройство",
                    description = "Доступ к приложениям разрешён",
                    time = "2ч назад",
                    iconColor = ContextCompat.getColor(this@ParentDashboardActivity, R.color.info)
                )
            )
            eventAdapter.updateEvents(defaultEvents)
        } else {
            eventAdapter.updateEvents(events)
        }
    }
    
    private fun getAlertDescription(alertType: String): String {
        return when (alertType) {
            "telegram_fraud" -> "Финансовое мошенничество"
            "telegram_bullying" -> "Буллинг и агрессия"
            "telegram_grooming" -> "Попытка выманить данные"
            "dangerous_file" -> "Опасный файл заблокирован"
            "suspicious_telegram" -> "Подозрительное сообщение"
            else -> "Событие безопасности"
        }
    }
    
    private fun formatTime(timestamp: String): String {
        // TODO: Форматировать timestamp в относительное время
        return "1ч назад"
    }
    
    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        
        if (requestCode == LOCATION_PERMISSION_CODE) {
            if (grantResults.all { it == PackageManager.PERMISSION_GRANTED }) {
                startServices()
            } else {
                Toast.makeText(
                    this,
                    "Нужны разрешения для отслеживания местоположения",
                    Toast.LENGTH_LONG
                ).show()
            }
        }
    }
    
    override fun onDestroy() {
        super.onDestroy()
        locationService.stopLocationUpdates()
    }
}

