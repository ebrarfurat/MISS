import { useEffect, useState } from 'react'

import {
  medicineApi,
  formatNumber
} from './api'

// Yeni ürün formunun başlangıç değerleri.
const initialForm = {
  name: '',
  demandProfile: 'regular',
  meanDailyDemand: 10,
  k: 50,
  seasonalityAmplitude: 0,
  nominalLeadTime: 2,
  shelfLifeClass: 'short',
  shelfLifeDays: 91,
  costClass: 'low',
  unitPurchaseCost: 10,
  annualHoldingRate: 0.18,
  fixedOrderCost: 100,
  disposalRate: 0.04,
  criticality: 'important',
  stockoutPenaltyMultiplier: 5,
  minStockDays: 7
}

// Form alanlarını kullanıcı dostu gruplara ayırır.
const formSections = [
  {
    title: 'Ürün ve Talep Bilgileri',
    fields: [
      {
        name: 'name',
        label: 'Ürün adı',
        type: 'text',
        maxLength: 200
      },
      {
        name: 'meanDailyDemand',
        label: 'Ortalama günlük talep',
        type: 'number',
        min: 0.1,
        max: 1000,
        step: 'any'
      },
      {
        name: 'demandProfile',
        label: 'Talep profili',
        type: 'select',
        options: [
          ['regular', 'Düzenli'],
          ['seasonal', 'Mevsimsel'],
          ['intermittent', 'Aralıklı']
        ]
      },
      {
        name: 'criticality',
        label: 'Ürün önem derecesi',
        type: 'select',
        options: [
          ['normal', 'Normal'],
          ['important', 'Önemli'],
          ['critical', 'Kritik']
        ]
      }
    ]
  },
  {
    title: 'Tedarik ve Raf Ömrü',
    fields: [
      {
        name: 'nominalLeadTime',
        label: 'Tedarik süresi (gün)',
        type: 'number',
        min: 1,
        max: 30,
        step: 1
      },
      {
        name: 'shelfLifeDays',
        label: 'Raf ömrü (gün)',
        type: 'number',
        min: 30,
        max: 3650,
        step: 1
      },
      {
        name: 'shelfLifeClass',
        label: 'Raf ömrü sınıfı',
        type: 'select',
        options: [
          ['short', 'Kısa'],
          ['medium', 'Orta'],
          ['long', 'Uzun']
        ]
      },
      {
        name: 'minStockDays',
        label: 'Minimum stok güvencesi (gün)',
        type: 'number',
        min: 0,
        max: 30,
        step: 1,
        help: 'Stokta bulunması hedeflenen minimum talep süresi.'
      }
    ]
  },
  {
    title: 'Maliyet Bilgileri',
    fields: [
      {
        name: 'unitPurchaseCost',
        label: 'Birim alış maliyeti',
        type: 'number',
        min: 0.01,
        max: 100000,
        step: 'any'
      },
      {
        name: 'fixedOrderCost',
        label: 'Sabit sipariş maliyeti',
        type: 'number',
        min: 0,
        max: 100000,
        step: 'any'
      },
      {
        name: 'annualHoldingRate',
        label: 'Yıllık stok bulundurma oranı',
        type: 'number',
        min: 0,
        max: 1,
        step: 'any',
        help: 'Örneğin %18 için 0.18 giriniz.'
      },
      {
        name: 'disposalRate',
        label: 'İmha maliyeti oranı',
        type: 'number',
        min: 0,
        max: 1,
        step: 'any',
        help: 'Örneğin %4 için 0.04 giriniz.'
      },
      {
        name: 'costClass',
        label: 'Maliyet sınıfı',
        type: 'select',
        options: [
          ['low', 'Düşük'],
          ['medium', 'Orta'],
          ['high', 'Yüksek']
        ]
      }
    ]
  }
]

