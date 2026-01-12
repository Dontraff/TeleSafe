package com.telesafe.sentinel.parentcontrol

import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.google.android.material.tabs.TabLayout
import com.telesafe.sentinel.R
import com.telesafe.sentinel.databinding.ActivityChildProfileBinding
import com.telesafe.sentinel.service.ApiService
import kotlinx.coroutines.launch

class ChildProfileActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityChildProfileBinding
    private val apiService = ApiService()
    
    private val childDeviceId: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("child_device_id", "device_${System.currentTimeMillis()}") ?: "device_${System.currentTimeMillis()}"
    }
    
    private val backendUrl: String by lazy {
        getSharedPreferences("settings", MODE_PRIVATE)
            .getString("backend_url", "http://10.0.2.2:8020") ?: "http://10.0.2.2:8020"
    }
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            binding = ActivityChildProfileBinding.inflate(layoutInflater)
            setContentView(binding.root)
            
            setupUI()
            loadData()
        } catch (e: Exception) {
            android.util.Log.e("ChildProfileActivity", "Fatal error in onCreate", e)
            android.widget.Toast.makeText(this, "Ошибка инициализации: ${e.message}", android.widget.Toast.LENGTH_LONG).show()
            finish()
        }
    }
    
    private fun setupUI() {
        binding.btnBack.setOnClickListener {
            finish()
        }
        
        // Настройка табов
        binding.tabLayout.addTab(binding.tabLayout.newTab().setText("Местоположение"))
        binding.tabLayout.addTab(binding.tabLayout.newTab().setText("Активность"))
        binding.tabLayout.addTab(binding.tabLayout.newTab().setText("Telegram"))
        binding.tabLayout.addTab(binding.tabLayout.newTab().setText("Ограничения"))
        
        binding.tabLayout.addOnTabSelectedListener(object : TabLayout.OnTabSelectedListener {
            override fun onTabSelected(tab: TabLayout.Tab?) {
                tab?.let {
                    when (it.position) {
                        0 -> showLocationTab()
                        1 -> showActivityTab()
                        2 -> showTelegramTab()
                        3 -> showRulesTab()
                    }
                }
            }
            
            override fun onTabUnselected(tab: TabLayout.Tab?) {}
            override fun onTabReselected(tab: TabLayout.Tab?) {}
        })
        
        // Показываем первый таб по умолчанию
        showLocationTab()
    }
    
    private fun showLocationTab() {
        lifecycleScope.launch {
            // Загружаем текущее местоположение
            val locations = apiService.getLocationHistory(
                backendUrl = backendUrl,
                childDeviceId = childDeviceId,
                startDate = getTodayDate(),
                endDate = getTodayDate()
            )
            
            if (locations.isNotEmpty()) {
                val location = locations.last()
                // TODO: Обновить UI с местоположением
            }
        }
    }
    
    private fun showActivityTab() {
        lifecycleScope.launch {
            // TODO: Загрузить статистику активности
        }
    }
    
    private fun showTelegramTab() {
        lifecycleScope.launch {
            // TODO: Загрузить данные Telegram
        }
    }
    
    private fun showRulesTab() {
        lifecycleScope.launch {
            // TODO: Загрузить правила и ограничения
        }
    }
    
    private fun loadData() {
        lifecycleScope.launch {
            // Загружаем данные профиля
        }
    }
    
    private fun getTodayDate(): String {
        val sdf = java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.getDefault())
        return sdf.format(java.util.Date())
    }
}

