# FIRELINE AI — Performance Report

- **Build & Bundle Split:** `tsc -b && vite build` completed in `18.43s` with lazy-loaded route chunks (`DistrictExplorer3D` `18.57 kB`, `CompareView` `12.89 kB`, `AIPredictionsView` `11.10 kB`, `AnalyticsPanel` `9.15 kB`, `SystemHealthView` `7.99 kB`, `IncidentsView` `7.59 kB`, `DataSourcesView` `7.27 kB`) and main app chunk `112.38 kB` (`31.34 kB` gzip).
- **Runtime Optimisation:** Fixed redundant re-fetching in `IncidentsView.tsx` when selecting incident rows; 3D scenes use instanced vegetation and lazy-loaded `DistrictExplorer3D`.
- **Known Bundle Note:** `vendor-plotly-Ysa_1_EY.js` (`4,842.90 kB` minified / `1,468.65 kB` gzip) triggers Vite's >2.5 MB chunk size notice because `plotly.js-dist-min` is bundled offline with zero CDN dependency.
- **Classification:** **PASS**.
