# MİSS — Miatlı İlaç Stok Sistemi

**İlaç Talep Tahmini ve Son Kullanma Tarihi Duyarlı Stok Optimizasyonu**

Akademik araştırma ve karar destek sistemi prototipi

![Python](https://img.shields.io/badge/Python-3.10-3776AB)
![ASP.NET Core](https://img.shields.io/badge/ASP.NET_Core-10-512BD4)
![React](https://img.shields.io/badge/React-Frontend-61DAFB)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57)
![OR-Tools](https://img.shields.io/badge/OR--Tools-SCIP-4285F4)

## Proje Hakkında

MİSS, farklı ilaç talep tahmin yöntemlerinin miat duyarlı stok optimizasyonu üzerindeki etkilerini araştıran ve geliştirilen yöntemleri yerel bir karar destek uygulamasında bir araya getiren akademik bir çalışmadır.

Araştırmada belirsiz talep, değişken tedarik süreleri, son kullanma tarihi kaynaklı kayıplar, yetersiz stok ve fazla stok maliyetleri ele alınmıştır. Tahmin modelleri ve stok politikaları; toplam maliyet, hizmet seviyesi, karşılanamayan talep ve miat kaybı açısından karşılaştırılmıştır.

MİSS, sentetik ilaç talep verileriyle geliştirilen,
araştırma ve karar destek amaçlı bir yazılım prototipidir.

## Proje Ekibi

- Ebrar Furat
- Esra Sancaklı

## Bilimsel Metodoloji

### Veri Seti ve Deney Tasarımı

Gerçek hasta veya eczane kayıtları yerine Gamma–Poisson yaklaşımıyla oluşturulan sentetik günlük ilaç talep verileri kullanılmıştır.

| Parametre | Değer |
|---|---|
| Ürün sayısı | 20 |
| Talep profili | Düzenli, mevsimsel, dalgalı, aralıklı |
| Deney senaryosu | 4 |
| Bağımsız tekrar sayısı | 30 |
| Temel tahmin ufku | 14 gün |
| Veri sıklığı | Günlük |
| Veri dönemi | 2023–2025 |
| Nihai simülasyon dönemi | 2025 |

Ürünler farklı talep, tedarik süresi, raf ömrü, maliyet, kritiklik ve minimum stok parametrelerine sahiptir. Tekrarlanabilirlik için sabit rastgele tohumlar kullanılmıştır.

Eğitim, doğrulama ve bağımsız test dönemleri kronolojik olarak ayrılmış; test verileri model ve politika parametrelerinin seçiminde kullanılmamıştır.

### Talep Tahmini

SMA (Simple Moving Average), ARIMA ve XGBoost tahmin modelleri karşılaştırılmıştır.

Modeller genişleyen pencere ve rolling-origin yaklaşımıyla değerlendirilmiştir. Temel tahmin ufku 14 gün, ilerleme adımı 7 gündür.

Tahmin performansı MAE, RMSE ve MASE metrikleriyle ölçülmüştür.

### Stok Yönetimi ve Optimizasyon

Lot bazlı stok simülasyonunda FEFO (First Expire, First Out) yaklaşımı kullanılmıştır. Son kullanma tarihi en yakın kullanılabilir lot, tüketimde önceliklidir.

İki stok politikası karşılaştırılmıştır:

| Politika | Açıklama |
|---|---|
| Simple Reorder | Doğrulama döneminde belirlenen parametrelerle çalışan, günlük stok durumuna göre sipariş kararı veren referans politika. |
| Weekly MIP | Karma Tamsayılı Programlama ile günlük sipariş miktarlarını planlayan ve her yedi günde bir yeniden çözülen miat duyarlı optimizasyon politikası. |

MIP modeli Google OR-Tools ve SCIP çözücüsüyle geliştirilmiştir. Satın alma, sipariş, stok tutma, karşılanamayan talep, minimum stok eksikliği ve imha maliyetleri dikkate alınmıştır.

Hesaplama yükünü azaltmak için günlük MIP modelinden haftalık yuvarlanan planlamaya geçilmiştir. Günlük talep, teslimat, stok ve miat kontrolleri ile lot bazlı FEFO simülasyonu korunmuştur.

### Deney Senaryoları

| Senaryo | Operasyonel koşul |
|---|---|
| S1 | Normal koşullar |
| S2 | Ani talep artışı |
| S3 | Uzun tedarik süresi |
| S4 | Kısa raf ömrü |

## Deneysel Sonuçlar

| Gösterge | Sonuç |
|---|---:|
| MIP stok simülasyonu | 7.200 |
| Simple Reorder stok simülasyonu | 2.400 |
| Toplam stok simülasyonu | 9.600 |
| Günlük simülasyon kaydı | 3.504.000 |
| MIP planlama işlemi | 381.600 |


### Talep Tahmin Performansı

Doğrulama dönemindeki sonuçlar:

| Model | MAE | RMSE | MASE |
|---|---:|---:|---:|
| SMA | 7.2888 | 13.4132 | 0.7594 |
| ARIMA | **7.2237** | **13.2022** | **0.7517** |
| XGBoost | 7.3618 | 13.6325 | 0.7657 |

ARIMA, doğrulama döneminde üç hata metriğinde de en düşük değerleri elde etmiştir. Bu nedenle ikinci deneydeki stok politikası karşılaştırmasının ortak tahmin temeli olarak seçilmiştir.

Bağımsız test döneminde yüksek talep senaryosunda XGBoost, MAE ve MASE açısından diğer modellerden daha düşük hata değerleri sağlamıştır.

### Optimizasyon Performansı

381.600 MIP planlama işleminin %99,658’i optimal, kalan %0,342’si uygulanabilir (feasible) çözümle tamamlanmıştır. Ortalama optimalite boşluğu yaklaşık %0,0149’dur.

### Öne Çıkan Bulgular

- Ortak Weekly MIP–FEFO yaklaşımı altında XGBoost, dört senaryoda da ortalama toplam maliyet ve hizmet seviyesi bakımından en iyi sonuçları sağlamıştır.
- ARIMA temelindeki politika karşılaştırmasında Simple Reorder, dört senaryoda da ortalama toplam maliyet ve hizmet seviyesi açısından Weekly MIP'ten daha iyi sonuç vermiştir.
- Kısa raf ömrü senaryosunda (S4), ARIMA temelli politika karşılaştırmasında Weekly MIP toplam miat kaybını 30 tekrar boyunca 98 birimden 4 birime düşürmüştür (**%95,92 azalma**).
- Daha düşük tahmin hatası her zaman daha düşük stok maliyeti anlamına gelmemektedir.

Sonuçlar, belirli bir politikanın bütün performans ölçütlerinde üstün kabul edilemeyeceğini göstermektedir. Politikaların farklı karar sıklıkları ve tahmin bilgisini farklı biçimde kullanmaları karşılaştırmanın yorumlanmasında dikkate alınmalıdır.

İstatistiksel karşılaştırmalarda Wilcoxon işaretli sıralar testi ve Holm çoklu karşılaştırma düzeltmesi kullanılmıştır.

## MİSS Uygulaması

MİSS, araştırma yöntemlerinin kullanıcı arayüzü üzerinden çalıştırılabildiği yerel bir karar destek prototipidir. Bilimsel deneylerde üç tahmin modeli kullanılmış; uygulamada talep tahmini için ARIMA, stok planlama için Simple Reorder ve Weekly MIP kullanılmıştır.

| Panel | İşlevler |
|---|---|
| Genel Bakış | Sistem durumu, ürün ve planlama sayıları, son analizler |
| Ürünler | Ürün oluşturma, düzenleme, arama, filtreleme ve aktif listeden kaldırma |
| Stok Yönetimi | Senaryo bazlı başlangıç stoku, lot yönetimi, miat takibi ve FEFO sıralaması |
| Stok Planlama | Ürün, senaryo, simülasyon süresi ve tekrar seçimi; tahmin ve stok politikası karşılaştırması |
| Raporlar | Geçmiş analizler, talep tahmini, stok hareketleri, sipariş, maliyet, hizmet seviyesi ve miat kaybı grafikleri |

Referans ürünlerin değiştirilmesi ve silinmesi engellenmiştir. Kullanıcı ürünlerinde Soft Delete uygulanır; geçmiş raporlar korunur. Planlama sonuçları SQLite veritabanında saklanır.

## Sistem Mimarisi

```mermaid
flowchart TD
    A["Windows masaüstü kısayolu"] --> B["PowerShell başlatıcı"]
    B --> C["ASP.NET Core Web API"]
    D["React kullanıcı arayüzü"] <-->|HTTP / JSON| C
    C <-->|JSON / stdin-stdout| E["Python analiz motoru"]
    C --> F["Entity Framework Core"]
    F --> G[("SQLite")]
    E --> H["ARIMA talep tahmini"]
    E --> I["Simple Reorder / Weekly MIP"]
    E --> J["FEFO stok simülasyonu"]
```

React uygulamasının production çıktısı ASP.NET Core üzerinden sunulur. Çalışma sırasında ayrı bir Vite geliştirme sunucusu gerekmez.

## Kullanılan Teknolojiler

| Katman | Teknolojiler |
|---|---|
| Bilimsel hesaplama | Python 3.10, NumPy, Pandas |
| Tahmin modelleri | Statsmodels, XGBoost |
| Optimizasyon | Google OR-Tools, SCIP |
| İstatistiksel analiz | SciPy |
| Backend | ASP.NET Core 10 |
| Veri erişimi | Entity Framework Core 10, SQLite |
| Frontend | React, Vite, Recharts |
| Yerel başlatma | PowerShell |

## Depo Yapısı

```text
MISS/
├── configs/
├── data/
├── notebooks/
├── results/
├── scripts/
├── src/
│   ├── analytics/
│   ├── backend/
│   │   └── Tubitak.Api/
│   └── frontend/
├── tests/
├── .gitignore
├── dotnet-tools.json
├── requirements.txt
├── Create-MISS-Shortcut.ps1
├── Start-MISS.ps1
└── README.md
```

### Araştırma Notebook'ları

Notebook'lar araştırma iş akışının sırasına göre numaralandırılmıştır.

| Notebook | İçerik |
|---|---|
| [01 — SKU Parameters](notebooks/01_sku_parameters.ipynb) | Sentetik ürün parametrelerinin oluşturulması |
| [02 — Demand Generation](notebooks/02_generate_demand.ipynb) | Talep serileri, deney senaryoları ve tedarik süreleri |
| [03 — Demand Forecasting](notebooks/03_demand_forecasting.ipynb) | Tahmin modelleri ve bağımsız test değerlendirmesi |
| [04 — FEFO Validation](notebooks/04_fefo_validation.ipynb) | FEFO tüketim mekanizmasının doğrulanması |
| [05 — Inventory Simulation](notebooks/05_inventory_simulation.ipynb) | MIP optimizasyonu, kalibrasyon ve simülasyon |
| [06 — Final Results](notebooks/06_final_results.ipynb) | Nihai MIP deney sonuçlarının birleştirilmesi |
| [07 — Experimental Analysis](notebooks/07_experimental_analysis.ipynb) | Tahmin modellerinin stok performansına etkisi |
| [08 — Policy Comparison](notebooks/08_policy_comparison.ipynb) | Stok politikalarının karşılaştırılması |
| [09 — Research Evaluation](notebooks/09_research_evaluation.ipynb) | Araştırma hedeflerinin ve hipotezlerin değerlendirilmesi |

Büyük simülasyon çıktıları ve yerel çalışma dosyaları Git deposuna dahil edilmemektedir. Bu nedenle araştırma notebook'larının tamamının temiz bir klondan doğrudan çalıştırılabilmesi, gerekli deney çıktılarının yeniden üretilmesine veya temin edilmesine bağlıdır.

## Kurulum ve Çalıştırma

**Gereksinimler:** Windows, Python 3.10, .NET 10 SDK, Node.js ve npm. Google Chrome önerilir. İlk bağımlılık kurulumu internet bağlantısı gerektirebilir.

Aşağıdaki komutlar Windows CMD üzerinden proje ana dizininde çalıştırılır.

> **Not:** Kurulum adımları Windows geliştirme ortamını
> temel almaktadır. Temiz bir ortamda kurulum henüz
> doğrulanmamıştır.

### 1. Python ortamı

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Backend

```cmd
dotnet restore src\backend\Tubitak.Api\Tubitak.Api.csproj
```

### 3. Veritabanı

EF Core komut satırı aracı kurulu değilse, uyumlu sürüm kurulmalıdır. Mevcut geliştirme ortamında kullanılan komut:

```cmd
dotnet tool install --global dotnet-ef --version 10.0.16
```

Veritabanı şemasını oluşturmak veya güncellemek için:

```cmd
dotnet ef database update --project src\backend\Tubitak.Api\Tubitak.Api.csproj
```

Yerel SQLite veritabanı Git deposuna dahil edilmez. Migration işlemi şemayı oluşturur; örnek ürünlerin ve referans verilerin hazırlanması ayrıca gerekli olabilir. Mevcut veritabanında değişiklik yapılmadan önce yedek alınmalıdır.

### 4. Frontend

```cmd
cd src\frontend
npm ci
npm run build
cd ..\..
xcopy src\frontend\dist\* src\backend\Tubitak.Api\wwwroot\ /E /I /Y
```

### 5. Manuel çalıştırma

```cmd
dotnet run --project src\backend\Tubitak.Api\Tubitak.Api.csproj --no-launch-profile --urls http://localhost:5080
```

Uygulama: [http://localhost:5080/](http://localhost:5080/)

### 6. Masaüstü kısayolu (isteğe bağlı)

Kurulum tamamlandıktan sonra proje ana dizininde:

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\Create-MISS-Shortcut.ps1"
```

Oluşturulan MİSS kısayolu backend’i gerektiğinde başlatır ve arayüzü açar. VS Code veya ayrı bir Vite sunucusu gerekmez. Uygulama penceresi kapatıldığında backend çalışmaya devam edebilir.

## Test ve Veri Bütünlüğü

Ürün ve lot işlemleri, stok ve talep dengesi, Python–ASP.NET Core entegrasyonu, referans veri koruması, geçmiş raporların saklanması ve yerel başlatma işlemleri geliştirme ortamında kontrol edilmiştir. Kullanıcı girdileri doğrulanır; negatif stok, geçersiz tarihler ve tekrarlanan lot kimlikleri denetlenir.


