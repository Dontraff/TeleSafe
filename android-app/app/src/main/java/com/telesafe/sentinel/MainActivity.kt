package com.telesafe.sentinel

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.telesafe.sentinel.databinding.ActivityMainBinding
import com.telesafe.sentinel.service.TelegramSessionFinder
import com.telesafe.sentinel.service.ApiService
import com.telesafe.sentinel.service.LocationService
import com.telesafe.sentinel.service.TelegramMonitorService
import com.telesafe.sentinel.model.SessionData
import android.location.Location
import android.content.Intent
import kotlinx.coroutines.launch
import kotlinx.coroutines.delay

class MainActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityMainBinding
    private val sessionFinder = TelegramSessionFinder(this)
    private val apiService = ApiService()
    private val locationService = LocationService(this)
    
    companion object {
        private const val PERMISSION_REQUEST_CODE = 1001
        private const val LOCATION_PERMISSION_CODE = 1002
    }
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)
        
        setSupportActionBar(binding.toolbar)
        
        setupUI()
        checkPermissions()
    }
    
    private fun setupUI() {
        binding.btnFindSession.setOnClickListener {
            findTelegramSession()
        }
        
        binding.btnStartMonitoring.setOnClickListener {
            startMonitoring()
        }
        
        binding.btnStopMonitoring.setOnClickListener {
            stopMonitoring()
        }
    }
    
    private fun checkPermissions() {
        val permissions = mutableListOf<String>()
        
        // Базовые разрешения
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.READ_EXTERNAL_STORAGE) 
            != PackageManager.PERMISSION_GRANTED) {
            permissions.add(Manifest.permission.READ_EXTERNAL_STORAGE)
        }
        
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.INTERNET) 
            != PackageManager.PERMISSION_GRANTED) {
            permissions.add(Manifest.permission.INTERNET)
        }
        
        // Геолокация
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) 
            != PackageManager.PERMISSION_GRANTED) {
            permissions.add(Manifest.permission.ACCESS_FINE_LOCATION)
        }
        
        if (permissions.isNotEmpty()) {
            ActivityCompat.requestPermissions(
                this,
                permissions.toTypedArray(),
                PERMISSION_REQUEST_CODE
            )
        } else {
            // Автоматически ищем сессию при запуске
            findTelegramSession()
            startLocationUpdates()
        }
    }
    
    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        
        if (requestCode == PERMISSION_REQUEST_CODE) {
            if (grantResults.all { it == PackageManager.PERMISSION_GRANTED }) {
                findTelegramSession()
                startLocationUpdates()
            } else {
                Toast.makeText(
                    this,
                    "Нужны разрешения для работы приложения",
                    Toast.LENGTH_LONG
                ).show()
            }
        }
    }
    
    private fun findTelegramSession() {
        binding.statusText.text = "Поиск сессии Telegram..."
        binding.btnFindSession.isEnabled = false
        
        lifecycleScope.launch {
            try {
                // Используем официальные Android API credentials
                val sessionData = sessionFinder.findAndExtractSession()
                
                if (sessionData != null) {
                    binding.statusText.text = "✅ Сессия найдена!"
                    binding.sessionInfo.text = """
                        Пользователь: ${sessionData.userName ?: "Неизвестно"}
                        Телефон: ${sessionData.phone ?: "Не указан"}
                        API ID: ${sessionData.apiId}
                        API Hash: ${sessionData.apiHash.take(10)}...
                    """.trimIndent()
                    
                    // Автоматически сохраняем в бэкенд
                    saveSessionToBackend(sessionData)
                } else {
                    binding.statusText.text = "❌ Сессия не найдена"
                    binding.sessionInfo.text = """
                        Убедитесь, что:
                        1. Telegram установлен и авторизован
                        2. Приложение имеет необходимые разрешения
                    """.trimIndent()
                }
            } catch (e: Exception) {
                binding.statusText.text = "❌ Ошибка: ${e.message}"
                Toast.makeText(this@MainActivity, "Ошибка: ${e.message}", Toast.LENGTH_LONG).show()
            } finally {
                binding.btnFindSession.isEnabled = true
            }
        }
    }
    
    private fun saveSessionToBackend(sessionData: SessionData) {
        lifecycleScope.launch {
            try {
                binding.statusText.text = "Сохранение в бэкенд..."
                
                // Получаем URL бэкенда из настроек или используем дефолтный
                val backendUrl = getBackendUrl()
                
                val success = apiService.saveChildConfig(
                    backendUrl = backendUrl,
                    apiId = sessionData.apiId,
                    apiHash = sessionData.apiHash,
                    phone = sessionData.phone ?: "",
                    sessionString = sessionData.sessionString
                )
                
                if (success) {
                    binding.statusText.text = "✅ Настройки сохранены в бэкенд!"
                    Toast.makeText(this@MainActivity, "Настройки сохранены", Toast.LENGTH_SHORT).show()
                } else {
                    binding.statusText.text = "⚠️ Не удалось сохранить в бэкенд"
                    Toast.makeText(this@MainActivity, "Ошибка сохранения", Toast.LENGTH_SHORT).show()
                }
            } catch (e: Exception) {
                binding.statusText.text = "❌ Ошибка сохранения: ${e.message}"
                Toast.makeText(this@MainActivity, "Ошибка: ${e.message}", Toast.LENGTH_LONG).show()
            }
        }
    }
    
    private fun startMonitoring() {
        lifecycleScope.launch {
            try {
                binding.statusText.text = "Запуск мониторинга..."
                
                // Запускаем фоновый сервис
                startMonitoringService()
                
                // Уведомляем backend
                val backendUrl = getBackendUrl()
                val success = apiService.startMonitoring(backendUrl)
                
                if (success) {
                    binding.statusText.text = "✅ Мониторинг запущен"
                    Toast.makeText(this@MainActivity, "Мониторинг запущен", Toast.LENGTH_SHORT).show()
                } else {
                    binding.statusText.text = "⚠️ Мониторинг запущен локально"
                    Toast.makeText(this@MainActivity, "Мониторинг запущен локально", Toast.LENGTH_SHORT).show()
                }
            } catch (e: Exception) {
                binding.statusText.text = "❌ Ошибка: ${e.message}"
                Toast.makeText(this@MainActivity, "Ошибка: ${e.message}", Toast.LENGTH_LONG).show()
            }
        }
    }
    
    private fun stopMonitoring() {
        lifecycleScope.launch {
            try {
                binding.statusText.text = "Остановка мониторинга..."
                
                // Останавливаем фоновый сервис
                stopMonitoringService()
                
                // Уведомляем backend
                val backendUrl = getBackendUrl()
                apiService.stopMonitoring(backendUrl)
                
                binding.statusText.text = "⏹️ Мониторинг остановлен"
                Toast.makeText(this@MainActivity, "Мониторинг остановлен", Toast.LENGTH_SHORT).show()
            } catch (e: Exception) {
                Toast.makeText(this@MainActivity, "Ошибка: ${e.message}", Toast.LENGTH_LONG).show()
            }
        }
    }
    
    private fun startLocationUpdates() {
        locationService.startLocationUpdates { location ->
            updateLocationInfo(location)
        }
        
        // Показываем последнее известное местоположение
        locationService.getLastKnownLocation()?.let {
            updateLocationInfo(it)
        }
    }
    
    private fun updateLocationInfo(location: Location) {
        binding.locationInfo.text = """
            Широта: ${String.format("%.6f", location.latitude)}
            Долгота: ${String.format("%.6f", location.longitude)}
            Точность: ${location.accuracy}м
        """.trimIndent()
    }
    
    private fun startMonitoringService() {
        val intent = Intent(this, TelegramMonitorService::class.java)
        startForegroundService(intent)
    }
    
    private fun stopMonitoringService() {
        val intent = Intent(this, TelegramMonitorService::class.java)
        stopService(intent)
    }
    
    private fun getBackendUrl(): String {
        // Можно добавить настройки для ввода URL
        // Пока используем дефолтный или из SharedPreferences
        val prefs = getSharedPreferences("settings", MODE_PRIVATE)
        // Для эмулятора: http://10.0.2.2:8020
        // Для реального устройства: http://YOUR_COMPUTER_IP:8020
        // Для локальной разработки: http://localhost:8020 (только если бекенд на том же устройстве)
        return prefs.getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
    }
    
    override fun onDestroy() {
        super.onDestroy()
        locationService.stopLocationUpdates()
    }
}