// İhtiyaç halinde düzenlenebilecek teknik parametreler.
const advancedFields = [
  {
    name: 'k',
    label: 'Talep dağılımı parametresi (k)',
    type: 'number',
    min: 0.1,
    max: 10000,
    step: 'any',
    help: 'Talep değişkenliğini kontrol eder. Düşük değer daha yüksek değişkenlik oluşturur.'
  },
  {
    name: 'seasonalityAmplitude',
    label: 'Mevsimsel değişim oranı',
    type: 'number',
    min: 0,
    max: 0.99,
    step: 'any',
    help: 'Mevsimsel talep değişiminin büyüklüğünü belirler.'
  },
  {
    name: 'stockoutPenaltyMultiplier',
    label: 'Stok yetersizliği maliyet çarpanı',
    type: 'number',
    min: 0,
    max: 100,
    step: 'any',
    help: 'Karşılanamayan talebin maliyet üzerindeki etkisini belirler.'
  }
]

// Alan tipine uygun form bileşenini oluşturur.
function ProductField({
  field,
  value,
  onChange
}) {
  return (
    <div className="form-field">

      <label htmlFor={field.name}>
        {field.label}
      </label>

      {field.type === 'select' ? (
        <select
          id={field.name}
          value={value}
          onChange={event =>
            onChange(field.name, event.target.value)
          }
          required
        >
          {field.options.map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}

          {!field.options.some(
            ([key]) => key === value
          ) && (
            <option value={value}>
              {value}
            </option>
          )}
        </select>
      ) : (
        <input
          id={field.name}
          type={field.type}
          value={value}
          min={field.min}
          max={field.max}
          step={field.step}
          maxLength={field.maxLength}
          required
          onChange={event =>
            onChange(field.name, event.target.value)
          }
        />
      )}

      {field.help && (
        <small>{field.help}</small>
      )}

    </div>
  )
}

