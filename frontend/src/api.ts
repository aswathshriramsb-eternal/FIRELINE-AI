import type {
  BatchCompareResponse,
  CellDetail,
  CompareResponse,
  DistrictOverviewData,
  HindcastCompareResponse,
  LocalBuildingsResponse,
  PredictionCellExplain,
  PredictionEvaluationReport,
  PredictionPayload,
  SavedRun,
  SimulationState,
  WeatherOverrides,
} from './types'

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '')

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const targetUrl = url.startsWith('/') ? `${API_BASE}${url}` : url
  const res = await fetch(targetUrl, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`API ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  getState: (includeStatic = true) =>
    request<SimulationState>(`/api/state?include_static=${includeStatic}`),

  switchDataset: (datasetId: 'nilgiris' | 'synthetic') =>
    request<SimulationState>('/api/dataset', {
      method: 'POST',
      body: JSON.stringify({ dataset_id: datasetId }),
    }),

  getCell: (y: number, x: number) =>
    request<CellDetail>(`/api/cell?y=${y}&x=${x}`),

  step: (steps = 1) =>
    request<SimulationState>('/api/step', {
      method: 'POST',
      body: JSON.stringify({ steps }),
    }),

  reset: (params: {
    seed?: number
    scenario_id?: string
    strategy?: string
    mode?: string
    ignitions?: [number, number][]
    overrides?: WeatherOverrides
    auto_ignite?: boolean
  }) =>
    request<SimulationState>('/api/reset', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  ignite: (y: number, x: number) =>
    request<SimulationState>('/api/ignite', {
      method: 'POST',
      body: JSON.stringify({ y, x }),
    }),

  updateConfig: (params: {
    strategy?: string
    mode?: string
    overrides?: WeatherOverrides
  }) =>
    request<SimulationState>('/api/config', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  saveSnapshot: (label: string) =>
    request<{ snapshot: SavedRun; saved_runs: SavedRun[] }>('/api/snapshot', {
      method: 'POST',
      body: JSON.stringify({ label }),
    }),

  clearSnapshots: () =>
    request<{ saved_runs: SavedRun[] }>('/api/snapshots', { method: 'DELETE' }),

  compareSingle: (params: {
    scenario_id: string
    seed: number
    ignitions?: [number, number][]
    overrides?: WeatherOverrides
  }) =>
    request<CompareResponse>('/api/compare', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  compareBatch: (params: { scenario_id: string; num_seeds: number }) =>
    request<BatchCompareResponse>('/api/compare/batch', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  // --- Stage 3: Predictive AI & Wildfire Risk Intelligence ---
  getPredictions: (horizon = 12, rollouts = 6) =>
    request<PredictionPayload>(`/api/predict?horizon=${horizon}&rollouts=${rollouts}`),

  getPredictionCell: (y: number, x: number, horizon = 12) =>
    request<PredictionCellExplain>(`/api/predict/cell?y=${y}&x=${x}&horizon=${horizon}`),

  getPredictionEval: (scenarioId = 'nominal') =>
    request<PredictionEvaluationReport>(`/api/predict/evaluate?scenario_id=${scenarioId}`),

  compareForecastVsActual: (horizon = 12, rollouts = 8) =>
    request<HindcastCompareResponse>(
      `/api/predict/compare?horizon=${horizon}&rollouts=${rollouts}`,
      { method: 'POST' },
    ),

  // --- Step 5: Multi-Scale Nilgiris Explorer ---
  getDistrictOverview: () => request<DistrictOverviewData>('/api/district/overview'),

  getDemoScenario: () =>
    request<{
      scenario_id: string
      title: string
      simulation: { seed: number; base_scenario_id: string; ignitions: [number, number][] }
      weather_overrides: WeatherOverrides
    }>('/api/demo/scenario'),

  getLocalFeatures: (lat: number, lon: number, radiusM = 3600) =>
    request<LocalBuildingsResponse>(
      `/api/district/local?lat=${lat}&lon=${lon}&radius_m=${radiusM}`,
    ),

  selectSimulationArea: (centerLat: number, centerLon: number) =>
    request<SimulationState>('/api/district/select-area', {
      method: 'POST',
      body: JSON.stringify({ center_lat: centerLat, center_lon: centerLon }),
    }),

  // --- Models 01-12 & System Health ---
  getHealth: () => request<{ status: string; dataset_id?: string; step?: number }>('/api/health'),
  getModelsStatus: () =>
    request<{
      generated_at_utc: string
      total_models: number
      technically_ready_count: number
      real_world_validated_count: number
      models: Array<{
        num: string
        name: string
        category: string
        endpoint: string
        implementation_status: string
        training_status: string
        artefact_status: string
        inference_status: string
        validation_status: string
        technical_ready: boolean
        real_world_validated: boolean
        model_version: string
        inputs: string
        known_limitations: string[]
        last_successful_test: string | null
      }>
    }>('/api/models/status'),
  getModel01Predict: () => request<Record<string, unknown>>('/api/model01/predict'),
  getModel02Forecast: (horizonMin = 30, rollouts = 6) =>
    request<Record<string, unknown>>(`/api/model02/forecast?horizon_min=${horizonMin}&rollouts=${rollouts}`),
  getModel05Recommend: (horizonSteps = 8) =>
    request<Record<string, unknown>>(`/api/model05/recommend?horizon_steps=${horizonSteps}`),
  getSatelliteStatus: () => request<Record<string, unknown>>('/api/intelligence/satellite'),
  getModelEvaluation: (modelNum: string) =>
    request<Record<string, unknown>>(`/api/model${modelNum}/evaluation`),
  getModel03Behaviour: () => request<Record<string, unknown>>('/api/model03/behaviour'),
  getModel04Impact: () => request<Record<string, unknown>>('/api/model04/impact'),
  getModel06Fuel: () => request<Record<string, unknown>>('/api/model06/fuel-condition'),
  getSentinel2Status: () => request<Record<string, unknown>>('/api/model06/sentinel2/status'),
  syncModel06Sentinel2: (lookbackDays = 45) =>
    request<Record<string, unknown>>(`/api/model06/sync-sentinel2?lookback_days=${lookbackDays}`, {
      method: 'POST',
    }),
  getModel07Smoke: () => request<Record<string, unknown>>('/api/model07/smoke?horizon_min=30'),
  getModel08Incidents: () => request<{ incidents: Array<Record<string, unknown>>; raw_detection_count: number; local_firms_csv_present: boolean }>('/api/model08/incidents'),
  ingestModel08Hotspot: (body: Record<string, unknown>) =>
    request<Record<string, unknown>>('/api/model08/ingest', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  verifyModel08Incident: (incidentId: string, status: string) =>
    request<Record<string, unknown>>(`/api/model08/incidents/${encodeURIComponent(incidentId)}/verify`, {
      method: 'POST',
      body: JSON.stringify({ status }),
    }),
  syncModel08Firms: (days = 5) =>
    request<Record<string, unknown>>(`/api/model08/sync-firms?days=${days}`, {
      method: 'POST',
    }),
  getRealtimeStatus: () => request<Record<string, unknown>>('/api/realtime/status'),
  syncRealtimeData: () => request<Record<string, unknown>>('/api/realtime/sync', { method: 'POST' }),
  getModel09Routes: () => request<Record<string, unknown>>('/api/model09/routes'),
  getModel11Explain: (y = 32, x = 32) => request<Record<string, unknown>>(`/api/model11/explain?y=${y}&x=${x}`),
  getModel12Postfire: () => request<Record<string, unknown>>('/api/model12/postfire'),
  emitAlertPreview: (body: { severity: string; location_name: string; message: string }) =>
    request<Record<string, unknown>>('/api/alert/emit', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  // --- Dual Emergency Notification & Community Alert System (via 8005 -> 8010 bridge) ---
  getNotificationsStatus: () => request<Record<string, unknown>>('/api/notifications/status'),
  dispatchSimulationIncident: (body: {
    event_type?: string
    location_name?: string
    custom_message?: string
    dispatch_operations?: boolean
    create_community_proposal?: boolean
    is_ml_prediction_only?: boolean
  }) =>
    request<Record<string, unknown>>('/api/notifications/dispatch-simulation', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getAlertHubHealth: () => request<Record<string, unknown>>('/api/alert-hub/health'),
  getHubIncidents: () => request<Array<Record<string, unknown>>>('/api/alert-hub/api/incidents'),
  getOperationsAlerts: () => request<Array<Record<string, unknown>>>('/api/alert-hub/api/operations/alerts'),
  acknowledgeHubAlert: (alertId: string, actorId = 'control-room-web', actorRole = 'CONTROL_ROOM_OPERATOR') =>
    request<Record<string, unknown>>(`/api/alert-hub/api/alerts/${encodeURIComponent(alertId)}/acknowledge`, {
      method: 'POST',
      body: JSON.stringify({ actor_id: actorId, actor_role: actorRole }),
    }),
  getCommunityLocalities: () =>
    request<{ count: number; source: string; localities: Array<{ name: string; kind: string; lat: number; lon: number }> }>(
      '/api/alert-hub/api/community/localities',
    ),
  getCommunitySubscriptions: () => request<Array<Record<string, unknown>>>('/api/alert-hub/api/community/subscriptions'),
  createCommunitySubscription: (body: {
    subscriber_label: string
    locality_name: string
    latitude: number
    longitude: number
    radius_km: number
    language_pref: 'en' | 'ta' | 'both'
    location_consent_granted: boolean
    delivery_channel: 'FCM' | 'WEBSOCKET' | 'BROWSER'
  }) =>
    request<Record<string, unknown>>('/api/alert-hub/api/community/subscriptions', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getCommunityAlerts: () => request<Array<Record<string, unknown>>>('/api/alert-hub/api/community/alerts'),
  createCommunityProposal: (body: {
    incident_id: string
    severity: string
    message_en: string
    message_ta?: string
    proposed_by: string
    simulation_mode: boolean
  }) =>
    request<Record<string, unknown>>('/api/alert-hub/api/community/proposals', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  approveCommunityAlert: (alertId: string, body: { approver_id: string; approver_role: string; approval_note: string }) =>
    request<Record<string, unknown>>(`/api/alert-hub/api/community/alerts/${encodeURIComponent(alertId)}/approve`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  rejectCommunityAlert: (alertId: string, body: { approver_id: string; approver_role: string; approval_note: string }) =>
    request<Record<string, unknown>>(`/api/alert-hub/api/community/alerts/${encodeURIComponent(alertId)}/reject`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  processDualRetryQueue: () =>
    request<Record<string, number>>('/api/alert-hub/api/retry/process', { method: 'POST' }),
  getDeliveryRecords: () => request<Array<Record<string, unknown>>>('/api/alert-hub/api/deliveries'),
  getAuditLogs: () => request<Array<Record<string, unknown>>>('/api/alert-hub/api/audit-logs'),
}
