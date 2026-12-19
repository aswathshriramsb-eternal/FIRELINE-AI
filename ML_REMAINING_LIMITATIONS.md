# FIRELINE AI — Remaining ML Limitations (`ML_REMAINING_LIMITATIONS.md`)

1. **Absence of Genuine Historical Nilgiris Fire Labels:** Model 01 `.joblib` is trained on synthetic demonstration ignitions (`data/clean/grid.npz` & `history.csv`). Until a NASA FIRMS `MAP_KEY` archive of historical Nilgiris fires is imported, `real_world_validated` remains `false`.
2. **Absence of Real Observed Multi-Event Fire Perimeters:** Model 02 hybrid ML was evaluated against independent `wind_shift` simulation trajectories rather than satellite-observed Nilgiris fire scar progressions; CNN/ConvLSTM architectures are omitted as unjustified without PyTorch and historical perimeter sequences.
3. **Vegetation & Fuel Moisture Proxies:** Model 06 uses ESA WorldCover and VPD/RH proxies; live Sentinel-2 NDVI/NDMI and field gravimetric dead-fuel moisture measurements are unavailable offline.
4. **Atmospheric & AQI Limitations (Model 07):** Smoke estimates lack vertical boundary-layer soundings and CPCB ground sensor calibration.
5. **Straight-Line Agent Routing (Model 05):** Resource assignments compute grid/Euclidean distances rather than constrained road travel times.
6. **Android APK Build Blocked on Host (Model 10):** `FIRELINE-ALERT` backend passes pytest (`2/2`), but APK compilation requires an environment with Android SDK 35.
