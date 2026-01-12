package com.telesafe.sentinel.parentcontrol

import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.telesafe.sentinel.R
import com.telesafe.sentinel.databinding.ActivityRulesSettingsBinding
import com.telesafe.sentinel.service.ApiService
import kotlinx.coroutines.launch
import org.json.JSONObject

class RulesSettingsActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityRulesSettingsBinding
    private val apiService = ApiService()
    
    private val childDeviceId: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("child_device_id", "device_${System.currentTimeMillis()}") ?: "device_${System.currentTimeMillis()}"
    }
    
    private val backendUrl: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
    }
    
    private var screenTimeLimit: Int = 5 // часов
    private var sleepTimeEnabled: Boolean = true
    private var appBlockingEnabled: Boolean = true
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            binding = ActivityRulesSettingsBinding.inflate(layoutInflater)
            setContentView(binding.root)
            
            setupUI()
            loadSettings()
        } catch (e: Exception) {
            android.util.Log.e("RulesSettingsActivity", "Fatal error in onCreate", e)
            android.widget.Toast.makeText(this, "Ошибка инициализации: ${e.message}", android.widget.Toast.LENGTH_LONG).show()
            finish()
        }
    }
    
    private fun setupUI() {
        binding.btnBack.setOnClickListener {
            finish()
        }
        
        binding.btnSave.setOnClickListener {
            saveSettings()
        }
        
        // Переключатели
        binding.switchSleepTime.setOnCheckedChangeListener { _, isChecked ->
            sleepTimeEnabled = isChecked
            binding.sleepTimeContainer.visibility = if (isChecked) android.view.View.VISIBLE else android.view.View.GONE
        }
        
        binding.switchAppBlocking.setOnCheckedChangeListener { _, isChecked ->
            appBlockingEnabled = isChecked
            binding.appBlockingContainer.visibility = if (isChecked) android.view.View.VISIBLE else android.view.View.GONE
        }
        
        // Слайдер времени экрана
        binding.sliderScreenTime.addOnChangeListener { _, value, _ ->
            screenTimeLimit = value.toInt()
            binding.tvScreenTimeLimit.text = "${screenTimeLimit} ч"
        }
    }
    
    private fun loadSettings() {
        lifecycleScope.launch {
            val settings = apiService.getParentControlSettings(backendUrl, childDeviceId)
            settings?.let {
                screenTimeLimit = it.optInt("daily_time_limit", 5)
                sleepTimeEnabled = it.optBoolean("sleep_time_enabled", true)
                appBlockingEnabled = it.optBoolean("app_blocking_enabled", true)
                
                binding.sliderScreenTime.value = screenTimeLimit.toFloat()
                binding.tvScreenTimeLimit.text = "${screenTimeLimit} ч"
                binding.switchSleepTime.isChecked = sleepTimeEnabled
                binding.switchAppBlocking.isChecked = appBlockingEnabled
            }
        }
    }
    
    private fun saveSettings() {
        lifecycleScope.launch {
            binding.btnSave.isEnabled = false
            binding.btnSave.text = "Сохранение..."
            
            val settings = JSONObject().apply {
                put("child_device_id", childDeviceId)
                put("daily_time_limit", screenTimeLimit)
                put("sleep_time_enabled", sleepTimeEnabled)
                put("app_blocking_enabled", appBlockingEnabled)
                put("bedtime_start", "21:00")
                put("bedtime_end", "07:00")
            }
            
            val success = apiService.updateParentControlSettings(backendUrl, settings)
            
            if (success) {
                Toast.makeText(this@RulesSettingsActivity, "Настройки сохранены", Toast.LENGTH_SHORT).show()
                finish()
            } else {
                Toast.makeText(this@RulesSettingsActivity, "Ошибка сохранения", Toast.LENGTH_SHORT).show()
                binding.btnSave.isEnabled = true
                binding.btnSave.text = "Сохранить правила"
            }
        }
    }
}

