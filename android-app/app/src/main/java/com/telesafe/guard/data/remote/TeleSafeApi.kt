package com.telesafe.guard.data.remote

import retrofit2.http.Body
import retrofit2.http.POST

data class AnalyzeRequest(val text: String)

data class AnalyzeResponse(
    val risk_score: Float,
    val category: String,
    val reason: String
)

interface TeleSafeApi {
    @POST("analyze_text")
    suspend fun analyzeText(@Body body: AnalyzeRequest): AnalyzeResponse
}

