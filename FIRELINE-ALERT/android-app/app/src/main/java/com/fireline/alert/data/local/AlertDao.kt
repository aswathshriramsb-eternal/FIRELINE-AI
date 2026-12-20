package com.fireline.alert.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.fireline.alert.data.model.AlertEntity
import kotlinx.coroutines.flow.Flow

@Dao
interface AlertDao {
    @Query("SELECT * FROM alerts ORDER BY detectedAt DESC")
    fun observeAll(): Flow<List<AlertEntity>>

    @Query("SELECT * FROM alerts WHERE alertId = :alertId LIMIT 1")
    suspend fun getById(alertId: String): AlertEntity?

    @Query("SELECT COUNT(*) FROM alerts WHERE (incidentId = :incidentId AND channel = :channel) OR alertId = :alertId")
    suspend fun countExisting(alertId: String, incidentId: String, channel: String): Int

    @Query("SELECT MAX(detectedAt) FROM alerts")
    suspend fun getLatestDetectedAt(): String?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertAll(items: List<AlertEntity>)

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertIfNew(item: AlertEntity): Long

    @Query("UPDATE alerts SET status = 'ACKNOWLEDGED' WHERE alertId = :alertId")
    suspend fun markAcknowledged(alertId: String)
}
