import { useEffect, useState } from 'react'

import {
  medicineApi,
  inventoryApi,
  scenarioApi,
  formatNumber,
  formatDate,
  scenarioLabel
} from './api'

// Mevcut planlama altyapısının başlangıç tarihi.
const PLANNING_START_DATE = '2025-01-01'

// Yeni lot formunun başlangıç değerleri.
const initialLotForm = {
  lotId: '',
  quantity: '',
  arrivalDate: PLANNING_START_DATE,
  expiryDate: ''
}

// Planlama başlangıcına göre kalan raf ömrünü hesaplar.
function remainingShelfLife(expiryDate) {
  const expiry = new Date(
    `${expiryDate.slice(0, 10)}T00:00:00Z`
  )

  const start = new Date(
    `${PLANNING_START_DATE}T00:00:00Z`
  )

  return Math.round(
    (expiry - start) / (1000 * 60 * 60 * 24)
  )
}

// Lotun miat durumunu belirler.
function getExpiryStatus(expiryDate) {
  const days = remainingShelfLife(expiryDate)

  if (days < 0) {
    return {
      label: 'Miat dolmuş',
      className: 'badge-danger'
    }
  }

  if (days <= 30) {
    return {
      label: 'Miat yaklaşıyor',
      className: 'badge-warning'
    }
  }

  return {
    label: 'Uygun',
    className: 'badge-success'
  }
}

