import { useEffect, useState } from 'react'
import './App.css'

import Dashboard from './Dashboard'
import Products from './Products'
import Inventory from './Inventory'
import Planning from './Planning'
import Reports from './Reports'

// Navigasyon menüsündeki sayfaları tanımlar.
const pages = [
  {
    id: 'dashboard',
    label: 'Genel Bakış'
  },
  {
    id: 'products',
    label: 'Ürünler'
  },
  {
    id: 'inventory',
    label: 'Stok Yönetimi'
  },
  {
    id: 'planning',
    label: 'Stok Planlama'
  },
  {
    id: 'reports',
    label: 'Raporlar'
  }
]

// Harici ikon kütüphanesi gerektirmeyen SVG ikonları.
function Icon({ name }) {
  const paths = {
    dashboard: (
      <>
        <rect x="3" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" />
        <rect x="14" y="14" width="7" height="7" rx="1" />
      </>
    ),

    products: (
      <>
        <path d="M21 8 12 3 3 8v8l9 5 9-5z" />
        <path d="m3 8 9 5 9-5" />
        <path d="M12 13v8" />
        <path d="m7.5 5.5 9 5" />
      </>
    ),

    inventory: (
      <>
        <path d="m12 3 9 5-9 5-9-5z" />
        <path d="m3 12 9 5 9-5" />
        <path d="m3 16 9 5 9-5" />
      </>
    ),

    planning: (
      <>
        <rect x="3" y="5" width="18" height="16" rx="2" />
        <path d="M16 3v4M8 3v4M3 10h18" />
        <path d="m8 15 3 3 5-5" />
      </>
    ),

    reports: (
      <>
        <path d="M3 3v18h18" />
        <path d="M8 16v-5M13 16V6M18 16v-8" />
      </>
    )
  }

  return (
    <svg
      className="nav-icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  )
}

// Uygulamanın marka simgesi.
function BrandLogo() {
  return (
    <div className="brand-logo">
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="white"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path
          d="M6 18a5 5 0 0 1 0-7l5-5
             a5 5 0 0 1 7 7l-5 5
             a5 5 0 0 1-7 0Z"
        />
        <path d="m9 9 6 6" />
      </svg>
    </div>
  )
}

function App() {
  const [activePage, setActivePage] = useState('dashboard')
  const [apiStatus, setApiStatus] = useState('checking')

  const [selectedMedicineId, setSelectedMedicineId] =
    useState(null)

  const [selectedReportId, setSelectedReportId] =
    useState(null)

  // Backend bağlantısının durumunu kontrol eder.
  useEffect(() => {
    const controller = new AbortController()

    async function checkConnection() {
      try {
        const response = await fetch(
          '/api/analysis/health',
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error('API connection failed')
        }

        const data = await response.json()

        setApiStatus(
          data.status === 'healthy'
            ? 'connected'
            : 'error'
        )
      } catch (error) {
        if (error.name !== 'AbortError') {
          setApiStatus('error')
        }
      }
    }

    checkConnection()

    return () => controller.abort()
  }, [])

  const statusText = {
    checking: 'Bağlantı kontrol ediliyor',
    connected: 'Sistem çevrimiçi',
    error: 'Bağlantı kesildi'
  }

  // Menü üzerinden sayfa geçişlerini yönetir.
  function navigate(pageId) {
    setActivePage(pageId)
    window.scrollTo(0, 0)
  }

  // Seçilen ürünün stok kayıtlarını açar.
  function openInventory(medicineId) {
    setSelectedMedicineId(medicineId)
    navigate('inventory')
  }

  // Seçilen ürün için stok planlamasını açar.
  function openPlanning(medicineId = null) {
    setSelectedMedicineId(medicineId)
    navigate('planning')
  }

  // Tamamlanan veya geçmiş bir planlama raporunu açar.
  function openReport(reportId) {
    setSelectedReportId(reportId)
    navigate('reports')
  }

  // Aktif sayfaya ait bileşeni döndürür.
  function renderPage() {
    switch (activePage) {
      case 'dashboard':
        return (
          <Dashboard
            onNavigate={navigate}
            onOpenPlanning={openPlanning}
            onOpenReport={openReport}
          />
        )

      case 'products':
        return (
          <Products
            onOpenInventory={openInventory}
            onOpenPlanning={openPlanning}
          />
        )

      case 'inventory':
        return (
          <Inventory
            medicineId={selectedMedicineId}
            onOpenPlanning={openPlanning}
          />
        )

      case 'planning':
        return (
          <Planning
            medicineId={selectedMedicineId}
            onCompleted={openReport}
          />
        )

      case 'reports':
        return (
          <Reports
            reportId={selectedReportId}
            onOpenPlanning={openPlanning}
          />
        )

      default:
        return null
    }
  }

  const currentPage = pages.find(
    page => page.id === activePage
  )

  return (
    <div className="app-layout">

      <aside className="sidebar">

        <div className="brand">
          <BrandLogo />

          <div>
            <div className="brand-name">
              MİSS
            </div>

            <div className="brand-description">
              Miatlı İlaç Stok Sistemi
            </div>
          </div>
        </div>

        <div className="nav-heading">
          ÇALIŞMA ALANI
        </div>

        <nav
          className="navigation"
          aria-label="Ana navigasyon"
        >
          {pages.map(page => (
            <button
              key={page.id}
              className={
                activePage === page.id
                  ? 'nav-button active'
                  : 'nav-button'
              }
              aria-current={
                activePage === page.id
                  ? 'page'
                  : undefined
              }
              onClick={() => {
                if (
                  page.id === 'inventory' ||
                  page.id === 'planning'
                ) {
                  setSelectedMedicineId(null)
                }

                if (page.id === 'reports') {
                  setSelectedReportId(null)
                }

                navigate(page.id)
              }}
            >
              <Icon name={page.id} />
              {page.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">

          <div className="system-status">
            <span
              className={`status-dot ${apiStatus}`}
            />

            {statusText[apiStatus]}
          </div>

          <p>MİSS v1.0</p>

        </div>

      </aside>

      <main className="main-area">

        <header className="topbar">

          <div className="breadcrumb">
            <span>Çalışma Alanı</span>

            <span>/</span>

            <span className="breadcrumb-current">
              {currentPage?.label}
            </span>
          </div>

          <div className="topbar-label">
            Stok Planlama ve Yönetimi
          </div>

        </header>

        <div className="page-content">
          {renderPage()}
        </div>

      </main>

    </div>
  )
}

export default App