function Products({
  onOpenInventory,
  onOpenPlanning
}) {
  const [medicines, setMedicines] = useState([])
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')

  const [loading, setLoading] = useState(true)
  const [listLoaded, setListLoaded] = useState(false)
  const [saving, setSaving] = useState(false)

  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState({ ...initialForm })

  // Ürün listesini backend üzerinden alır.
  async function loadMedicines() {
    setLoading(true)

    try {
      const data = await medicineApi.getAll()
      setMedicines(data)
      setListLoaded(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMedicines()
  }, [])

  // Form alanındaki değişiklikleri kaydeder.
  function updateField(name, value) {
    setForm(previous => ({
      ...previous,
      [name]: value
    }))
  }

  // Yeni ürün oluşturma formunu açar.
  function openCreateForm() {
    setEditingId(null)
    setForm({ ...initialForm })
    setError('')
    setMessage('')
    setShowForm(true)
    window.scrollTo(0, 0)
  }

  // Mevcut ürün bilgilerini düzenleme formuna aktarır.
  function openEditForm(medicine) {
    const values = {}

    Object.keys(initialForm).forEach(key => {
      values[key] =
        medicine[key] ?? initialForm[key]
    })

    setEditingId(medicine.id)
    setForm(values)
    setError('')
    setMessage('')
    setShowForm(true)
    window.scrollTo(0, 0)
  }

  function closeForm() {
    setShowForm(false)
    setEditingId(null)
    setError('')
  }

  // Ürün ekleme ve güncelleme işlemlerini gerçekleştirir.
  async function saveMedicine(event) {
    event.preventDefault()

    setSaving(true)
    setError('')
    setMessage('')

    try {
      const payload = {}

      Object.keys(initialForm).forEach(key => {
        payload[key] =
          typeof initialForm[key] === 'number'
            ? Number(form[key])
            : String(form[key]).trim()
      })

      if (!payload.name) {
        throw new Error('Ürün adı boş bırakılamaz.')
      }

      if (editingId !== null) {
        await medicineApi.update(
          editingId,
          payload
        )

        setMessage(
          'Ürün bilgileri başarıyla güncellendi.'
        )
      } else {
        await medicineApi.create(payload)

        setMessage(
          'Yeni ürün başarıyla oluşturuldu.'
        )
      }

      setShowForm(false)
      setEditingId(null)

      await loadMedicines()

    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

// Ürünü aktif portföyden kaldırır.
// Geçmiş planlama raporları korunur.
async function removeMedicine(medicine) {
  const confirmed = window.confirm(
    `"${medicine.name}" ürününü aktif ürün listesinden kaldırmak istediğinizden emin misiniz? Geçmiş planlama raporları korunacaktır.`
  )

  if (!confirmed) {
    return
  }

  setError('')
  setMessage('')
  setSaving(true)

  try {
    await medicineApi.remove(medicine.id)

    await loadMedicines()

    setMessage(
      'Ürün başarıyla kaldırıldı. Geçmiş planlama raporları korundu.'
    )
  } catch (err) {
    setError(err.message)
  } finally {
    setSaving(false)

    window.scrollTo({
      top: 0,
      behavior: 'smooth'
    })
  }
}

  // Arama ve ürün türü filtrelerini uygular.
  const filteredMedicines = medicines.filter(item => {
    const query = search
      .trim()
      .toLocaleLowerCase('tr-TR')

    const matchesSearch =
      String(item.name)
        .toLocaleLowerCase('tr-TR')
        .includes(query) ||
      String(item.skuId)
        .toLocaleLowerCase('tr-TR')
        .includes(query)

    const matchesFilter =
      filter === 'all' ||
      (
        filter === 'custom' &&
        !item.isReferenceProduct
      ) ||
      (
        filter === 'reference' &&
        item.isReferenceProduct
      )

    return matchesSearch && matchesFilter
  })

  const customCount = medicines.filter(
    item => !item.isReferenceProduct
  ).length

  const referenceCount = medicines.filter(
    item => item.isReferenceProduct
  ).length

  return (
    <>
      <div className="page-heading">

        <div>
          <h1>Ürünler</h1>

          <p>
            İlaç portföyünüzü ve ürün
            parametrelerinizi yönetin.
          </p>
        </div>

        {!showForm && (
          <button
            className="btn btn-primary"
            onClick={openCreateForm}
          >
            + Yeni ürün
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

      {showForm ? (
        <section className="panel">

          <h2>
            {editingId !== null
              ? 'Ürün Bilgilerini Düzenle'
              : 'Yeni Ürün Oluştur'}
          </h2>

          <p className="panel-description">
            Stok planlamasında kullanılacak
            ürün bilgilerini tanımlayın.
          </p>

          <form onSubmit={saveMedicine}>

            {formSections.map(section => (
              <div
                className="form-section"
                key={section.title}
              >
                <h3>{section.title}</h3>

                <div className="form-grid">

                  {section.fields.map(field => (
                    <ProductField
                      key={field.name}
                      field={field}
                      value={form[field.name]}
                      onChange={updateField}
                    />
                  ))}

                </div>

              </div>
            ))}

            <details
              style={{
                border: '1px solid var(--border)',
                borderRadius: 8,
                padding: 18
              }}
            >
              <summary
                style={{
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: 14
                }}
              >
                Gelişmiş planlama parametreleri
              </summary>

              <div
                className="form-grid"
                style={{ marginTop: 20 }}
              >

                {advancedFields.map(field => (
                  <ProductField
                    key={field.name}
                    field={field}
                    value={form[field.name]}
                    onChange={updateField}
                  />
                ))}

              </div>
            </details>

            <div className="form-actions">

              <button
                type="button"
                className="btn btn-secondary"
                onClick={closeForm}
                disabled={saving}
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
                  : 'Ürünü kaydet'}
              </button>

            </div>

          </form>

        </section>
      ) : (
        <>
          <div className="metric-grid">

            <div className="metric-card">
              <span className="metric-label">
                Toplam ürün
              </span>

              <strong className="metric-value">
                {loading ? '—' : medicines.length}
              </strong>
            </div>

            <div className="metric-card">
              <span className="metric-label">
                Ürünlerim
              </span>

              <strong className="metric-value">
                {loading ? '—' : customCount}
              </strong>
            </div>

            <div className="metric-card">
              <span className="metric-label">
                Örnek ürünler
              </span>

              <strong className="metric-value">
                {loading ? '—' : referenceCount}
              </strong>
            </div>

          </div>

          <section className="panel">

            <h2>Ürün Portföyü</h2>

            <p className="panel-description">
              Ürünlerinizi görüntüleyin ve
              stok işlemlerini yönetin.
            </p>

            <div className="toolbar">

              <input
                className="search-input"
                placeholder="Ürün adı veya ürün kodu ile ara..."
                value={search}
                onChange={event =>
                  setSearch(event.target.value)
                }
              />

              <select
                className="search-input"
                style={{
                  flex: 'none',
                  minWidth: 150
                }}
                value={filter}
                onChange={event =>
                  setFilter(event.target.value)
                }
              >
                <option value="all">
                  Tüm ürünler
                </option>

                <option value="custom">
                  Ürünlerim
                </option>

                <option value="reference">
                  Örnek ürünler
                </option>
              </select>

            </div>

            {loading ? (
              <div className="loading-state">
                Ürünler yükleniyor...
              </div>
            ) : filteredMedicines.length === 0 ? (
              <div className="empty-state">
                {error
                  ? 'Ürün listesi görüntülenemedi.'
                  : 'Görüntülenecek ürün bulunamadı.'}
              </div>
            ) : (
              <div className="table-wrapper">

                <table className="data-table">

                  <thead>
                    <tr>
                      <th>Ürün adı</th>
                      <th>Ürün türü</th>
                      <th>Günlük talep</th>
                      <th>Tedarik</th>
                      <th>Raf ömrü</th>
                      <th>Birim maliyet</th>
                      <th>İşlemler</th>
                    </tr>
                  </thead>

                  <tbody>

                    {filteredMedicines.map(item => (
                      <tr key={item.id}>

                        <td>
                          <strong>
                            {item.name}
                          </strong>

                          <div
                            className="muted"
                            style={{
                              fontSize: 11,
                              marginTop: 5,
                              maxWidth: 190,
                              overflow: 'hidden',
                              textOverflow: 'ellipsis'
                            }}
                            title={item.skuId}
                          >
                            {item.skuId}
                          </div>
                        </td>

                        <td>
                          <span
                            className={`badge ${
                              item.isReferenceProduct
                                ? 'badge-neutral'
                                : 'badge-success'
                            }`}
                          >
                            {item.isReferenceProduct
                              ? 'Örnek ürün'
                              : 'Kullanıcı ürünü'}
                          </span>
                        </td>

                        <td>
                          {formatNumber(
                            item.meanDailyDemand
                          )} adet
                        </td>

                        <td>
                          {item.nominalLeadTime} gün
                        </td>

                        <td>
                          {item.shelfLifeDays} gün
                        </td>

                        <td>
                          {formatNumber(
                            item.unitPurchaseCost
                          )}
                        </td>

                        <td>
                          <div className="actions">

                            <button
                              className="btn btn-secondary btn-small"
                              onClick={() =>
                                onOpenInventory(item.id)
                              }
                            >
                              Stok
                            </button>

                            <button
                              className="btn btn-primary btn-small"
                              onClick={() =>
                                onOpenPlanning(item.id)
                              }
                            >
                              Planla
                            </button>

                            {!item.isReferenceProduct && (
                              <>
                                <button
                                  className="btn btn-secondary btn-small"
                                  disabled={saving}
                                  onClick={() =>
                                    openEditForm(item)
                                  }
                                >
                                  Düzenle
                                </button>

                                <button
                                  className="btn btn-danger btn-small"
                                  disabled={saving}
                                  onClick={() =>
                                    removeMedicine(item)
                                  }
                                >
                                  Sil
                                </button>
                              </>
                            )}

                          </div>
                        </td>

                      </tr>
                    ))}

                  </tbody>

                </table>

              </div>
            )}

          </section>

          <div className="alert alert-info">
            Örnek ürünler hazır planlama verileri
            içerir ve değiştirilemez. Kendi ürünlerinizi
            oluşturarak ürün ve stok bilgilerini
            düzenleyebilirsiniz.
          </div>

        </>
      )}
    </>
  )
}

export default Products