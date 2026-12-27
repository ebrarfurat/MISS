import { useEffect, useState } from 'react'

import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts'

import {
  analysisApi,
  researchApi,
  formatNumber,
  formatDate,
  scenarioLabel,
  policyLabel
} from './api'

const STANDARD_POLICY = 'Simple Reorder'
const OPTIMIZED_POLICY = 'Final Weekly MIP'

const STANDARD_COLOR = '#94a3b8'
const OPTIMIZED_COLOR = '#0f766e'

// Rapor ekranındaki özet kartları.
function MetricCard({
  label,
  value,
  description,
  className = ''
}) {
  return (
    <div className="metric-card">

      <span className="metric-label">
        {label}
      </span>

      <strong className={`metric-value ${className}`}>
        {value}
      </strong>

      <span className="metric-description">
        {description}
      </span>

    </div>
  )
}

// Rapor durumunu kullanıcı diline dönüştürür.
function StatusBadge({ status }) {
  const statuses = {
    Completed: ['Tamamlandı', 'badge-success'],
    Failed: ['Başarısız', 'badge-danger'],
    Running: ['İşleniyor', 'badge-warning'],
    Pending: ['Bekliyor', 'badge-neutral']
  }

  const [label, className] =
    statuses[status] ||
    [status, 'badge-neutral']

  return (
    <span className={`badge ${className}`}>
      {label}
    </span>
  )
}

// Talep tahmini grafiği.
function ForecastChart({ forecast }) {
  const data = [...forecast]
    .sort((a, b) => a.horizonDay - b.horizonDay)
    .map(item => ({
      day: item.horizonDay,
      date: formatDate(item.date),
      demand: item.predictedDemand
    }))

  if (!data.length) {
    return (
      <div className="empty-state">
        Talep tahmini kaydı bulunamadı.
      </div>
    )
  }

  const totalDemand = data.reduce(
    (sum, item) => sum + Number(item.demand),
    0
  )

  return (
    <section className="panel">

      <h2>Talep Tahmini</h2>

      <p className="panel-description">
        Önümüzdeki {data.length} günlük tahmini
        ürün talebi.
      </p>

      <div
        style={{
          marginBottom: 24,
          fontSize: 14
        }}
      >
        Tahmini toplam talep:{' '}

        <strong>
          {formatNumber(totalDemand)} adet
        </strong>
      </div>

      <ResponsiveContainer width="100%" height={300}>

        <LineChart data={data}>

          <CartesianGrid
            strokeDasharray="3 3"
            stroke="#e2e8f0"
          />

          <XAxis
            dataKey="date"
            fontSize={11}
          />

          <YAxis fontSize={11} />

          <Tooltip
            formatter={value => [
              `${formatNumber(value)} adet`,
              'Tahmini talep'
            ]}
          />

          <Legend />

          <Line
            type="monotone"
            dataKey="demand"
            name="Tahmini talep"
            stroke={OPTIMIZED_COLOR}
            strokeWidth={2.5}
            dot={{ r: 3 }}
            isAnimationActive={false}
          />

        </LineChart>

      </ResponsiveContainer>

    </section>
  )
}

// İki stok politikasının günlük stok hareketleri.
function InventoryChart({ simulation }) {
  const dailyData = new Map()

  simulation.forEach(item => {
    const date = item.date

    if (!dailyData.has(date)) {
      dailyData.set(date, {
        date,
        standard: null,
        optimized: null
      })
    }

    const row = dailyData.get(date)

    if (item.policy === STANDARD_POLICY) {
      row.standard = item.remainingInventory
    }

    if (item.policy === OPTIMIZED_POLICY) {
      row.optimized = item.remainingInventory
    }
  })

  const data = [...dailyData.values()]
    .sort((a, b) =>
      a.date.localeCompare(b.date)
    )
    .map(item => ({
      ...item,
      date: formatDate(item.date)
    }))

  return (
    <section className="panel">

      <h2>Günlük Stok Değişimi</h2>

      <p className="panel-description">
        Standart ve optimize edilmiş stok
        politikalarının gün sonu stok miktarları.
      </p>

      {!data.length ? (
        <div className="empty-state">
          Stok hareketi bulunamadı.
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={320}>

          <LineChart data={data}>

            <CartesianGrid
              strokeDasharray="3 3"
              stroke="#e2e8f0"
            />

            <XAxis
              dataKey="date"
              fontSize={11}
              minTickGap={30}
            />

            <YAxis fontSize={11} />

            <Tooltip
              formatter={value =>
                `${formatNumber(value)} adet`
              }
            />

            <Legend />

            <Line
              type="linear"
              dataKey="standard"
              name="Standart politika"
              stroke={STANDARD_COLOR}
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />

            <Line
              type="linear"
              dataKey="optimized"
              name="Optimize edilmiş politika"
              stroke={OPTIMIZED_COLOR}
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />

          </LineChart>

        </ResponsiveContainer>
      )}

    </section>
  )
}

