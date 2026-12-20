package com.fireline.alert

import com.fireline.alert.data.model.AlertDto
import com.fireline.alert.data.model.CommunityAlertDto
import com.fireline.alert.data.model.OperationsAlertDto
import com.fireline.alert.data.model.toEntity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AlertModelTest {
    @Test
    fun dtoMapsToNormalizedEntity() {
        val dto = AlertDto(
            alertId = "ALT-001",
            incidentId = "INC-001",
            source = "DEMO_SIMULATION",
            simulationMode = true,
            severity = "critical",
            locationName = "Coonoor Ridge",
            latitude = 11.353,
            longitude = 76.7959,
            affectedZone = "Sector B",
            message = "[DEMO SIMULATION] Test alert",
            detectedAt = "2026-12-19T14:00:00Z",
            status = "active"
        )
        val entity = dto.toEntity()
        assertEquals("CRITICAL", entity.severity)
        assertEquals("ACTIVE", entity.status)
        assertEquals("OPERATIONS", entity.channel)
        assertTrue(entity.simulationMode)
    }

    @Test
    fun operationsAndCommunityDtosKeepChannelsDistinct() {
        val ops = OperationsAlertDto(
            alertId = "OPS-1",
            incidentId = "INC-10",
            severity = "high",
            timestamp = "2026-12-20T01:00:00Z",
            locationName = "Doddabetta",
            latitude = 11.4009,
            longitude = 76.7359,
            affectedZone = "Sector A",
            source = "FIRELINE_AI_SIM",
            simulationMode = true,
            titleEn = "[DEMO / SIMULATION] Ops",
            titleTa = "[மாதிரி] Ops",
            messageEn = "Dispatch team",
            messageTa = "குழுவை அனுப்பவும்",
            status = "active"
        ).toEntity()
        val comm = CommunityAlertDto(
            alertId = "COM-1",
            incidentId = "INC-10",
            state = "dispatched",
            severity = "high",
            locationName = "Doddabetta",
            latitude = 11.4009,
            longitude = 76.7359,
            impactRadiusKm = 2.5,
            source = "FIRELINE_AI_SIM",
            simulationMode = true,
            titleEn = "[DEMO / SIMULATION] Community",
            titleTa = "[மாதிரி] சமூகம்",
            messageEn = "Stay alert",
            messageTa = "எச்சரிக்கையாக இருக்கவும்",
            proposedAt = "2026-12-20T01:01:00Z",
            approvedBy = "duty-officer"
        ).toEntity()

        assertEquals("OPERATIONS", ops.channel)
        assertEquals("COMMUNITY", comm.channel)
        assertEquals("duty-officer", comm.approvedBy)
    }
}
