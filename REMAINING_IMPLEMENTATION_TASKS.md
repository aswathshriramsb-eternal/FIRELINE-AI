# FIRELINE AI — Remaining Implementation Tasks (`REMAINING_IMPLEMENTATION_TASKS.md`)

1. **Android Build & Physical Device Test (`FIRELINE-ALERT/android-app/`):**
   - Open `FIRELINE-ALERT/android-app/` in Android Studio with SDK 35 on an Android build host, run `.\gradlew.bat assembleDebug`, install on phone/emulator, and test live `POST_NOTIFICATIONS` delivery from port `8010`.
2. **Optional Real Historical Satellite Calibration (Post-Hackathon):**
   - Supply a free NASA FIRMS `MAP_KEY` CSV and CDSE Sentinel-2 scene archive to retrain Model 01 on genuine Nilgiris historical detections and validate Model 02/06/12 against observed fire scars.
3. **Optional Road-Constrained Vehicle Routing (`Model 05` Enhancement):**
   - Connect unit travel distances in `Model 05` directly to the OSM road graph already loaded by `Model 09` (`district_loader.py`).