// Toplam maliyetleri ve maliyet bileşenlerini karşılaştırır.
function CostChart({ standard, optimized }) {
  const components = [
    ['purchaseCost', 'Ürün alımı'],
    ['fixedOrderCost', 'Sipariş'],
    ['holdingCost', 'Stok bulundurma'],
    ['stockoutCost', 'Stok yetersizliği'],
    ['disposalCost', 'İmha'],
    ['minStockShortfallCost', 'Minimum stok açığı'],
    ['expiryLossCost', 'Miat kaybı']
  ]

  const data = components.map(([key, label]) => ({
    name: label,
    standard: standard[key] ?? null,
    optimized: optimized[key] ?? null
  }))

  return (
    <section className="panel">

      <h2>Maliyet Dağılımı</h2>

      <p className="panel-description">
        Stok yönetiminden kaynaklanan maliyet
        bileşenlerinin karşılaştırılması.
      </p>

      <ResponsiveContainer width="100%" height={350}>

        <BarChart
          data={data}
          margin={{ bottom: 45 }}
        >

          <CartesianGrid
            strokeDasharray="3 3"
            stroke="#e2e8f0"
          />

          <XAxis
            dataKey="name"
            fontSize={10}
            angle={-20}
            textAnchor="end"
            interval={0}
            height={65}
          />

          <YAxis
            fontSize={11}
            tickFormatter={value =>
              formatNumber(value, 0)
            }
          />

          <Tooltip
            formatter={value =>
              formatNumber(value)
            }
          />

          <Legend />

          <Bar
            dataKey="standard"
            name="Standart politika"
            fill={STANDARD_COLOR}
            radius={[4, 4, 0, 0]}
            isAnimationActive={false}
          />

          <Bar
            dataKey="optimized"
            name="Optimize edilmiş politika"
            fill={OPTIMIZED_COLOR}
            radius={[4, 4, 0, 0]}
            isAnimationActive={false}
          />

        </BarChart>

      </ResponsiveContainer>

    </section>
  )
}

// Stok politikalarının performans tablosu.
function PolicyComparison({ standard, optimized }) {
  const metrics = [
    ['totalCost', 'Toplam maliyet'],
    ['totalDemand', 'Toplam talep'],
    ['fulfilledDemand', 'Karşılanan talep'],
    ['unmetDemand', 'Karşılanamayan talep'],
    ['serviceLevelPct', 'Talep karşılama oranı', '%'],
    ['expiredQuantity', 'Miat kaybı'],
    ['totalOrderedQuantity', 'Toplam sipariş miktarı'],
    ['totalDeliveredQuantity', 'Teslim alınan miktar'],
    ['stockoutDays', 'Stok yetersizliği yaşanan gün'],
    ['orderDays', 'Sipariş verilen gün'],
    ['finalInventory', 'Dönem sonu stoku'],
    ['finalPendingQuantity', 'Bekleyen sipariş miktarı']
  ]

  function displayValue(value, suffix) {
    if (value == null) return '—'

    return suffix === '%'
      ? `%${formatNumber(value)}`
      : formatNumber(value)
  }

  return (
    <section className="panel">

      <h2>Stok Politikası Karşılaştırması</h2>

      <p className="panel-description">
        İki stok yönetimi yaklaşımının aynı planlama
        dönemindeki hesaplanan performansları.
      </p>

      <div className="table-wrapper">

        <table className="data-table">

          <thead>
            <tr>
              <th>Performans göstergesi</th>
              <th>Standart politika</th>
              <th>Optimize edilmiş politika</th>
            </tr>
          </thead>

          <tbody>
            {metrics.map(([key, label, suffix]) => (
              <tr key={key}>

                <td>
                  <strong>{label}</strong>
                </td>

                <td>
                  {displayValue(
                    standard[key],
                    suffix
                  )}
                </td>

                <td>
                  {displayValue(
                    optimized[key],
                    suffix
                  )}
                </td>

              </tr>
            ))}
          </tbody>

        </table>

      </div>

    </section>
  )
}

