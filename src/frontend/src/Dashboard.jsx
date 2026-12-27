import { useEffect, useState } from 'react'

import {
  medicineApi,
  analysisApi,
  formatNumber,
  formatDate,
  scenarioLabel
} from './api'

// Genel bakış ekranındaki özet kartları.
function MetricCard({ label, value, description }) {
  return (
    <div className="metric-card">
      <span className="metric-label">
        {label}
      </span>

      <strong className="metric-value">
        {value}
      </strong>

      <span className="metric-description">
        {description}
      </span>
    </div>
  )
}

// Son planlamanın maliyet karşılaştırması.
function CostComparison({ report }) {
  const policies = report?.policies || []

  const standard = policies.find(
    item => item.policy === 'Simple Reorder'
  )

  const optimized = policies.find(
    item => item.policy === 'Final Weekly MIP'
  )

  if (!standard || !optimized) {
    return (
      <div className="empty-state">
        Henüz görüntülenecek planlama sonucu bulunmuyor.
      </div>
    )
  }

  const maxCost = Math.max(
    standard.totalCost,
    optimized.totalCost,
    1
  )

  const reduction = report.costReductionPct

  const costs = [
    {
      label: 'Standart stok politikası',
      value: standard.totalCost,
      color: '#94a3b8'
    },
    {
      label: 'Optimize edilmiş stok politikası',
      value: optimized.totalCost,
      color: '#0f766e'
    }
  ]

  return (
    <div>
      {costs.map(item => (
        <div
          key={item.label}
          style={{ marginBottom: 24 }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              gap: 12,
              marginBottom: 9,
              fontSize: 13
            }}
          >
            <span>{item.label}</span>

            <strong>
              {formatNumber(item.value)}
            </strong>
          </div>

          <div
            style={{
              height: 15,
              background: '#edf2f7',
              borderRadius: 5,
              overflow: 'hidden'
            }}
          >
            <div
              style={{
                width: `${Math.max(
                  0,
                  item.value / maxCost * 100
                )}%`,
                height: '100%',
                background: item.color,
                borderRadius: 5
              }}
            />
          </div>
        </div>
      ))}

      {reduction !== null && reduction !== undefined && (
        <div
          className={
            reduction >= 0
              ? 'alert alert-success'
              : 'alert alert-warning'
          }
          style={{ marginBottom: 0 }}
        >
          {reduction >= 0
            ? `Optimize edilmiş politika ile %${formatNumber(
                reduction
              )} maliyet avantajı hesaplandı.`
            : `Optimize edilmiş politikanın maliyeti %${formatNumber(
                Math.abs(reduction)
              )} daha yüksek hesaplandı.`}
        </div>
      )}
    </div>
  )
}

