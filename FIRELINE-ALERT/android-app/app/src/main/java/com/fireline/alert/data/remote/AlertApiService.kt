package com.fireline.alert.data.remote

import com.fireline.alert.data.model.AlertCreateResponseDto
import com.fireline.alert.data.model.AlertDto
import com.fireline.alert.data.model.DemoTriggerRequestDto
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

interface AlertApiService {
    @GET("health")
    suspend fun health(): Map<String, Any>

    @GET("api/alerts")
    suspend fun getAlerts(
        @Query("since") since: String? = null,
        @Query("limit") limit: Int = 200
    ): List<AlertDto>

    @POST("api/alerts/{alertId}/acknowledge")
    suspend fun acknowledge(@Path("alertId") alertId: String): AlertDto

    @POST("api/demo/trigger-alert")
    suspend fun triggerDemo(@Body body: DemoTriggerRequestDto): AlertCreateResponseDto

    companion object {
        fun create(baseUrl: String): AlertApiService {
            return Retrofit.Builder()
                .baseUrl(baseUrl)
                .addConverterFactory(GsonConverterFactory.create())
                .build()
                .create(AlertApiService::class.java)
        }
    }
}
