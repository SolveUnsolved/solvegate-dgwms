package com.solveunsolved.dgwms.model

import java.util.Date

enum class WorkforceType { EMPLOYEE, CONTRACTOR, VISITOR }
enum class MovementType { INTER_SITE, OFFICIAL, MEAL, PERSONAL, EMERGENCY, UNCLASSIFIED }
enum class JourneyStatus { IN_TRANSIT, COMPLETED, WARNING, EXCEPTION }
enum class PassType { GREEN_PASS, GATE_PASS, MISSING_ID }
enum class ApprovalStatus { PENDING, APPROVED, REJECTED, EXPIRED }
enum class MaterialPassType { RGP, NRGP }
enum class MaterialReturnStatus { OPEN, PARTIAL_RETURN, FULL_RETURN, OVERDUE }
enum class ClearanceStatus { PENDING, SATISFIED, REVIEW_REQUIRED, RESTRICTED }

data class PunchEvent(
    val id: String,
    val eventId: String,
    val personId: String,
    val siteId: String,
    val gateId: String,
    val direction: String, // "IN" or "OUT"
    val timestamp: Date,
    val credentialType: String = "FACE"
)

data class MovementJourney(
    val id: String,
    val personId: String,
    val workforceType: WorkforceType,
    val movementType: MovementType,
    val sourceSite: String,
    val destinationSite: String?,
    val outPunchId: String,
    var inPunchId: String? = null,
    val outTime: Date,
    var inTime: Date? = null,
    val expectedReturnTime: Date?,
    var status: JourneyStatus = JourneyStatus.IN_TRANSIT,
    val passId: String? = null
)

data class GatePass(
    val passId: String,
    val passType: PassType,
    val personId: String,
    val allowedSites: List<String>,
    val validFrom: Date,
    val validUntil: Date,
    var approvalStatus: ApprovalStatus = ApprovalStatus.APPROVED,
    val reason: String
)

data class VisitorRecord(
    val id: String,
    val visitorName: String,
    val contactNo: String,
    val address: String = "",
    val company: String,
    val hostEmpId: String,
    val purpose: String,
    val vehicleNo: String = "",
    val badgeNo: String = "",
    val checkinTime: Date? = Date(),
    var checkoutTime: Date? = null,
    val helmetQty: Int = 0,
    val shoesQty: Int = 0,
    val vestQty: Int = 0,
    val ppe: String? = "",
    var isInside: Boolean = true,
    var remarks: String = ""
)

data class MaterialPass(
    val passNo: String,
    val passType: MaterialPassType,
    val requester: String,
    val materialDesc: String,
    val quantity: String,
    val responsiblePerson: String,
    val vehicleNo: String,
    val outTime: Date,
    val expectedReturn: Date?,
    var returnStatus: MaterialReturnStatus = MaterialReturnStatus.OPEN
)

data class SafetyCheck(
    val id: String,
    val personId: String,
    val gateId: String,
    val checkTime: Date,
    val bacValue: Double = 0.0,
    val bacMgLevel: Int = 0, // e.g. 0-10, 11-19, 20-49, 50-99, >=100 mg/100ml
    var status: ClearanceStatus,
    val decisionAction: String, // e.g. "Fit for Duty", "Retest after 30-60 min", "Not Fit - Deny Entry", "Disciplinary Action"
    val testReference: String
)

data class RemoteMovementItem(
    val id: String,
    val name: String? = null,
    val status: String? = null
)

data class ControlTowerSummary(
    val site1Confirmed: Int,
    val site2Confirmed: Int,
    val betweenSites: Int,
    val outsidePremises: Int,
    val warnings: Int,
    val exceptions: Int,
    val openRgp: Int,
    val overdueRgp: Int,
    val timewatchHealthy: Boolean,
    val movements: List<RemoteMovementItem>? = null
)