function Dashboard({
  onNavigate,
  onOpenPlanning,
  onOpenReport
}) {
  const [medicines, setMedicines] = useState([])
  const [history, setHistory] = useState([])
  const [latestReport, setLatestReport] = useState(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Genel bakış verilerini backend üzerinden alır.
  useEffect(() => {
    let cancelled = false

    async function loadDashboard() {
      try {
        const [medicineData, historyData] =
          await Promise.all([
            medicineApi.getAll(),
            analysisApi.getHistory()
          ])

        const sortedHistory = [...historyData].sort(
          (a, b) => b.id - a.id
        )

        if (cancelled) {
          return
        }

        setMedicines(medicineData)
        setHistory(sortedHistory)

        const latest = sortedHistory.find(
          item => item.status === 'Completed'
        )

        if (latest) {
          const report = await analysisApi.getReport(
            latest.id
          )

          if (!cancelled) {
            setLatestReport(report)
          }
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

    loadDashboard()

    return () => {
      cancelled = true
    }
  }, [])

  const referenceCount = medicines.filter(
    item => item.isReferenceProduct
  ).length

  const customCount = medicines.filter(
    item => !item.isReferenceProduct
  ).length

  const completedCount = history.filter(
    item => item.status === 'Completed'
  ).length

  return (
    <>
      <div className="page-heading">
        <div>
          <h1>Genel Bakış</h1>

          <p>
            Ürün portföyünüzü ve stok planlama
            süreçlerinizi yönetin.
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

      {loading ? (
        <div className="panel loading-state">
          Çalışma alanınız yükleniyor...
        </div>
      ) : (
        <>
          <div className="metric-grid">

            <MetricCard
              label="Toplam ürün"
              value={error && !medicines.length
                ? '—'
                : medicines.length}
              description="Kayıtlı ürün portföyü"
            />

            <MetricCard
              label="Ürünlerim"
              value={error && !medicines.length
                ? '—'
                : customCount}
              description="Oluşturduğunuz ürünler"
            />

            <MetricCard
              label="Örnek ürünler"
              value={error && !medicines.length
                ? '—'
                : referenceCount}
              description="Kullanıma hazır örnek portföy"
            />

            <MetricCard
              label="Tamamlanan planlamalar"
              value={error && !history.length
                ? '—'
                : completedCount}
              description="Kayıtlı planlama sonuçları"
            />

          </div>

          <div className="two-column">

            <section className="panel">
              <h2>
                Son Planlama Performansı
              </h2>

              <p className="panel-description">
                {latestReport
                  ? `${latestReport.medicineName} · ${
                      scenarioLabel(
                        latestReport.scenarioId
                      )
                    } · ${
                      latestReport.simulationDays
                    } gün`
                  : 'Stok politikalarının maliyet karşılaştırması'}
              </p>

              <CostComparison
                report={latestReport}
              />

              {latestReport && (
                <button
                  className="btn btn-secondary"
                  style={{ marginTop: 18 }}
                  onClick={() =>
                    onOpenReport(latestReport.id)
                  }
                >
                  Raporu görüntüle
                </button>
              )}
            </section>

            <section className="panel">
              <h2>Hızlı İşlemler</h2>

              <p className="panel-description">
                Sık kullanılan işlemlere erişin.
              </p>

              <div
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 12
                }}
              >
                <button
                  className="btn btn-secondary"
                  onClick={() =>
                    onNavigate('products')
                  }
                >
                  Ürünleri yönet
                </button>

                <button
                  className="btn btn-secondary"
                  onClick={() =>
                    onNavigate('inventory')
                  }
                >
                  Stok kayıtlarını yönet
                </button>

                <button
                  className="btn btn-primary"
                  onClick={() =>
                    onOpenPlanning()
                  }
                >
                  Stok planlaması başlat
                </button>
              </div>
            </section>

          </div>

          <section className="panel">

            <div className="page-heading">
              <div>
                <h2>Son Planlamalar</h2>

                <p>
                  En son oluşturulan planlama kayıtları.
                </p>
              </div>

              <button
                className="btn btn-secondary btn-small"
                onClick={() =>
                  onNavigate('reports')
                }
              >
                Tüm raporlar
              </button>
            </div>

            {history.length === 0 ? (
              <div className="empty-state">
                Henüz kayıtlı planlamanız bulunmuyor.
              </div>
            ) : (
              <div className="table-wrapper">

                <table className="data-table">

                  <thead>
                    <tr>
                      <th>Ürün</th>
                      <th>Çalışma koşulları</th>
                      <th>Planlama süresi</th>
                      <th>Maliyet avantajı</th>
                      <th>Oluşturulma</th>
                      <th>Durum</th>
                      <th>İşlem</th>
                    </tr>
                  </thead>

                  <tbody>
                    {history.slice(0, 5).map(item => (
                      <tr key={item.id}>

                        <td>
                          <strong>
                            {item.medicineName}
                          </strong>

                          <div
                            className="muted"
                            style={{
                              fontSize: 11,
                              marginTop: 5
                            }}
                          >
                            {item.skuId}
                          </div>
                        </td>

                        <td>
                          {scenarioLabel(
                            item.scenarioId
                          )}
                        </td>

                        <td>
                          {item.simulationDays} gün
                        </td>

                        <td
                          className={
                            item.costReductionPct == null
                              ? 'muted'
                              : item.costReductionPct >= 0
                                ? 'positive'
                                : 'negative'
                          }
                        >
                          {item.costReductionPct == null
                            ? '—'
                            : `%${formatNumber(
                                item.costReductionPct
                              )}`}
                        </td>

                        <td>
                          {formatDate(
                            item.createdAtUtc
                          )}
                        </td>

                        <td>
                          <span
                            className={`badge ${
                              item.status === 'Completed'
                                ? 'badge-success'
                                : item.status === 'Failed'
                                  ? 'badge-danger'
                                  : 'badge-neutral'
                            }`}
                          >
                            {item.status === 'Completed'
                              ? 'Tamamlandı'
                              : item.status === 'Failed'
                                ? 'Başarısız'
                                : item.status === 'Running'
                                  ? 'İşleniyor'
                                  : item.status}
                          </span>
                        </td>

                        <td>
                          <button
                            className="btn btn-secondary btn-small"
                            disabled={
                              item.status !== 'Completed'
                            }
                            onClick={() =>
                              onOpenReport(item.id)
                            }
                          >
                            Görüntüle
                          </button>
                        </td>

                      </tr>
                    ))}
                  </tbody>

                </table>

              </div>
            )}

          </section>

          <div className="alert alert-info">
            Planlama sonuçları tanımlanan ürün ve talep
            parametrelerine dayanır. Gerçek zamanlı satış
            veya otomatik sipariş işlemlerini içermez.
          </div>

        </>
      )}
    </>
  )
}

export default Dashboard