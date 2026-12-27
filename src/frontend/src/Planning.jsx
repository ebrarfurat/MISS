import { useEffect, useState } from 'react'

import {
  medicineApi,
  scenarioApi,
  inventoryApi,
  analysisApi,
  formatNumber,
  scenarioLabel
} from './api'

// Çalışma koşullarının kullanıcıya yönelik açıklamaları.
const scenarioDescriptions = {
  S1: 'Normal talep ve tedarik koşullarında stok planlaması.',
  S2: 'Beklenmedik talep artışlarında stok yeterliliğinin değerlendirilmesi.',
  S3: 'Tedarik sürelerinin uzaması durumunda stok ihtiyacının değerlendirilmesi.',
  S4: 'Raf ömrünün kısalması durumunda miat kayıplarının değerlendirilmesi.'
}

function Planning({ medicineId, onCompleted }) {
  const [medicines, setMedicines] = useState([])
  const [scenarios, setScenarios] = useState([])

  const [selectedId, setSelectedId] = useState('')
  const [scenarioId, setScenarioId] = useState('S1')
  const [simulationDays, setSimulationDays] = useState(14)
  const [replicationId, setReplicationId] = useState(1)

  const [inventory, setInventory] = useState(null)

  const [loading, setLoading] = useState(true)
  const [inventoryLoading, setInventoryLoading] = useState(false)
  const [inventoryError, setInventoryError] = useState('')
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')

  // Ürünleri ve çalışma koşullarını yükler.
  useEffect(() => {
    let cancelled = false

    async function initialize() {
      try {
        const [medicineData, scenarioData] =
          await Promise.all([
            medicineApi.getAll(),
            scenarioApi.getAll()
          ])

        if (cancelled) return

        setMedicines(medicineData)
        setScenarios(scenarioData)

        const selected =
          medicineData.find(
            item => String(item.id) === String(medicineId)
          ) ||
          medicineData.find(
            item => !item.isReferenceProduct
          ) ||
          medicineData[0]

        setSelectedId(
          selected ? String(selected.id) : ''
        )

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

    initialize()

    return () => {
      cancelled = true
    }
  }, [medicineId])

  // Seçilen ürüne ait başlangıç stoklarını yükler.
  useEffect(() => {
    let cancelled = false

    setInventory(null)
    setInventoryError('')

    if (!selectedId) {
      setInventoryLoading(false)
      return
    }

    setInventoryLoading(true)

    async function loadInventory() {
      try {
        const data = await inventoryApi.getLots(
          selectedId,
          scenarioId
        )

        if (!cancelled) {
          setInventory(data)
        }
      } catch (err) {
        if (!cancelled) {
          setInventoryError(err.message)
        }
      } finally {
        if (!cancelled) {
          setInventoryLoading(false)
        }
      }
    }

    loadInventory()

    return () => {
      cancelled = true
    }
  }, [selectedId, scenarioId])

  const selectedMedicine = medicines.find(
    item => String(item.id) === selectedId
  )

  // Planlama işlemi devam ederken sayfanın
  // yanlışlıkla yenilenmesini önler.
  useEffect(() => {
    if (!running) return

    function handleBeforeUnload(event) {
      event.preventDefault()
      event.returnValue = ''
    }

    window.addEventListener(
      'beforeunload',
      handleBeforeUnload
    )

    return () => {
      window.removeEventListener(
        'beforeunload',
        handleBeforeUnload
      )
    }
  }, [running])

  // Talep tahmini ve stok optimizasyonunu başlatır.
  async function runPlanning(event) {
    event.preventDefault()

    if (running) return

    setError('')

    if (!selectedMedicine) {
      setError('Lütfen bir ürün seçiniz.')
      return
    }

    if (!inventory || inventoryLoading) {
      setError('Başlangıç stokları henüz yüklenmedi.')
      return
    }

    const days = Number(simulationDays)
    const replication = Number(replicationId)

    if (
      !Number.isInteger(days) ||
      days < 1 ||
      days > 365
    ) {
      setError(
        'Planlama süresi 1 ile 365 gün arasında olmalıdır.'
      )
      return
    }

    if (
      !Number.isInteger(replication) ||
      replication < 1 ||
      replication > 30
    ) {
      setError(
        'Planlama tekrar numarası 1 ile 30 arasında olmalıdır.'
      )
      return
    }

    setRunning(true)

    try {
      const result = await analysisApi.run({
        skuId: selectedMedicine.skuId,
        scenarioId,
        replicationId: replication,
        simulationDays: days
      })

      if (!result?.success) {
        throw new Error(
          result?.error ||
          'Stok planlaması tamamlanamadı.'
        )
      }

      if (result.analysis_run_id == null) {
        throw new Error(
          'Planlama tamamlandı ancak rapor numarası alınamadı. Raporlar sayfasını kontrol ediniz.'
        )
      }

      onCompleted(result.analysis_run_id)

    } catch (err) {
      setError(err.message)
    } finally {
      setRunning(false)
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <h1>Stok Planlama</h1>

          <p>
            Talep, stok yeterliliği ve sipariş
            ihtiyacınızı değerlendirin.
          </p>
        </div>
      </div>

      {error && (
        <div className="alert alert-error">
          {error}
        </div>
      )}

      {loading ? (
        <div className="panel loading-state">
          Planlama seçenekleri yükleniyor...
        </div>
      ) : (
        <form onSubmit={runPlanning}>

          <div className="two-column">

            <div>

              <section className="panel">

                <h2>Ürün Seçimi</h2>

                <p className="panel-description">
                  Planlama yapmak istediğiniz ürünü seçin.
                </p>

                <div className="form-field">

                  <label htmlFor="planning-product">
                    Ürün
                  </label>

                  <select
                    id="planning-product"
                    value={selectedId}
                    disabled={running}
                    required
                    onChange={event =>
                      setSelectedId(event.target.value)
                    }
                  >
                    {!medicines.length && (
                      <option value="">
                        Kayıtlı ürün bulunamadı
                      </option>
                    )}

                    {medicines.map(item => (
                      <option
                        key={item.id}
                        value={item.id}
                      >
                        {item.name}
                        {item.isReferenceProduct
                          ? ' (Örnek ürün)'
                          : ''}
                      </option>
                    ))}
                  </select>

                </div>

              </section>

              <section className="panel">

                <h2>Çalışma Koşulları</h2>

                <p className="panel-description">
                  Değerlendirmek istediğiniz talep ve
                  tedarik koşullarını belirleyin.
                </p>

                <div
                  style={{
                    display: 'grid',
                    gap: 12
                  }}
                >
                  {scenarios.map(item => (
                    <label
                      key={item.id}
                      style={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: 12,
                        padding: 17,
                        border: `1px solid ${
                          scenarioId === item.id
                            ? 'var(--primary)'
                            : 'var(--border)'
                        }`,
                        background:
                          scenarioId === item.id
                            ? 'var(--primary-light)'
                            : 'white',
                        borderRadius: 8,
                        cursor: running
                          ? 'not-allowed'
                          : 'pointer'
                      }}
                    >
                      <input
                        type="radio"
                        name="scenario"
                        value={item.id}
                        checked={scenarioId === item.id}
                        disabled={running}
                        style={{
                          accentColor: 'var(--primary)'
                        }}
                        onChange={() =>
                          setScenarioId(item.id)
                        }
                      />

                      <div>
                        <strong
                          style={{ fontSize: 14 }}
                        >
                          {scenarioLabel(item.id)}
                        </strong>

                        <p
                          className="muted"
                          style={{
                            fontSize: 12,
                            lineHeight: 1.7,
                            marginTop: 6
                          }}
                        >
                          {scenarioDescriptions[item.id] ||
                            item.description}
                        </p>
                      </div>

                    </label>
                  ))}
                </div>

              </section>

              <section className="panel">

                <h2>Planlama Süresi</h2>

                <p className="panel-description">
                  Stok hareketlerinin değerlendirileceği
                  süreyi belirleyin.
                </p>

                <div
                  className="actions"
                  style={{ marginBottom: 20 }}
                >
                  {[14, 30, 90, 365].map(days => (
                    <button
                      key={days}
                      type="button"
                      disabled={running}
                      className={`btn ${
                        Number(simulationDays) === days
                          ? 'btn-primary'
                          : 'btn-secondary'
                      }`}
                      onClick={() =>
                        setSimulationDays(days)
                      }
                    >
                      {days === 365
                        ? '1 yıl'
                        : `${days} gün`}
                    </button>
                  ))}
                </div>

                <div className="form-field">

                  <label htmlFor="planning-days">
                    Planlama süresi (gün)
                  </label>

                  <input
                    id="planning-days"
                    type="number"
                    min="1"
                    max="365"
                    step="1"
                    required
                    disabled={running}
                    value={simulationDays}
                    onChange={event =>
                      setSimulationDays(event.target.value)
                    }
                  />

                  <small>
                    Talep tahmin ufku 14 gündür.
                    Daha uzun süreler stok simülasyonunun
                    değerlendirme dönemini genişletir.
                  </small>

                </div>

                <details style={{ marginTop: 24 }}>

                  <summary
                    style={{
                      fontSize: 13,
                      fontWeight: 600,
                      cursor: 'pointer'
                    }}
                  >
                    Gelişmiş ayarlar
                  </summary>

                  <div
                    className="form-field"
                    style={{ marginTop: 16 }}
                  >
                    <label htmlFor="replication-id">
                      Planlama tekrar numarası
                    </label>

                    <input
                      id="replication-id"
                      type="number"
                      min="1"
                      max="30"
                      step="1"
                      required
                      disabled={running}
                      value={replicationId}
                      onChange={event =>
                        setReplicationId(event.target.value)
                      }
                    />

                    <small>
                      Farklı sentetik talep gerçekleşmelerini
                      değerlendirmek için kullanılır.
                      Varsayılan değer 1'dir.
                    </small>

                  </div>

                </details>

              </section>

            </div>

            <div>

              <section className="panel">

                <h2>Planlama Özeti</h2>

                <p className="panel-description">
                  Seçilen ürün ve çalışma parametreleri.
                </p>

                {selectedMedicine ? (
                  <>
                    <table className="data-table">

                      <tbody>

                        <tr>
                          <td>Ürün</td>
                          <td>
                            <strong>
                              {selectedMedicine.name}
                            </strong>
                          </td>
                        </tr>

                        <tr>
                          <td>Günlük talep</td>
                          <td>
                            {formatNumber(
                              selectedMedicine.meanDailyDemand
                            )} adet
                          </td>
                        </tr>

                        <tr>
                          <td>Başlangıç stoku</td>
                          <td>
                            {inventoryLoading
                              ? 'Yükleniyor...'
                              : formatNumber(
                                  inventory?.totalQuantity,
                                  0
                                )}
                          </td>
                        </tr>

                        <tr>
                          <td>Tedarik süresi</td>
                          <td>
                            {selectedMedicine.nominalLeadTime} gün
                          </td>
                        </tr>

                        <tr>
                          <td>Raf ömrü</td>
                          <td>
                            {selectedMedicine.shelfLifeDays} gün
                          </td>
                        </tr>

                        <tr>
                          <td>Planlama süresi</td>
                          <td>
                            {simulationDays} gün
                          </td>
                        </tr>

                        <tr>
                          <td>Tahmin ufku</td>
                          <td>14 gün</td>
                        </tr>

                      </tbody>

                    </table>

                    <p
                      className="muted"
                      style={{
                        fontSize: 12,
                        lineHeight: 1.7,
                        marginTop: 15
                      }}
                    >
                      Ürün değerleri temel parametrelerdir.
                      Seçilen çalışma koşulları tedarik,
                      talep veya raf ömrünü değiştirebilir.
                    </p>

                    {selectedMedicine.isReferenceProduct && (
                      <div
                        className="alert alert-info"
                        style={{ marginTop: 20 }}
                      >
                        Örnek ürün portföyünden bir ürün
                        seçtiniz.
                      </div>
                    )}

                    {inventoryError && (
                      <div className="alert alert-error">
                        {inventoryError}
                      </div>
                    )}

                    {inventory?.totalQuantity === 0 && (
                      <div className="alert alert-warning">
                        Bu çalışma koşulunda başlangıç
                        stoku bulunmuyor. Planlama sıfır
                        başlangıç stoku ile yapılacaktır.
                      </div>
                    )}

                  </>
                ) : (
                  <div className="empty-state">
                    Bir ürün seçiniz.
                  </div>
                )}

              </section>

              <section className="panel">

                <h2>Planlama Çıktıları</h2>

                <div
                  style={{
                    display: 'grid',
                    gap: 15,
                    fontSize: 13,
                    marginTop: 20
                  }}
                >
                  {[
                    'Talep tahmini',
                    'Günlük stok hareketleri',
                    'Sipariş tarihleri ve miktarları',
                    'Stok yetersizliği değerlendirmesi',
                    'Miat kaybı değerlendirmesi',
                    'Stok politikası karşılaştırması'
                  ].map(item => (
                    <div
                      key={item}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 10
                      }}
                    >
                      <span
                        style={{
                          color: 'var(--primary)',
                          fontWeight: 700
                        }}
                      >
                        ✓
                      </span>

                      {item}
                    </div>
                  ))}
                </div>

              </section>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={
                  running ||
                  inventoryLoading ||
                  !selectedMedicine ||
                  !inventory ||
                  !scenarios.length
                }
                style={{
                  width: '100%',
                  minHeight: 48
                }}
              >
                {running
                  ? 'Planlama gerçekleştiriliyor...'
                  : 'Stok planlamasını başlat'}
              </button>

              {running && (
                <div
                  className="alert alert-info"
                  role="status"
                  style={{ marginTop: 15 }}
                >
                  Talep tahmini ve stok optimizasyonu
                  hesaplanıyor. İşlem süresi seçilen
                  ürüne ve planlama dönemine bağlıdır.

                  <p style={{ marginTop: 8 }}>
                    İşlem tamamlanana kadar bu sayfadan
                    ayrılmayınız.
                  </p>
                </div>
              )}

            </div>

          </div>

          <div className="alert alert-info">
            <strong>
              Planlama dönemi başlangıcı: 01.01.2025
            </strong>

            <p>
              Sonuçlar tanımlanan ürün parametreleri,
              başlangıç stokları ve sentetik talep verileri
              üzerinden hesaplanır. Sistem otomatik
              sipariş oluşturmaz.
            </p>
          </div>

        </form>
      )}
    </>
  )
}

export default Planning