package com.telesafe.sentinel

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.telesafe.sentinel.databinding.ActivityMainBinding
import com.telesafe.sentinel.service.TelegramSessionFinder
import com.telesafe.sentinel.service.ApiService
import com.telesafe.sentinel.service.TelegramMonitorService
import com.telesafe.sentinel.model.SessionData
import android.content.Intent
import android.os.Build
import kotlinx.coroutines.launch

class MainActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityMainBinding
    private val sessionFinder = TelegramSessionFinder(this)
    private val apiService = ApiService()
    private var isMonitoring = false
    
    companion object {
        private const val PERMISSION_REQUEST_CODE = 1001
    }
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)
        
        setupUI()
        checkPermissions()
    }
    
    private fun setupUI() {
        binding.btnStartMonitoring.setOnClickListener {
            startAIMonitoring()
        }
        
        binding.btnStopMonitoring.setOnClickListener {
            stopAIMonitoring()
        }
    }
    
    private fun checkPermissions() {
        val permissions = mutableListOf<String>()
        
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.READ_EXTERNAL_STORAGE) 
            != PackageManager.PERMISSION_GRANTED) {
            permissions.add(Manifest.permission.READ_EXTERNAL_STORAGE)
        }
        
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            if (ContextCompat.checkSelfPermission(this, Manifest.permission.READ_MEDIA_IMAGES) 
                != PackageManager.PERMISSION_GRANTED) {
                permissions.add(Manifest.permission.READ_MEDIA_IMAGES)
            }
        }
        
        if (permissions.isNotEmpty()) {
            ActivityCompat.requestPermissions(
                this,
                permissions.toTypedArray(),
                PERMISSION_REQUEST_CODE
            )
        } else {
            initializeMonitoring()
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
                initializeMonitoring()
            } else {
                updateStatus("❌ Нужны разрешения для работы", false)
                Toast.makeText(
                    this,
                    "Нужны разрешения для работы приложения",
                    Toast.LENGTH_LONG
                ).show()
            }
        }
    }
    
    private fun initializeMonitoring() {
        lifecycleScope.launch {
            try {
                updateStatus("Инициализация ИИ-контроля...", false)
                
                // Находим сессию Telegram
                val sessionData = sessionFinder.findAndExtractSession()
                
                if (sessionData != null) {
                    // Сохраняем в бэкенд
                    saveSessionToBackend(sessionData)
                } else {
                    updateStatus("❌ Сессия Telegram не найдена", false)
                    Toast.makeText(
                        this@MainActivity,
                        "Установите и авторизуйтесь в Telegram",
                        Toast.LENGTH_LONG
                    ).show()
                }
            } catch (e: Exception) {
                updateStatus("❌ Ошибка: ${e.message}", false)
            }
        }
    }
    
    private fun saveSessionToBackend(sessionData: SessionData) {
        lifecycleScope.launch {
            try {
                updateStatus("Подключение к серверу...", false)
                
                val backendUrl = getBackendUrl()
                
                val success = apiService.saveChildConfig(
                    backendUrl = backendUrl,
                    apiId = sessionData.apiId,
                    apiHash = sessionData.apiHash,
                    phone = sessionData.phone ?: "",
                    sessionString = sessionData.sessionString
                )
                
                if (success) {
                    updateStatus("✅ ИИ-контроль готов к работе", true)
                } else {
                    updateStatus("⚠️ Ошибка подключения к серверу", false)
                }
            } catch (e: Exception) {
                updateStatus("❌ Ошибка: ${e.message}", false)
            }
        }
    }
    
    private fun startAIMonitoring() {
        if (isMonitoring) {
            Toast.makeText(this, "ИИ-контроль уже запущен", Toast.LENGTH_SHORT).show()
            return
        }
        
        lifecycleScope.launch {
            try {
                updateStatus("Запуск ИИ-контроля...", false)
                
                // Запускаем фоновый сервис мониторинга
                startMonitoringService()
                
                // Уведомляем backend
                val backendUrl = getBackendUrl()
                val success = apiService.startMonitoring(backendUrl)
                
                if (success) {
                    isMonitoring = true
                    updateStatus("✅ ИИ-контроль активен", true)
                    updateButtonStates(true)
                    Toast.makeText(this@MainActivity, "ИИ-контроль запущен", Toast.LENGTH_SHORT).show()
                } else {
                    // Даже если backend недоступен, запускаем локально
                    isMonitoring = true
                    updateStatus("⚠️ ИИ-контроль запущен локально", true)
                    updateButtonStates(true)
                    Toast.makeText(this@MainActivity, "ИИ-контроль запущен локально", Toast.LENGTH_SHORT).show()
                }
            } catch (e: Exception) {
                updateStatus("❌ Ошибка: ${e.message}", false)
            }
        }
    }
    
    private fun stopAIMonitoring() {
        if (!isMonitoring) {
            Toast.makeText(this, "ИИ-контроль не запущен", Toast.LENGTH_SHORT).show()
            return
        }
        
        lifecycleScope.launch {
            try {
                updateStatus("Остановка ИИ-контроля...", false)
                
                stopMonitoringService()
                
                val backendUrl = getBackendUrl()
                apiService.stopMonitoring(backendUrl)
                
                isMonitoring = false
                updateStatus("⏹️ ИИ-контроль остановлен", false)
                updateButtonStates(false)
                Toast.makeText(this@MainActivity, "ИИ-контроль остановлен", Toast.LENGTH_SHORT).show()
            } catch (e: Exception) {
                Toast.makeText(this@MainActivity, "Ошибка: ${e.message}", Toast.LENGTH_LONG).show()
            }
        }
    }
    
    private fun updateStatus(text: String, isActive: Boolean) {
        binding.statusText.text = text
        
        // Обновляем цвет индикатора
        val color = when {
            text.contains("✅") -> getColor(android.R.color.holo_green_dark)
            text.contains("❌") -> getColor(android.R.color.holo_red_dark)
            text.contains("⚠️") -> getColor(android.R.color.holo_orange_dark)
            isActive -> getColor(android.R.color.holo_blue_dark)
            else -> getColor(android.R.color.holo_blue_light)
        }
        
        binding.statusText.setTextColor(color)
        binding.statusIndicator.setBackgroundTintList(
            android.content.res.ColorStateList.valueOf(color)
        )
    }
    
    private fun updateButtonStates(monitoring: Boolean) {
        binding.btnStartMonitoring.isEnabled = !monitoring
        binding.btnStopMonitoring.isEnabled = monitoring
    }
    
    private fun startMonitoringService() {
        val intent = Intent(this, TelegramMonitorService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(intent)
        } else {
            startService(intent)
        }
    }
    
    private fun stopMonitoringService() {
        val intent = Intent(this, TelegramMonitorService::class.java)
        stopService(intent)
    }
    
    private fun getBackendUrl(): String {
        val prefs = getSharedPreferences("settings", MODE_PRIVATE)
        return prefs.getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
    }
}