// Simülasyonda oluşturulan sipariş kayıtlarını gösterir.
function OrderPlan({ simulation }) {
  const orders = simulation
    .filter(item =>
      Number(item.orderedQuantity) > 0
    )
    .sort((a, b) =>
      a.date.localeCompare(b.date)
    )

  return (
    <section className="panel">

      <h2>Sipariş Planı</h2>

      <p className="panel-description">
        Planlama döneminde iki stok politikası
        tarafından oluşturulan sipariş tarihleri
        ve miktarları.
      </p>

      {!orders.length ? (
        <div className="empty-state">
          Bu dönemde sipariş kaydı oluşturulmadı.
        </div>
      ) : (
        <div className="table-wrapper">

          <table className="data-table">

            <thead>
              <tr>
                <th>Tarih</th>
                <th>Stok politikası</th>
                <th>Sipariş miktarı</th>
              </tr>
            </thead>

            <tbody>
              {orders.map((item, index) => (
                <tr key={`${item.policy}-${item.date}-${index}`}>

                  <td>
                    {formatDate(item.date)}
                  </td>

                  <td>
                    {policyLabel(item.policy)}
                  </td>

                  <td>
                    <strong>
                      {formatNumber(
                        item.orderedQuantity,
                        0
                      )} adet
                    </strong>
                  </td>

                </tr>
              ))}
            </tbody>

          </table>

        </div>
      )}

      <p
        className="muted"
        style={{
          fontSize: 12,
          lineHeight: 1.7,
          marginTop: 15
        }}
      >
        Bu kayıtlar hesaplanan stok simülasyonuna
        aittir. Tedarikçiye gerçek sipariş gönderilmez.
      </p>

    </section>
  )
}

// Teknik detayları ana rapordan ayrı olarak gösterir.
function TechnicalDetails({ report }) {
  const planning = report.planning || []

  return (
    <section className="panel">

      <details>

        <summary
          style={{
            fontSize: 14,
            fontWeight: 600,
            cursor: 'pointer'
          }}
        >
          Teknik planlama detayları
        </summary>

        <div style={{ marginTop: 24 }}>

          <div className="form-grid">

            <div>
              <p className="muted">
                Tahmin modeli
              </p>

              <strong>
                {report.forecastModel || '—'}
              </strong>
            </div>

            <div>
              <p className="muted">
                Tahmin ufku
              </p>

              <strong>
                {report.forecastHorizon ?? '—'} gün
              </strong>
            </div>

            <div>
              <p className="muted">
                Planlama tekrar numarası
              </p>

              <strong>
                {report.replicationId}
              </strong>
            </div>

            <div>
              <p className="muted">
                Optimizasyon yöntemi
              </p>

              <strong>Weekly MIP</strong>
            </div>

          </div>

          {planning.length > 0 && (
            <div
              className="table-wrapper"
              style={{ marginTop: 25 }}
            >
              <table className="data-table">

                <thead>
                  <tr>
                    <th>Planlama tarihi</th>
                    <th>Planlama ufku</th>
                    <th>Çözüm durumu</th>
                    <th>Optimalite farkı</th>
                    <th>Çözüm süresi</th>
                  </tr>
                </thead>

                <tbody>
                  {planning.map((item, index) => (
                    <tr key={index}>

                      <td>
                        {formatDate(item.planningDate)}
                      </td>

                      <td>
                        {item.planningDays} gün
                      </td>

                      <td>
                        {item.status}
                      </td>

                      <td>
                        {item.optimalityGapPct == null
                          ? '—'
                          : `%${formatNumber(
                              item.optimalityGapPct,
                              4
                            )}`}
                      </td>

                      <td>
                        {formatNumber(
                          item.solverRuntime,
                          3
                        )} sn
                      </td>

                    </tr>
                  ))}
                </tbody>

              </table>
            </div>
          )}

        </div>

      </details>

    </section>
  )
}

