package com.fireline.alert.data.remote

import com.fireline.alert.data.model.AcknowledgeBodyDto
import com.fireline.alert.data.model.AlertCreateResponseDto
import com.fireline.alert.data.model.AlertDto
import com.fireline.alert.data.model.CommunityAlertDto
import com.fireline.alert.data.model.CommunitySubscriptionDto
import com.fireline.alert.data.model.CommunitySubscriptionRequestDto
import com.fireline.alert.data.model.DemoTriggerRequestDto
import com.fireline.alert.data.model.DeviceRegistrationDto
import com.fireline.alert.data.model.LocalitiesResponseDto
import com.fireline.alert.data.model.OperationsAlertDto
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

    // Legacy Model 10 endpoints
    @GET("api/alerts")
    suspend fun getAlerts(
        @Query("since") since: String? = null,
        @Query("limit") limit: Int = 200
    ): List<AlertDto>

    @POST("api/alerts/{alertId}/acknowledge")
    suspend fun acknowledge(
        @Path("alertId") alertId: String,
        @Body body: AcknowledgeBodyDto? = null
    ): Map<String, Any>

    @POST("api/demo/trigger-alert")
    suspend fun triggerDemo(@Body body: DemoTriggerRequestDto): AlertCreateResponseDto

    // Dual System A (Operations) + System B (Community) endpoints
    @GET("api/operations/alerts")
    suspend fun getOperationsAlerts(@Query("limit") limit: Int = 200): List<OperationsAlertDto>

    @GET("api/community/alerts")
    suspend fun getCommunityAlerts(@Query("state") state: String? = "DISPATCHED"): List<CommunityAlertDto>

    @GET("api/community/localities")
    suspend fun getLocalities(): LocalitiesResponseDto

    @GET("api/community/subscriptions")
    suspend fun getSubscriptions(): List<CommunitySubscriptionDto>

    @POST("api/community/subscriptions")
    suspend fun createSubscription(@Body body: CommunitySubscriptionRequestDto): CommunitySubscriptionDto

    @POST("api/devices/register")
    suspend fun registerDevice(@Body body: DeviceRegistrationDto): Map<String, Any>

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
