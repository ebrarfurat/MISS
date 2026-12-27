const API_BASE = '/api'

// Backend ile yapılan HTTP isteklerini merkezi olarak yönetir.
async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,

    headers: {
      Accept: 'application/json',

      ...(options.body
        ? { 'Content-Type': 'application/json' }
        : {}),

      ...options.headers
    }
  })

  const text = await response.text()

  let data = null

  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = text
    }
  }

  // Backend tarafından döndürülen hataları işler.
  if (!response.ok) {
    const validationErrors = data?.errors
      ? Object.values(data.errors).flat().join(' ')
      : null

    const message =
      validationErrors ||
      data?.error ||
      data?.detail ||
      data?.message ||
      data?.title ||
      `İşlem başarısız oldu (${response.status}).`

    throw new Error(message)
  }

  return data
}

// Ürün yönetimi
export const medicineApi = {
  getAll: () =>
    request('/medicines'),

  getById: id =>
    request(`/medicines/${id}`),

  create: data =>
    request('/medicines', {
      method: 'POST',
      body: JSON.stringify(data)
    }),

  update: (id, data) =>
    request(`/medicines/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data)
    }),

  remove: id =>
    request(`/medicines/${id}`, {
      method: 'DELETE'
    })
}

// Stok ve lot yönetimi
export const inventoryApi = {
  getLots: (medicineId, scenarioId = 'S1') =>
    request(
      `/medicines/${medicineId}/lots?scenarioId=${encodeURIComponent(scenarioId)}`
    ),

  create: (medicineId, data) =>
    request(`/medicines/${medicineId}/lots`, {
      method: 'POST',
      body: JSON.stringify(data)
    }),

  update: (medicineId, lotId, data) =>
    request(`/medicines/${medicineId}/lots/${lotId}`, {
      method: 'PUT',
      body: JSON.stringify(data)
    }),

  remove: (medicineId, lotId) =>
    request(`/medicines/${medicineId}/lots/${lotId}`, {
      method: 'DELETE'
    })
}

// Planlama koşulları
export const scenarioApi = {
  getAll: () =>
    request('/scenarios'),

  getById: id =>
    request(`/scenarios/${id}`)
}

// Talep tahmini ve stok planlaması
export const analysisApi = {
  health: () =>
    request('/analysis/health'),

  run: data =>
    request('/analysis/run', {
      method: 'POST',
      body: JSON.stringify(data)
    }),

  getHistory: () =>
    request('/analysis/history'),

  getReport: id =>
    request(`/analysis/history/${id}`)
}

// Model ve politika performans sonuçları
export const researchApi = {
  getForecastMetrics: () =>
    request('/research/forecast-metrics'),

  getModelComparison: () =>
    request('/research/model-comparison'),

  getPolicyComparison: () =>
    request('/research/policy-comparison'),

  getRelativeComparison: () =>
    request('/research/policy-relative-comparison'),

  getHypotheses: () =>
    request('/research/hypotheses'),

  getSummary: () =>
    request('/research/summary')
}

// Sayısal değerleri Türkçe biçimde gösterir.
export function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || value === '') {
    return '—'
  }

  const number = Number(value)

  if (!Number.isFinite(number)) {
    return '—'
  }

  return new Intl.NumberFormat('tr-TR', {
    maximumFractionDigits: digits
  }).format(number)
}

// Tarihleri kullanıcıya okunabilir biçimde gösterir.
export function formatDate(value) {
  if (!value) {
    return '—'
  }

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) {
    return '—'
  }

  return date.toLocaleDateString('tr-TR')
}

// Teknik senaryo kodlarını kullanıcı diline dönüştürür.
export function scenarioLabel(scenarioId) {
  const labels = {
    S1: 'Normal koşullar',
    S2: 'Yüksek talep',
    S3: 'Tedarik gecikmesi',
    S4: 'Kısa raf ömrü'
  }

  return labels[scenarioId] || scenarioId
}

// Stok politikalarının kullanıcıya gösterilecek isimleri.
export function policyLabel(policy) {
  const labels = {
    'Simple Reorder': 'Standart politika',
    'Final Weekly MIP': 'Optimize edilmiş politika'
  }

  return labels[policy] || policy
}