// Seçilen planlama raporunun bütün sonuçlarını gösterir.
function ReportDetail({
  report,
  onBack,
  onOpenPlanning
}) {
  const policies = report.policies || []
  const forecast = report.forecast || []
  const simulation = report.simulation || []

  const standard = policies.find(
    item => item.policy === STANDARD_POLICY
  )

  const optimized = policies.find(
    item => item.policy === OPTIMIZED_POLICY
  )

  const reduction = report.costReductionPct

  return (
    <>
      <div className="page-heading">

        <div>
          <button
            className="btn btn-secondary btn-small"
            style={{ marginBottom: 15 }}
            onClick={onBack}
          >
            ← Raporlara dön
          </button>

          <h1>{report.medicineName}</h1>

          <p>
            {scenarioLabel(report.scenarioId)}
            {' · '}
            {report.simulationDays} günlük planlama
            {' · '}
            {formatDate(report.createdAtUtc)}
          </p>
        </div>

        <StatusBadge status={report.status} />

      </div>

      {!standard || !optimized ? (
        <div className="alert alert-warning">
          Bu rapora ait politika karşılaştırma
          sonuçları bulunamadı.
        </div>
      ) : (
        <>
          <div className="metric-grid">

            <MetricCard
              label="Optimize edilmiş maliyet"
              value={formatNumber(
                optimized.totalCost
              )}
              description="Toplam planlama maliyeti"
            />

            <MetricCard
              label="Maliyet avantajı"
              value={
                reduction == null
                  ? '—'
                  : `%${formatNumber(reduction)}`
              }
              description="Standart politikaya göre"
              className={
                reduction == null
                  ? ''
                  : reduction > 0
                    ? 'positive'
                    : reduction < 0
                      ? 'negative'
                      : ''
              }
            />

            <MetricCard
              label="Talep karşılama oranı"
              value={
                optimized.serviceLevelPct == null
                  ? '—'
                  : `%${formatNumber(
                      optimized.serviceLevelPct
                    )}`
              }
              description="Optimize edilmiş politika"
            />

            <MetricCard
              label="Miat kaybı"
              value={formatNumber(
                optimized.expiredQuantity,
                0
              )}
              description="Miadı dolan ürün adedi"
            />

          </div>

          {reduction != null && (
            <div
              className={`alert ${
                reduction > 0
                  ? 'alert-success'
                  : reduction < 0
                    ? 'alert-warning'
                    : 'alert-info'
              }`}
            >
              {reduction > 0
                ? `Optimize edilmiş politika, bu planlama koşullarında toplam maliyeti %${formatNumber(reduction)} azaltmıştır.`
                : reduction < 0
                  ? `Standart politika bu planlama koşullarında daha düşük toplam maliyet sağlamıştır. Optimize edilmiş politikanın maliyeti %${formatNumber(Math.abs(reduction))} daha yüksektir.`
                  : 'İki politikanın toplam maliyeti eşittir.'}

              <p style={{ marginTop: 8 }}>
                Stok politikası değerlendirilirken maliyetin
                yanı sıra karşılanamayan talep ve miat kaybı
                da dikkate alınmalıdır.
              </p>
            </div>
          )}

          <PolicyComparison
            standard={standard}
            optimized={optimized}
          />

          <ForecastChart forecast={forecast} />

          <InventoryChart simulation={simulation} />

          <OrderPlan simulation={simulation} />

          <CostChart
            standard={standard}
            optimized={optimized}
          />

        </>
      )}

      <TechnicalDetails report={report} />

      <div className="alert alert-info">
        Bu rapor, tanımlanan ürün parametrelerine ve
        sentetik talep verilerine dayalı planlama
        sonuçlarını içerir. Gerçekleşmiş satış veya
        canlı stok hareketi raporu değildir.
      </div>

      <div className="actions">

        <button
          className="btn btn-secondary"
          onClick={onBack}
        >
          Tüm raporlar
        </button>

        <button
          className="btn btn-primary"
          onClick={() =>
            onOpenPlanning(report.medicineId)
          }
        >
          Yeni planlama oluştur
        </button>

      </div>
    </>
  )
}

