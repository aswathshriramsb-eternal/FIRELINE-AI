package com.fireline.alert.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

val NavyBg = Color(0xFF0E1114)       // Deep forest charcoal
val NavySurface = Color(0xFF15191D)
val NavyCard = Color(0xFF1B2026)
val NavyBorder = Color(0xFF272F38)
val ForestAccent = Color(0xFF2E6F40) // Forest green primary accent
val EmergencyOrange = Color(0xFFF97316)
val EmergencyRed = Color(0xFFEF4444)
val SafeGreen = Color(0xFF22C55E)
val ModerateAmber = Color(0xFFEAB308)
val TextPrimary = Color(0xFFE6E2D8)
val TextMuted = Color(0xFF939EA9)

private val FirelineColorScheme = darkColorScheme(
    primary = SafeGreen,
    onPrimary = Color.Black,
    secondary = EmergencyOrange,
    onSecondary = Color.Black,
    background = NavyBg,
    onBackground = TextPrimary,
    surface = NavySurface,
    onSurface = TextPrimary,
    surfaceVariant = NavyCard,
    onSurfaceVariant = TextMuted,
    outline = NavyBorder,
    error = EmergencyRed
)

private val FirelineTypography = Typography(
    headlineSmall = TextStyle(fontWeight = FontWeight.Bold, fontSize = 21.sp, color = TextPrimary),
    titleMedium = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 15.sp, color = TextPrimary),
    bodyMedium = TextStyle(fontSize = 14.sp, color = TextPrimary),
    labelMedium = TextStyle(fontWeight = FontWeight.Medium, fontSize = 12.sp, color = TextMuted)
)

@Composable
fun FirelineAlertTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = FirelineColorScheme,
        typography = FirelineTypography,
        content = content
    )
}

fun severityColor(severity: String): Color = when (severity.uppercase()) {
    "CRITICAL" -> EmergencyRed
    "HIGH" -> EmergencyOrange
    "MODERATE", "MEDIUM" -> ModerateAmber
    else -> SafeGreen
}
