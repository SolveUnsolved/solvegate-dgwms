package com.solveunsolved.dgwms.network

import com.solveunsolved.dgwms.model.*
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST

data class PunchRequest(
    val personId: String,
    val movementType: String = "Inter-site",
    val sourceSite: String = "Site 1",
    val destSite: String? = "Site 2",
    val tenantId: String = "BFCL",
    val eventId: String? = null,
    val siteId: String? = null,
    val gateId: String? = null,
    val direction: String? = null,
    val timestamp: String? = null
)

data class PunchResponse(
    val status: String,
    val message: String? = null,
    val processingId: String? = null
)

data class ApiResponse<T>(
    val status: String,
    val message: String? = null,
    val record: T? = null
)

data class LicenseStatusResponse(
    val active: Boolean,
    val status: String,
    val tenantId: String,
    val daysRemaining: Int,
    val expiryDate: String,
    val message: String
)

interface ApiService {

    @GET("api/v1/license/status")
    suspend fun checkLicenseStatus(): Response<LicenseStatusResponse>

    @POST("api/v1/ingestion/punch")
    suspend fun ingestPunch(@Body request: PunchRequest): Response<PunchResponse>

    @GET("api/v1/control-tower/summary")
    suspend fun getControlTowerSummary(): Response<ControlTowerSummary>

    @POST("api/v1/passes/create")
    suspend fun createGatePass(@Body pass: GatePass): Response<ApiResponse<GatePass>>

    @POST("api/v1/visitors/checkin")
    suspend fun checkinVisitor(@Body visitor: VisitorRecord): Response<ApiResponse<VisitorRecord>>

    @POST("api/v1/materials/create")
    suspend fun createMaterialPass(@Body pass: MaterialPass): Response<ApiResponse<MaterialPass>>
}

object ApiClient {
    private var baseUrl: String = "https://dgwms.bfcl.com/"

    @Volatile
    private var instance: ApiService? = null

    val service: ApiService
        get() {
            return instance ?: synchronized(this) {
                instance ?: createService(baseUrl).also { instance = it }
            }
        }

    @Synchronized
    fun setBaseUrl(url: String) {
        val formattedUrl = if (url.endsWith("/")) url else "$url/"
        if (formattedUrl != baseUrl || instance == null) {
            baseUrl = formattedUrl
            instance = createService(formattedUrl)
        }
    }

    private fun createService(url: String): ApiService {
        val okHttpClient = okhttp3.OkHttpClient.Builder()
            .connectTimeout(15, java.util.concurrent.TimeUnit.SECONDS)
            .readTimeout(15, java.util.concurrent.TimeUnit.SECONDS)
            .writeTimeout(15, java.util.concurrent.TimeUnit.SECONDS)
            .build()

        val gson = com.google.gson.GsonBuilder()
            .setDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'")
            .setLenient()
            .create()
        return Retrofit.Builder()
            .baseUrl(url)
            .client(okHttpClient)
            .addConverterFactory(GsonConverterFactory.create(gson))
            .build()
            .create(ApiService::class.java)
    }
}
