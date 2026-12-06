package com.solveunsolved.dgwms.repository

import android.content.Context
import android.util.Log
import com.solveunsolved.dgwms.db.AppDatabase
import com.solveunsolved.dgwms.db.OfflinePunchEntity
import com.solveunsolved.dgwms.model.*
import com.solveunsolved.dgwms.network.ApiClient
import com.solveunsolved.dgwms.network.PunchRequest
import kotlinx.coroutines.CoroutineExceptionHandler
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import java.util.UUID

object GateRepository {

    private val punches = java.util.Collections.synchronizedList(mutableListOf<PunchEvent>())
    private val journeys = java.util.Collections.synchronizedList(mutableListOf<MovementJourney>())
    private val passes = java.util.Collections.synchronizedList(mutableListOf<GatePass>())
    private val visitors = java.util.Collections.synchronizedList(mutableListOf<VisitorRecord>())
    private val materialPasses = java.util.Collections.synchronizedList(mutableListOf<MaterialPass>())
    private val safetyChecks = java.util.Collections.synchronizedList(mutableListOf<SafetyCheck>())

    private var appDatabase: AppDatabase? = null
    private val earlyOfflinePunches = java.util.Collections.synchronizedList(mutableListOf<OfflinePunchEntity>())

    private val repositoryExceptionHandler = CoroutineExceptionHandler { _, throwable ->
        Log.e("GateRepository", "Background repository operation failed", throwable)
    }
    private val repositoryScope = CoroutineScope(SupervisorJob() + Dispatchers.IO + repositoryExceptionHandler)

    fun initDatabase(context: Context) {
        if (appDatabase == null) {
            appDatabase = AppDatabase.getInstance(context)
            flushEarlyPunches()
            syncPendingOfflinePunches()
        }
    }

    private fun flushEarlyPunches() {
        appDatabase?.let { db ->
            repositoryScope.launch {
                val toFlush = synchronized(earlyOfflinePunches) {
                    val listCopy = ArrayList(earlyOfflinePunches)
                    earlyOfflinePunches.clear()
                    listCopy
                }
                for (p in toFlush) {
                    try {
                        val id = db.punchDao().insertPunch(p)
                        trySendPunchToNetwork(id, p)
                    } catch (e: Exception) {
                        Log.e("GateRepository", "Failed to flush early offline punch", e)
                    }
                }
            }
        }
    }

    private fun <T> trimList(list: MutableList<T>, maxCapacity: Int = 500) {
        synchronized(list) {
            while (list.size > maxCapacity) {
                list.removeAt(list.size - 1)
            }
        }
    }

    init {
        seedSampleData()
    }

    private fun seedSampleData() {
        // Seed Green Pass
        passes.add(
            GatePass(
                passId = "GP-1001",
                passType = PassType.GREEN_PASS,
                personId = "E1027",
                allowedSites = listOf("Site 1", "Site 2"),
                validFrom = Date(),
                validUntil = Date(System.currentTimeMillis() + 86400000L * 30),
                approvalStatus = ApprovalStatus.APPROVED,
                reason = "Multi-site Operations Support"
            )
        )

        val now = System.currentTimeMillis()
        val punch1 = PunchEvent("P1", "TW-101", "E1027", "Site 1", "Gate 1", "OUT", Date(now - 600000))
        punches.add(punch1)
        journeys.add(
            MovementJourney(
                id = "M-1027",
                personId = "E1027",
                workforceType = WorkforceType.EMPLOYEE,
                movementType = MovementType.INTER_SITE,
                sourceSite = "Site 1",
                destinationSite = "Site 2",
                outPunchId = punch1.id,
                outTime = punch1.timestamp,
                expectedReturnTime = Date(now + 1800000),
                status = JourneyStatus.COMPLETED
            )
        )

        val punch2 = PunchEvent("P2", "TW-102", "E1142", "Site 1", "Gate 1", "OUT", Date(now - 2400000))
        punches.add(punch2)
        journeys.add(
            MovementJourney(
                id = "M-1142",
                personId = "E1142",
                workforceType = WorkforceType.EMPLOYEE,
                movementType = MovementType.MEAL,
                sourceSite = "Site 1",
                destinationSite = "Site 1",
                outPunchId = punch2.id,
                outTime = punch2.timestamp,
                expectedReturnTime = Date(now - 600000),
                status = JourneyStatus.COMPLETED
            )
        )

        // Seed Sample Visitors
        visitors.add(
            VisitorRecord(
                id = "VIS-1042",
                visitorName = "Rajesh Sharma",
                contactNo = "9876543210",
                company = "Tata Projects",
                hostEmpId = "E1005",
                purpose = "Equipment Inspection",
                badgeNo = "B-18",
                checkinTime = Date(now - 7200000),
                checkoutTime = Date(now - 3600000),
                helmetQty = 1,
                shoesQty = 1,
                vestQty = 1,
                isInside = false
            )
        )

        // Seed Material Pass
        materialPasses.add(
            MaterialPass(
                passNo = "RGP-1028",
                passType = MaterialPassType.RGP,
                requester = "Amit Verma",
                materialDesc = "Calibration Test Bench",
                quantity = "1 Unit",
                responsiblePerson = "Suresh Kumar",
                vehicleNo = "JH-01-AB-1234",
                outTime = Date(now - 86400000L * 2),
                expectedReturn = Date(now + 86400000L * 5),
                returnStatus = MaterialReturnStatus.FULL_RETURN
            )
        )
    }

