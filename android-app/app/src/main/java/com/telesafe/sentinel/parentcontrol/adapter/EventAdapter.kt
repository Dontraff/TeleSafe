package com.telesafe.sentinel.parentcontrol.adapter

import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.TextView
import androidx.recyclerview.widget.RecyclerView
import com.telesafe.sentinel.R

data class EventItem(
    val icon: Int,
    val title: String,
    val description: String,
    val time: String,
    val iconColor: Int
)

class EventAdapter(
    private var events: List<EventItem> = emptyList()
) : RecyclerView.Adapter<EventAdapter.ViewHolder>() {
    
    class ViewHolder(view: View) : RecyclerView.ViewHolder(view) {
        val iconContainer: View = view.findViewById(R.id.iconContainer)
        val tvTitle: TextView = view.findViewById(R.id.tvEventTitle)
        val tvDescription: TextView = view.findViewById(R.id.tvEventDescription)
        val tvTime: TextView = view.findViewById(R.id.tvEventTime)
    }
    
    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val view = LayoutInflater.from(parent.context)
            .inflate(R.layout.item_event, parent, false)
        return ViewHolder(view)
    }
    
    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        val event = events[position]
        holder.tvTitle.text = event.title
        holder.tvDescription.text = event.description
        holder.tvTime.text = event.time
        // TODO: Установить иконку и цвет
    }
    
    override fun getItemCount() = events.size
    
    fun updateEvents(newEvents: List<EventItem>) {
        events = newEvents
        notifyDataSetChanged()
    }
}

