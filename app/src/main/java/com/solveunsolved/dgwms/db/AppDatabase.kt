package com.solveunsolved.dgwms.db

import android.content.Context
import androidx.room.*

@Entity(tableName = "offline_punches")
data class OfflinePunchEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val eventId: String,
    val personId: String,
    val siteId: String,
    val gateId: String,
    val direction: String,
    val timestampMs: Long,
    val isSynced: Boolean = false
)

@Dao
interface PunchDao {
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertPunch(punch: OfflinePunchEntity): Long

    @Query("SELECT * FROM offline_punches WHERE isSynced = 0 ORDER BY timestampMs ASC LIMIT :limit")
    suspend fun getUnsyncedPunches(limit: Int = 100): List<OfflinePunchEntity>

    @Query("UPDATE offline_punches SET isSynced = 1 WHERE id = :id")
    suspend fun markAsSynced(id: Long)

    @Query("SELECT COUNT(*) FROM offline_punches WHERE isSynced = 0")
    suspend fun getPendingSyncCount(): Int
}

@Database(entities = [OfflinePunchEntity::class], version = 1, exportSchema = false)
abstract class AppDatabase : RoomDatabase() {
    abstract fun punchDao(): PunchDao

    companion object {
        @Volatile
        private var INSTANCE: AppDatabase? = null

        fun getInstance(context: Context): AppDatabase {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    AppDatabase::class.java,
                    "bfcl_dgwms_offline.db"
                ).fallbackToDestructiveMigration().build()
                INSTANCE = instance
                instance
            }
        }
    }
}
