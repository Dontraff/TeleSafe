package com.telesafe.sentinel.parentcontrol

import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import com.telesafe.sentinel.R
import com.telesafe.sentinel.databinding.ActivityNotificationsBinding
import com.telesafe.sentinel.service.ApiService
import kotlinx.coroutines.launch

class NotificationsActivity : AppCompatActivity() {
    
    private lateinit var binding: ActivityNotificationsBinding
    private val apiService = ApiService()
    private lateinit var adapter: NotificationsAdapter
    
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
            binding = ActivityNotificationsBinding.inflate(layoutInflater)
            setContentView(binding.root)
            
            setupUI()
            loadNotifications()
        } catch (e: Exception) {
            android.util.Log.e("NotificationsActivity", "Fatal error in onCreate", e)
            android.widget.Toast.makeText(this, "Ошибка инициализации: ${e.message}", android.widget.Toast.LENGTH_LONG).show()
            finish()
        }
    }
    
    private fun setupUI() {
        binding.btnBack.setOnClickListener {
            finish()
        }
        
        adapter = NotificationsAdapter(emptyList())
        binding.recyclerViewNotifications.layoutManager = LinearLayoutManager(this)
        binding.recyclerViewNotifications.adapter = adapter
    }
    
    private fun loadNotifications() {
        lifecycleScope.launch {
            val alerts = apiService.getAlerts(backendUrl, childDeviceId, unreadOnly = false)
            adapter.updateNotifications(alerts.map { AlertItem.fromJson(it) })
        }
    }
}

data class AlertItem(
    val id: Long,
    val type: String,
    val message: String,
    val severity: String,
    val timestamp: String,
    val read: Boolean
) {
    companion object {
        fun fromJson(json: org.json.JSONObject): AlertItem {
            return AlertItem(
                id = json.optLong("id", 0),
                type = json.optString("alert_type", ""),
                message = json.optString("message", ""),
                severity = json.optString("severity", "medium"),
                timestamp = json.optString("timestamp", ""),
                read = json.optBoolean("read", false)
            )
        }
    }
}

class NotificationsAdapter(
    private var notifications: List<AlertItem>
) : androidx.recyclerview.widget.RecyclerView.Adapter<NotificationsAdapter.ViewHolder>() {
    
    class ViewHolder(val view: android.view.View) : androidx.recyclerview.widget.RecyclerView.ViewHolder(view)
    
    override fun onCreateViewHolder(parent: android.view.ViewGroup, viewType: Int): ViewHolder {
        val view = android.view.LayoutInflater.from(parent.context)
            .inflate(android.R.layout.simple_list_item_2, parent, false)
        return ViewHolder(view)
    }
    
    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        val notification = notifications[position]
        val text1 = holder.view.findViewById<android.widget.TextView>(android.R.id.text1)
        val text2 = holder.view.findViewById<android.widget.TextView>(android.R.id.text2)
        
        text1.text = notification.message
        text2.text = notification.timestamp
    }
    
    override fun getItemCount() = notifications.size
    
    fun updateNotifications(newNotifications: List<AlertItem>) {
        notifications = newNotifications
        notifyDataSetChanged()
    }
}

