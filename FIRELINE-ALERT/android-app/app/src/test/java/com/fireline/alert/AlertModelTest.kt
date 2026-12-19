package com.fireline.alert

import com.fireline.alert.data.model.AlertDto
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
        assertTrue(entity.simulationMode)
    }
}