    @Synchronized
    fun getSummary(): ControlTowerSummary {
        val inTransit = journeys.count { it.status == JourneyStatus.IN_TRANSIT }
        val warnings = journeys.count { it.status == JourneyStatus.WARNING }
        val exceptions = journeys.count { it.status == JourneyStatus.EXCEPTION }
        val openRgp = materialPasses.count { it.returnStatus == MaterialReturnStatus.OPEN || it.returnStatus == MaterialReturnStatus.PARTIAL_RETURN }
        val overdueRgp = materialPasses.count { it.returnStatus == MaterialReturnStatus.OVERDUE }
        val activeVisitorsInside = visitors.count { it.isInside }
        val activeOutsideMovements = journeys.count { it.status != JourneyStatus.COMPLETED && it.movementType in listOf(MovementType.MEAL, MovementType.OFFICIAL, MovementType.PERSONAL, MovementType.EMERGENCY) }

        return ControlTowerSummary(
            site1Confirmed = 1245,
            site2Confirmed = 684,
            betweenSites = inTransit,
            outsidePremises = activeOutsideMovements + activeVisitorsInside,
            warnings = warnings,
            exceptions = exceptions,
            openRgp = openRgp,
            overdueRgp = overdueRgp,
            timewatchHealthy = true
        )
    }

    @Synchronized
    fun getJourneys(): List<MovementJourney> = journeys.toList()

    private val recentPunchTimes = mutableMapOf<String, Long>()

    @Synchronized
    fun recordPunch(personId: String, movementType: MovementType, sourceSite: String, destSite: String?): MovementJourney {
        val now = Date()
        val nowMs = now.time

        // Memory cleanup: Evict deduplication entries older than 1 hour
        recentPunchTimes.entries.removeIf { (nowMs - it.value) > 3600000L }

        // Optimization: 10-Second Tap Deduplication
        val lastTime = recentPunchTimes[personId]
        if (lastTime != null && (nowMs - lastTime) < 10000) {
            val existing = journeys.find { it.personId == personId && it.status == JourneyStatus.IN_TRANSIT }
            if (existing != null) return existing
        }
        recentPunchTimes[personId] = nowMs

        // Optimization: Auto-Journey Reconciliation Engine
        val openJourney = journeys.find { it.personId.equals(personId, ignoreCase = true) && it.status == JourneyStatus.IN_TRANSIT }
        if (openJourney != null) {
            openJourney.status = JourneyStatus.COMPLETED
            openJourney.inTime = now
            openJourney.inPunchId = "P-IN-" + UUID.randomUUID().toString().take(6)
            return openJourney
        }

        val eventId = "TW-" + System.currentTimeMillis().toString().takeLast(6)
        val punchId = "P-" + UUID.randomUUID().toString().take(6)
        val punch = PunchEvent(
            id = punchId,
            eventId = eventId,
            personId = personId,
            siteId = sourceSite,
            gateId = "Gate 1",
            direction = "OUT",
            timestamp = now
        )
        punches.add(punch)

        val journey = MovementJourney(
            id = "M-" + UUID.randomUUID().toString().take(6),
            personId = personId,
            workforceType = WorkforceType.EMPLOYEE,
            movementType = movementType,
            sourceSite = sourceSite,
            destinationSite = destSite,
            outPunchId = punch.id,
            outTime = now,
            expectedReturnTime = Date(now.time + 3600000),
            status = JourneyStatus.IN_TRANSIT
        )
        journeys.add(0, journey)
        trimList(punches)
        trimList(journeys)

        val entity = OfflinePunchEntity(
            eventId = eventId,
            personId = personId,
            siteId = sourceSite,
            gateId = "Gate 1",
            direction = "OUT",
            timestampMs = now.time,
            isSynced = false
        )

        val movementName = when (movementType) {
            MovementType.INTER_SITE -> "Inter-site"
            MovementType.MEAL -> "Meal break"
            MovementType.OFFICIAL -> "Official"
            MovementType.PERSONAL -> "Personal"
            MovementType.EMERGENCY -> "Emergency"
            else -> "Inter-site"
        }
        val targetDest = destSite ?: if (movementType == MovementType.INTER_SITE) "Site 2" else "Outside"

        // Store in Room DB for offline persistence & async sync using managed scope
        if (appDatabase != null) {
            appDatabase?.let { db ->
                repositoryScope.launch {
                    val id = db.punchDao().insertPunch(entity)
                    trySendPunchToNetwork(id, entity, movementName, targetDest)
                }
            }
        } else {
            earlyOfflinePunches.add(entity)
            repositoryScope.launch {
                trySendPunchToNetwork(-1L, entity, movementName, targetDest)
            }
        }

        return journey
    }

