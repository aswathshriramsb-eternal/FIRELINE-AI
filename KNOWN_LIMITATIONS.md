# FIRELINE AI — Known Limitations (`KNOWN_LIMITATIONS.md`)

1. **Historical Fire Ignition Labels (Model 01):** Training uses synthetic `history.csv` labels because real Nilgiris wildfire ignition archives require an optional NASA FIRMS `MAP_KEY`. Real-world accuracy is explicitly unverified (`real_world_validated: false`).
2. **Real Perimeter & Multi-Year Satellite Series (Models 02 & 12):** Model 02 trajectory validation uses held-out `wind_shift` simulation rollouts; Model 12 `dNBR` lacks multi-year pre/post Sentinel-2 imagery.
3. **Fuel Moisture & Atmospheric Inputs (Models 06 & 07):** Model 06 VPD/RH proxies do not directly measure live gravimetric dead-fuel moisture; Model 07 Gaussian plume lacks PBLH soundings and CPCB ground AQI sensors.
4. **Discrete Cellular Ceiling (Simulation Engine):** The `100 m / 10 min` grid enforces a `10.0 m/min` cardinal spread ceiling and straight-line Euclidean agent travel (`Model 05`).
5. **Planning-Only Disclaimers:** Models 05, 07, 09, and 10 (`[DEMO / SIMULATION]`) are simulation/decision-support prototypes, not emergency dispatch or public evacuation directives.
6. **Open-Meteo Licence:** Free `$0` for non-commercial/hackathon use; commercial deployment requires self-hosting Open-Meteo (AGPLv3) or a public-domain weather feed.
