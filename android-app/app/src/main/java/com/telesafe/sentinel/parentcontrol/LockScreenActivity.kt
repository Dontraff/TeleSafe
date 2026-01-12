package com.telesafe.sentinel.parentcontrol

import android.os.Bundle
import android.os.CountDownTimer
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.telesafe.sentinel.R
import com.telesafe.sentinel.databinding.ActivityLockScreenBinding
import com.telesafe.sentinel.service.ApiService
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.*

class LockScreenActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityLockScreenBinding
    private val apiService = ApiService()
    private var requestSent = false
    private var timeTimer: CountDownTimer? = null
    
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
            binding = ActivityLockScreenBinding.inflate(layoutInflater)
            setContentView(binding.root)
            
            setupUI()
            updateCurrentTime()
            startTimeTimer()
        } catch (e: Exception) {
            android.util.Log.e("LockScreenActivity", "Fatal error in onCreate", e)
            android.widget.Toast.makeText(this, "Ошибка инициализации: ${e.message}", android.widget.Toast.LENGTH_LONG).show()
            finish()
        }
    }
    
    private fun setupUI() {
        binding.btnRequestUnlock.setOnClickListener {
            if (!requestSent) {
                requestUnlock()
            }
        }
    }
    
    private fun updateCurrentTime() {
        val sdf = SimpleDateFormat("HH:mm", Locale.getDefault())
        binding.tvCurrentTime.text = sdf.format(Date())
    }
    
    private fun startTimeTimer() {
        timeTimer = object : CountDownTimer(Long.MAX_VALUE, 60000) {
            override fun onTick(millisUntilFinished: Long) {
                updateCurrentTime()
            }
            
            override fun onFinish() {}
        }.start()
    }
    
    private fun requestUnlock() {
        lifecycleScope.launch {
            binding.btnRequestUnlock.isEnabled = false
            binding.btnRequestUnlock.text = "Отправка..."
            
            val response = apiService.requestTime(
                backendUrl = backendUrl,
                childDeviceId = childDeviceId,
                requestedMinutes = 30,
                reason = "Попросил разблокировать устройство"
            )
            
            if (response != null) {
                requestSent = true
                binding.btnRequestUnlock.text = "✓ Запрос отправлен!"
                binding.btnRequestUnlock.setBackgroundColor(ContextCompat.getColor(this@LockScreenActivity, R.color.success))
                
                binding.requestSentContainer.visibility = android.view.View.VISIBLE
                
                Toast.makeText(this@LockScreenActivity, "Запрос отправлен маме!", Toast.LENGTH_SHORT).show()
            } else {
                binding.btnRequestUnlock.isEnabled = true
                binding.btnRequestUnlock.text = "🙏 Попросить маму разблокировать"
                Toast.makeText(this@LockScreenActivity, "Ошибка отправки запроса", Toast.LENGTH_SHORT).show()
            }
        }
    }
    
    override fun onDestroy() {
        super.onDestroy()
        timeTimer?.cancel()
    }
    
    override fun onBackPressed() {
        // Блокируем кнопку "Назад"
        // Не вызываем super.onBackPressed()
    }
}