function Inventory({
  medicineId,
  onOpenPlanning
}) {
  const [medicines, setMedicines] = useState([])
  const [scenarios, setScenarios] = useState([])

  const [selectedId, setSelectedId] = useState('')
  const [scenarioId, setScenarioId] = useState('S1')

  const [inventory, setInventory] = useState(null)

  const [loading, setLoading] = useState(true)
  const [lotsLoading, setLotsLoading] = useState(false)
  const [saving, setSaving] = useState(false)

  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [showForm, setShowForm] = useState(false)
  const [editingLotId, setEditingLotId] = useState(null)

  const [form, setForm] = useState({
    ...initialLotForm
  })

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

        if (cancelled) {
          return
        }

        setMedicines(medicineData)
        setScenarios(scenarioData)

        const requested = medicineData.find(
          item => String(item.id) === String(medicineId)
        )

        const firstCustom = medicineData.find(
          item => !item.isReferenceProduct
        )

        const initialMedicine =
          requested ||
          firstCustom ||
          medicineData[0]

        setSelectedId(
          initialMedicine
            ? String(initialMedicine.id)
            : ''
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

  // Seçilen ürüne ve çalışma koşuluna ait lotları yükler.
  useEffect(() => {
    let cancelled = false

    setInventory(null)
    setShowForm(false)
    setEditingLotId(null)

    if (!selectedId) {
      return
    }

    setLotsLoading(true)
    setError('')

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
          setError(err.message)
        }
      } finally {
        if (!cancelled) {
          setLotsLoading(false)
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

  const isReference =
    selectedMedicine?.isReferenceProduct === true

  // Lotları FEFO yaklaşımına uygun şekilde sıralar.
  const lots = [...(inventory?.lots || [])].sort(
    (a, b) =>
      String(a.expiryDate).localeCompare(
        String(b.expiryDate)
      )
  )

  const expiringQuantity = lots
    .filter(item => {
      const days = remainingShelfLife(
        item.expiryDate
      )

      return days >= 0 && days <= 30
    })
    .reduce(
      (sum, item) => sum + item.quantity,
      0
    )

  // Ürün veya çalışma koşulu değişmeden lotları yeniler.
  async function refreshInventory() {
    const data = await inventoryApi.getLots(
      selectedId,
      scenarioId
    )

    setInventory(data)
  }

  function updateField(name, value) {
    setForm(previous => ({
      ...previous,
      [name]: value
    }))
  }

  // Yeni stok lotu oluşturma formunu açar.
  function openCreateForm() {
    setForm({ ...initialLotForm })
    setEditingLotId(null)
    setError('')
    setMessage('')
    setShowForm(true)
  }

  // Düzenlenecek lot bilgilerini forma aktarır.
  function openEditForm(lot) {
    setEditingLotId(lot.id)

    setForm({
      lotId: lot.lotId,
      quantity: lot.quantity,
      arrivalDate: lot.arrivalDate.slice(0, 10),
      expiryDate: lot.expiryDate.slice(0, 10)
    })

    setError('')
    setMessage('')
    setShowForm(true)
  }

  function closeForm() {
    setShowForm(false)
    setEditingLotId(null)
    setError('')
  }

  // Lot ekleme ve güncelleme işlemlerini gerçekleştirir.
  async function saveLot(event) {
    event.preventDefault()

    setSaving(true)
    setError('')
    setMessage('')

    try {
      const payload = {
        scenarioId,
        lotId: form.lotId.trim(),
        quantity: Number(form.quantity),
        arrivalDate: form.arrivalDate,
        expiryDate: form.expiryDate
      }

      if (!payload.lotId) {
        throw new Error(
          'Lot kodu boş bırakılamaz.'
        )
      }

      if (
        !Number.isInteger(payload.quantity) ||
        payload.quantity <= 0 ||
        payload.quantity > 1000000
      ) {
        throw new Error(
          'Stok miktarı 1 ile 1.000.000 arasında tam sayı olmalıdır.'
        )
      }

      if (
        payload.arrivalDate >
        PLANNING_START_DATE
      ) {
        throw new Error(
          'Stok giriş tarihi planlama başlangıcından sonra olamaz.'
        )
      }

      if (
        payload.expiryDate <
        payload.arrivalDate
      ) {
        throw new Error(
          'Son kullanma tarihi stok giriş tarihinden önce olamaz.'
        )
      }

      const otherQuantity = lots
        .filter(item => item.id !== editingLotId)
        .reduce(
          (sum, item) => sum + item.quantity,
          0
        )

      if (
        otherQuantity + payload.quantity >
        1000000
      ) {
        throw new Error(
          'Toplam başlangıç stoku 1.000.000 adedi aşamaz.'
        )
      }

      if (editingLotId !== null) {
        await inventoryApi.update(
          selectedId,
          editingLotId,
          payload
        )

        setMessage(
          'Stok kaydı başarıyla güncellendi.'
        )

      } else {
        await inventoryApi.create(
          selectedId,
          payload
        )

        setMessage(
          'Yeni stok lotu başarıyla oluşturuldu.'
        )
      }

      setShowForm(false)
      setEditingLotId(null)

      await refreshInventory()

    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  // Kullanıcının onayı ile lotu siler.
  async function removeLot(lot) {
    const confirmed = window.confirm(
      `"${lot.lotId}" stok kaydını silmek istediğinizden emin misiniz?`
    )

    if (!confirmed) {
      return
    }

    setSaving(true)
    setError('')
    setMessage('')

    try {
      await inventoryApi.remove(
        selectedId,
        lot.id
      )

      setMessage(
        'Stok kaydı başarıyla silindi.'
      )

      await refreshInventory()

    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <div className="page-heading">

        <div>
          <h1>Stok Yönetimi</h1>

          <p>
            Başlangıç stoklarını, lotları ve
            son kullanma tarihlerini yönetin.
          </p>
        </div>

        {selectedMedicine && (
          <button
            className="btn btn-primary"
            disabled={saving || lotsLoading || showForm}
            onClick={() =>
              onOpenPlanning(selectedMedicine.id)
            }
          >
            Stok planlaması oluştur
          </button>
        )}

      </div>

      {error && (
        <div className="alert alert-error">
          {error}
        </div>
      )}

      {message && (
        <div className="alert alert-success">
          {message}
        </div>
      )}

      {loading ? (
        <div className="panel loading-state">
          Stok yönetimi yükleniyor...
        </div>
      ) : (
        <>
          <section className="panel">

            <h2>Stok Seçimi</h2>

            <p className="panel-description">
              Yönetmek istediğiniz ürünü ve
              çalışma koşullarını seçin.
            </p>

            <div className="form-grid">

              <div className="form-field">

                <label htmlFor="inventory-product">
                  Ürün
                </label>

                <select
                  id="inventory-product"
                  value={selectedId}
                  disabled={saving || showForm}
                  onChange={event => {
                    setMessage('')
                    setSelectedId(event.target.value)
                  }}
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

              <div className="form-field">

                <label htmlFor="inventory-scenario">
                  Çalışma koşulları
                </label>

                <select
                  id="inventory-scenario"
                  value={scenarioId}
                  disabled={saving || showForm}
                  onChange={event => {
                    setMessage('')
                    setScenarioId(event.target.value)
                  }}
                >
                  {scenarios.map(item => (
                    <option
                      key={item.id}
                      value={item.id}
                    >
                      {scenarioLabel(item.id)}
                    </option>
                  ))}
                </select>

              </div>

            </div>

          </section>

          {selectedMedicine && (
            <>
              {isReference && (
                <div className="alert alert-info">
                  Bu ürün örnek portföye aittir.
                  Stok kayıtları görüntülenebilir
                  ancak değiştirilemez.
                </div>
              )}

              <div className="metric-grid">

                <div className="metric-card">

                  <span className="metric-label">
                    Başlangıç stoku
                  </span>

                  <strong className="metric-value">
                    {formatNumber(
                      inventory?.totalQuantity,
                      0
                    )}
                  </strong>

                  <span className="metric-description">
                    Toplam ürün adedi
                  </span>

                </div>

                <div className="metric-card">

                  <span className="metric-label">
                    Stok lotları
                  </span>

                  <strong className="metric-value">
                    {formatNumber(
                      inventory?.lotCount,
                      0
                    )}
                  </strong>

                  <span className="metric-description">
                    Kayıtlı stok partileri
                  </span>

                </div>

                <div className="metric-card">

                  <span className="metric-label">
                    Miadı yaklaşan stok
                  </span>

                  <strong className="metric-value">
                    {inventory
                      ? formatNumber(expiringQuantity, 0)
                      : '—'}
                  </strong>

                  <span className="metric-description">
                    Planlamanın ilk 30 günü içinde
                    miadı dolacak ürün adedi
                  </span>

                </div>

                <div className="metric-card">

                  <span className="metric-label">
                    Günlük talep
                  </span>

                  <strong className="metric-value">
                    {formatNumber(
                      selectedMedicine.meanDailyDemand
                    )}
                  </strong>

                  <span className="metric-description">
                    Tanımlanan ortalama talep
                  </span>

                </div>

              </div>

              {showForm && !isReference && (
                <section className="panel">

                  <h2>
                    {editingLotId !== null
                      ? 'Stok Kaydını Düzenle'
                      : 'Yeni Stok Lotu'}
                  </h2>

                  <p className="panel-description">
                    Ürüne ait stok miktarını ve
                    miat bilgilerini tanımlayın.
                  </p>

                  <form onSubmit={saveLot}>

                    <div className="form-grid">

                      <div className="form-field">

                        <label htmlFor="lot-code">
                          Lot kodu
                        </label>

                        <input
                          id="lot-code"
                          type="text"
                          value={form.lotId}
                          maxLength={100}
                          placeholder="Örn. LOT-001"
                          required
                          onChange={event =>
                            updateField(
                              'lotId',
                              event.target.value
                            )
                          }
                        />

                      </div>

                      <div className="form-field">

                        <label htmlFor="lot-quantity">
                          Stok miktarı
                        </label>

                        <input
                          id="lot-quantity"
                          type="number"
                          min="1"
                          max="1000000"
                          step="1"
                          value={form.quantity}
                          required
                          onChange={event =>
                            updateField(
                              'quantity',
                              event.target.value
                            )
                          }
                        />

                      </div>

                      <div className="form-field">

                        <label htmlFor="arrival-date">
                          Stok giriş tarihi
                        </label>

                        <input
                          id="arrival-date"
                          type="date"
                          value={form.arrivalDate}
                          max={PLANNING_START_DATE}
                          required
                          onChange={event =>
                            updateField(
                              'arrivalDate',
                              event.target.value
                            )
                          }
                        />

                      </div>

                      <div className="form-field">

                        <label htmlFor="expiry-date">
                          Son kullanma tarihi
                        </label>

                        <input
                          id="expiry-date"
                          type="date"
                          min={form.arrivalDate}
                          value={form.expiryDate}
                          required
                          onChange={event =>
                            updateField(
                              'expiryDate',
                              event.target.value
                            )
                          }
                        />

                      </div>

                    </div>

                    <div className="form-actions">

                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={saving}
                        onClick={closeForm}
                      >
                        Vazgeç
                      </button>

                      <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={saving}
                      >
                        {saving
                          ? 'Kaydediliyor...'
                          : 'Stok kaydını oluştur'}
                      </button>

                    </div>

                  </form>

                </section>
              )}

              <section className="panel">

                <div className="page-heading">

                  <div>

                    <h2>Stok Lotları</h2>

                    <p>
                      Lotlar son kullanma
                      tarihine göre sıralanır.
                    </p>

                  </div>

                  {!isReference && !showForm && (
                    <button
                      className="btn btn-primary"
                      disabled={
                        saving ||
                        lotsLoading ||
                        !inventory
                      }
                      onClick={openCreateForm}
                    >
                      + Yeni stok lotu
                    </button>
                  )}

                </div>

                {lotsLoading ? (
                  <div className="loading-state">
                    Stok kayıtları yükleniyor...
                  </div>
                ) : !inventory ? (
                  <div className="empty-state">
                    Stok kayıtları görüntülenemedi.
                  </div>
                ) : lots.length === 0 ? (
                  <div className="empty-state">
                    Bu ürün ve çalışma koşulları
                    için stok kaydı bulunmuyor.
                  </div>
                ) : (
                  <div className="table-wrapper">

                    <table className="data-table">

                      <thead>
                        <tr>
                          <th>Lot kodu</th>
                          <th>Miktar</th>
                          <th>Giriş tarihi</th>
                          <th>Son kullanma tarihi</th>
                          <th>Kalan raf ömrü</th>
                          <th>Durum</th>

                          {!isReference && (
                            <th>İşlemler</th>
                          )}
                        </tr>
                      </thead>

                      <tbody>

                        {lots.map(lot => {
                          const status =
                            getExpiryStatus(
                              lot.expiryDate
                            )

                          const days =
                            remainingShelfLife(
                              lot.expiryDate
                            )

                          return (
                            <tr key={lot.id}>

                              <td>
                                <strong>
                                  {lot.lotId}
                                </strong>
                              </td>

                              <td>
                                {formatNumber(
                                  lot.quantity,
                                  0
                                )} adet
                              </td>

                              <td>
                                {formatDate(
                                  lot.arrivalDate
                                )}
                              </td>

                              <td>
                                {formatDate(
                                  lot.expiryDate
                                )}
                              </td>

                              <td>
                                {days < 0
                                  ? 'Süresi dolmuş'
                                  : `${days} gün`}
                              </td>

                              <td>
                                <span
                                  className={`badge ${status.className}`}
                                >
                                  {status.label}
                                </span>
                              </td>

                              {!isReference && (
                                <td>

                                  <div className="actions">

                                    <button
                                      className="btn btn-secondary btn-small"
                                      disabled={
                                        saving ||
                                        showForm
                                      }
                                      onClick={() =>
                                        openEditForm(lot)
                                      }
                                    >
                                      Düzenle
                                    </button>

                                    <button
                                      className="btn btn-danger btn-small"
                                      disabled={
                                        saving ||
                                        showForm
                                      }
                                      onClick={() =>
                                        removeLot(lot)
                                      }
                                    >
                                      Sil
                                    </button>

                                  </div>

                                </td>
                              )}

                            </tr>
                          )
                        })}

                      </tbody>

                    </table>

                  </div>
                )}

              </section>

            </>
          )}

          <div className="alert alert-info">
            <strong>
              Planlama başlangıcı: 01.01.2025
            </strong>

            <p>
              Stok miktarları ve kalan raf ömrü,
              tanımlı planlama başlangıç tarihine
              göre değerlendirilir. Bu ekran canlı
              depo hareketlerini değil, stok
              planlamasının başlangıç koşullarını
              yönetir.
            </p>
          </div>

        </>
      )}
    </>
  )
}

export default Inventory