// Önceden hesaplanan model performanslarını gösterir.
function ModelPerformance() {
  const [metrics, setMetrics] = useState([])
  const [loading, setLoading] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [error, setError] = useState('')

  async function loadMetrics() {
    setLoading(true)
    setError('')

    try {
      const data =
        await researchApi.getForecastMetrics()

      setMetrics(data)
      setLoaded(true)

    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="panel">

      <div className="page-heading">

        <div>
          <h2>Model Performansı</h2>

          <p>
            Talep tahmin modellerinin referans
            değerlendirme sonuçları.
          </p>
        </div>

        {!loaded && (
          <button
            className="btn btn-secondary"
            disabled={loading}
            onClick={loadMetrics}
          >
            {loading
              ? 'Yükleniyor...'
              : 'Performans bilgilerini görüntüle'}
          </button>
        )}

      </div>

      {error && (
        <div className="alert alert-error">
          {error}
        </div>
      )}

      {loaded && (
        <>
          <div className="alert alert-info">
            Bu değerler sistemin referans veri seti
            üzerindeki model değerlendirmeleridir.
            Kullanıcının oluşturduğu planlamalara
            ait tahmin doğruluğunu temsil etmez.
          </div>

          {!metrics.length ? (
            <div className="empty-state">
              Model performansı kaydı bulunamadı.
            </div>
          ) : (
            <div className="table-wrapper">

              <table className="data-table">

                <thead>
                  <tr>
                    <th>Çalışma koşulları</th>
                    <th>Tahmin modeli</th>
                    <th>MAE</th>
                    <th>RMSE</th>
                    <th>MASE</th>
                  </tr>
                </thead>

                <tbody>
                  {metrics.map((item, index) => (
                    <tr key={index}>

                      <td>
                        {scenarioLabel(item.scenario_id)}
                      </td>

                      <td>
                        <strong>{item.model}</strong>
                      </td>

                      <td>
                        {formatNumber(item.MAE, 4)}
                      </td>

                      <td>
                        {formatNumber(item.RMSE, 4)}
                      </td>

                      <td>
                        {formatNumber(item.MASE, 4)}
                      </td>

                    </tr>
                  ))}
                </tbody>

              </table>

            </div>
          )}

          <p
            className="muted"
            style={{
              fontSize: 12,
              lineHeight: 1.8,
              marginTop: 16
            }}
          >
            MAE, RMSE ve MASE tahmin hatasını ölçen
            göstergelerdir. Daha düşük değerler,
            ilgili ölçüte göre daha düşük tahmin
            hatasını ifade eder.
          </p>
        </>
      )}

    </section>
  )
}

// Rapor listesini ve seçili raporu yönetir.
function Reports({ reportId, onOpenPlanning }) {
  const [history, setHistory] = useState([])
  const [report, setReport] = useState(null)

  const [selectedId, setSelectedId] =
    useState(reportId || null)

  const [loading, setLoading] = useState(true)
  const [reportLoading, setReportLoading] =
    useState(false)

  const [error, setError] = useState('')
  const [reportError, setReportError] = useState('')
  const [search, setSearch] = useState('')

  // Kaydedilmiş planlama geçmişini yükler.
  useEffect(() => {
    let cancelled = false

    async function loadHistory() {
      try {
        const data = await analysisApi.getHistory()

        if (!cancelled) {
          setHistory(
            [...data].sort((a, b) => b.id - a.id)
          )
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message)
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadHistory()

    return () => {
      cancelled = true
    }
  }, [])

  // Başka bir sayfadan açılan raporu seçer.
  useEffect(() => {
    setSelectedId(reportId || null)
  }, [reportId])

  // Seçilen raporun ayrıntılı sonuçlarını yükler.
  useEffect(() => {
    let cancelled = false

    setReport(null)
    setReportError('')

    if (selectedId == null) {
      setReportLoading(false)
      return
    }

    setReportLoading(true)

    async function loadReport() {
      try {
        const data = await analysisApi.getReport(
          selectedId
        )

        if (!cancelled) {
          setReport(data)
        }
      } catch (err) {
        if (!cancelled) {
          setReportError(err.message)
        }
      } finally {
        if (!cancelled) {
          setReportLoading(false)
        }
      }
    }

    loadReport()

    return () => {
      cancelled = true
    }
  }, [selectedId])

  function openReport(id) {
    setSelectedId(id)
    window.scrollTo(0, 0)
  }

  function closeReport() {
    setSelectedId(null)
    setReport(null)
    setReportError('')
    window.scrollTo(0, 0)
  }

  if (selectedId != null) {
    if (reportLoading) {
      return (
        <div className="panel loading-state">
          Planlama raporu yükleniyor...
        </div>
      )
    }

    if (reportError) {
      return (
        <>
          <div className="alert alert-error">
            {reportError}
          </div>

          <button
            className="btn btn-secondary"
            onClick={closeReport}
          >
            Raporlara dön
          </button>
        </>
      )
    }

    if (report) {
      return (
        <ReportDetail
          report={report}
          onBack={closeReport}
          onOpenPlanning={onOpenPlanning}
        />
      )
    }
  }

  const filteredHistory = history.filter(item => {
    const query = search
      .trim()
      .toLocaleLowerCase('tr-TR')

    return [
      item.medicineName,
      item.skuId,
      scenarioLabel(item.scenarioId)
    ].some(value =>
      String(value || '')
        .toLocaleLowerCase('tr-TR')
        .includes(query)
    )
  })

  const completedCount = history.filter(
    item => item.status === 'Completed'
  ).length

  const customCount = history.filter(
    item => !item.isReferenceProduct
  ).length

  return (
    <>
      <div className="page-heading">

        <div>
          <h1>Raporlar</h1>

          <p>
            Geçmiş stok planlamalarınızı ve
            performans sonuçlarını inceleyin.
          </p>
        </div>

        <button
          className="btn btn-primary"
          onClick={() => onOpenPlanning()}
        >
          + Yeni planlama
        </button>

      </div>

      {error && (
        <div className="alert alert-error">
          {error}
        </div>
      )}

      <div className="metric-grid">

        <MetricCard
          label="Toplam planlama"
          value={
            loading || error
              ? '—'
              : history.length
          }
          description="Kayıtlı planlama işlemleri"
        />

        <MetricCard
          label="Tamamlanan"
          value={
            loading || error
              ? '—'
              : completedCount
          }
          description="Tamamlanan planlamalar"
        />

        <MetricCard
          label="Kendi ürünlerim"
          value={
            loading || error
              ? '—'
              : customCount
          }
          description="Kullanıcı ürünlerine ait planlamalar"
        />

      </div>

      <section className="panel">

        <h2>Planlama Geçmişi</h2>

        <p className="panel-description">
          Ayrıntılı sonuçlarını görüntülemek istediğiniz
          planlamayı seçin.
        </p>

        <div className="toolbar">

          <input
            className="search-input"
            placeholder="Ürün veya çalışma koşulu ile ara..."
            value={search}
            onChange={event =>
              setSearch(event.target.value)
            }
          />

        </div>

        {loading ? (
          <div className="loading-state">
            Planlama geçmişi yükleniyor...
          </div>
        ) : filteredHistory.length === 0 ? (
          <div className="empty-state">
            {error
              ? 'Planlama geçmişi görüntülenemedi.'
              : 'Görüntülenecek planlama bulunamadı.'}
          </div>
        ) : (
          <div className="table-wrapper">

            <table className="data-table">

              <thead>
                <tr>
                  <th>Rapor</th>
                  <th>Ürün</th>
                  <th>Çalışma koşulları</th>
                  <th>Süre</th>
                  <th>Maliyet avantajı</th>
                  <th>Tarih</th>
                  <th>Durum</th>
                  <th>İşlem</th>
                </tr>
              </thead>

              <tbody>
                {filteredHistory.map(item => (
                  <tr key={item.id}>

                    <td>#{item.id}</td>

                    <td>
                      <strong>
                        {item.medicineName}
                      </strong>

                      <div
                        className="muted"
                        style={{
                          marginTop: 5,
                          fontSize: 11
                        }}
                      >
                        {item.isReferenceProduct
                          ? 'Örnek ürün'
                          : 'Kullanıcı ürünü'}
                      </div>
                    </td>

                    <td>
                      {scenarioLabel(item.scenarioId)}
                    </td>

                    <td>
                      {item.simulationDays} gün
                    </td>

                    <td
                      className={
                        item.costReductionPct == null
                          ? 'muted'
                          : item.costReductionPct > 0
                            ? 'positive'
                            : item.costReductionPct < 0
                              ? 'negative'
                              : ''
                      }
                    >
                      {item.costReductionPct == null
                        ? '—'
                        : `%${formatNumber(
                            item.costReductionPct
                          )}`}
                    </td>

                    <td>
                      {formatDate(item.createdAtUtc)}
                    </td>

                    <td>
                      <StatusBadge
                        status={item.status}
                      />
                    </td>

                    <td>
                      <button
                        className="btn btn-secondary btn-small"
                        disabled={
                          item.status !== 'Completed'
                        }
                        onClick={() =>
                          openReport(item.id)
                        }
                      >
                        Raporu aç
                      </button>
                    </td>

                  </tr>
                ))}
              </tbody>

            </table>

          </div>
        )}

      </section>

      <ModelPerformance />

    </>
  )
}

export default Reports