    private suspend fun trySendPunchToNetwork(
        dbId: Long,
        punch: OfflinePunchEntity,
        movementTypeStr: String = "Inter-site",
        destSiteStr: String? = "Site 2"
    ) {
        try {
            val isoFormat = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
                timeZone = TimeZone.getTimeZone("UTC")
            }
            val timestampIso = isoFormat.format(Date(punch.timestampMs))

            val response = ApiClient.service.ingestPunch(
                PunchRequest(
                    personId = punch.personId,
                    movementType = movementTypeStr,
                    sourceSite = punch.siteId,
                    destSite = destSiteStr ?: "Site 2",
                    eventId = punch.eventId,
                    siteId = punch.siteId,
                    gateId = punch.gateId,
                    direction = punch.direction,
                    timestamp = timestampIso
                )
            )
            if (response.isSuccessful || response.code() in 400..499) {
                appDatabase?.punchDao()?.markAsSynced(dbId)
            }
        } catch (e: Exception) {
            Log.w("GateRepository", "Network punch ingestion deferred (offline resilience): ${e.message}")
        }
    }

    fun syncPendingOfflinePunches() {
        appDatabase?.let { db ->
            repositoryScope.launch {
                val unsynced = db.punchDao().getUnsyncedPunches()
                for (p in unsynced) {
                    trySendPunchToNetwork(p.id, p)
                }
            }
        }
    }

    fun checkSyncStatus(onResult: (pendingCount: Int) -> Unit) {
        appDatabase?.let { db ->
            repositoryScope.launch {
                try {
                    val count = db.punchDao().getPendingSyncCount()
                    kotlinx.coroutines.withContext(Dispatchers.Main) {
                        onResult(count)
                    }
                } catch (e: Exception) {
                    Log.e("GateRepository", "Failed to check sync status", e)
                }
            }
        }
    }

    @Synchronized
    fun createGatePass(passType: PassType, personId: String, sites: List<String>, reason: String, initialStatus: ApprovalStatus = ApprovalStatus.PENDING): GatePass {
        val pass = GatePass(
            passId = "GP-" + (1000 + passes.size + 1),
            passType = passType,
            personId = personId,
            allowedSites = sites,
            validFrom = Date(),
            validUntil = Date(System.currentTimeMillis() + 86400000L),
            approvalStatus = initialStatus,
            reason = reason
        )
        passes.add(0, pass)
        trimList(passes)
        repositoryScope.launch {
            try {
                ApiClient.service.createGatePass(pass)
            } catch (e: Exception) {
                Log.w("GateRepository", "Gate pass network sync deferred: ${e.message}")
            }
        }
        return pass
    }

    @Synchronized
    fun getPasses(): List<GatePass> = passes.toList()

    @Synchronized
    fun addVisitor(
        name: String, contact: String, company: String, host: String, purpose: String, badge: String,
        helmet: Int, shoes: Int, vest: Int
    ): VisitorRecord {
        val visitor = VisitorRecord(
            id = "VIS-" + (1050 + visitors.size),
            visitorName = name,
            contactNo = contact,
            company = company,
            hostEmpId = host,
            purpose = purpose,
            badgeNo = badge,
            checkinTime = Date(),
            helmetQty = helmet,
            shoesQty = shoes,
            vestQty = vest,
            isInside = true
        )
        visitors.add(0, visitor)
        trimList(visitors)
        repositoryScope.launch {
            try {
                ApiClient.service.checkinVisitor(visitor)
            } catch (e: Exception) {
                Log.w("GateRepository", "Visitor checkin network sync deferred: ${e.message}")
            }
        }
        return visitor
    }

    @Synchronized
    fun getVisitors(): List<VisitorRecord> = visitors.toList()

    private val watchlistContacts = java.util.Collections.synchronizedSet(mutableSetOf("9988776655", "9112233445"))

    fun addWatchlistContact(contactNo: String) {
        val clean = contactNo.filter { it.isDigit() }.takeLast(10)
        if (clean.isNotEmpty()) {
            watchlistContacts.add(clean)
        }
    }

    @Synchronized
    fun isVisitorBlacklisted(contactNo: String): Boolean {
        val clean = contactNo.filter { it.isDigit() }.takeLast(10)
        return watchlistContacts.contains(clean) || watchlistContacts.contains(contactNo)
    }

    @Synchronized
    fun recordVisitorCheckout(id: String): Boolean {
        val v = visitors.find { it.id == id }
        if (v != null) {
            v.isInside = false
            v.checkoutTime = Date()
            return true
        }
        return false
    }

    @Synchronized
    fun addMaterialPass(
        type: MaterialPassType, requester: String, desc: String, qty: String,
        responsible: String, vehicle: String
    ): MaterialPass {
        val pass = MaterialPass(
            passNo = (if (type == MaterialPassType.RGP) "RGP-" else "NRGP-") + (1030 + materialPasses.size),
            passType = type,
            requester = requester,
            materialDesc = desc,
            quantity = qty,
            responsiblePerson = responsible,
            vehicleNo = vehicle,
            outTime = Date(),
            expectedReturn = if (type == MaterialPassType.RGP) Date(System.currentTimeMillis() + 86400000L * 7) else null,
            returnStatus = MaterialReturnStatus.OPEN
        )
        materialPasses.add(0, pass)
        trimList(materialPasses)
        repositoryScope.launch {
            try {
                ApiClient.service.createMaterialPass(pass)
            } catch (e: Exception) {
                Log.w("GateRepository", "Material pass network sync deferred: ${e.message}")
            }
        }
        return pass
    }

    @Synchronized
    fun getMaterialPasses(): List<MaterialPass> = materialPasses.toList()

    @Synchronized
    fun recordMaterialReturn(passNo: String): Boolean {
        val mp = materialPasses.find { it.passNo == passNo }
        if (mp != null) {
            mp.returnStatus = MaterialReturnStatus.FULL_RETURN
            return true
        }
        return false
    }

    @Synchronized
    fun recordSafetyCheck(personId: String, status: ClearanceStatus, ref: String): SafetyCheck {
        val check = SafetyCheck(
            id = "SC-" + UUID.randomUUID().toString().take(6),
            personId = personId,
            gateId = "Gate 1",
            checkTime = Date(),
            bacValue = 0.0,
            bacMgLevel = 0,
            status = status,
            decisionAction = "Entry Allowed",
            testReference = ref
        )
        safetyChecks.add(0, check)
        trimList(safetyChecks)
        return check
    }

    @Synchronized
    fun markJourneyCompleted(personId: String): Boolean {
        val j = journeys.find { it.personId.equals(personId, ignoreCase = true) && it.status == JourneyStatus.IN_TRANSIT }
        if (j != null) {
            j.status = JourneyStatus.COMPLETED
            j.inTime = Date()
            return true
        }
        return false
    }

    @Synchronized
    fun isPersonUnfitForDuty(personId: String): Boolean {
        val check = safetyChecks.find { it.personId.equals(personId, ignoreCase = true) }
        return check != null && (check.status == ClearanceStatus.RESTRICTED || check.decisionAction.contains("Not fit", ignoreCase = true) || check.decisionAction.contains("Deny", ignoreCase = true))
    }

    @Synchronized
    fun getSafetyChecks(): List<SafetyCheck> = safetyChecks.toList()

    @Synchronized
    fun getMusterList(site: String): List<Pair<String, Boolean>> {
        return listOf(
            Pair("E1027 - Rajesh Kumar (IT)", true),
            Pair("E1142 - Anil Singh (Operations)", false),
            Pair("E1298 - Vikash Sharma (Maintenance)", true),
            Pair("CTR-2189 - Ramesh Prasad (Contractor)", false),
            Pair("VIS-1042 - Rajesh Sharma (Visitor)", true)
        )
    }
}
