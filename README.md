
# İlaç Talep Tahmini ve Son Kullanma Tarihi Duyarlı Stok Optimizasyonu

## MİSS — Miatlı İlaç Stok Sistemi

**TÜBİTAK 2209-A Üniversite Öğrencileri Araştırma Projesi**

## Proje Ekibi

- Ebrar Furat
- Esra Sancaklı

## 1. Projenin Amacı

Bu projenin amacı, farklı ilaç talep tahmin yöntemlerinin son kullanma tarihi duyarlı stok optimizasyonu üzerindeki etkilerini araştırmaktır.

Talep tahmini, stok optimizasyonu ve envanter simülasyonu yöntemleri bir araya getirilerek ilaç stoklarının maliyet, hizmet seviyesi, karşılanamayan talep ve miat kaynaklı kayıplar açısından değerlendirilmesi hedeflenmiştir.

Bilimsel araştırmanın yanı sıra geliştirilen yöntemlerin kullanıcılar tarafından uygulanabilmesini sağlayan MİSS isimli bir karar destek uygulaması geliştirilmiştir.

## 2. Araştırma Problemi

İlaç stoklarının yönetiminde aşağıdaki problemler ele alınmaktadır:

- Belirsiz ve değişken ilaç talebi
- Son kullanma tarihi kaynaklı ürün kayıpları
- Yetersiz stok nedeniyle karşılanamayan talep
- Fazla stok bulundurmaktan kaynaklanan maliyetler
- Tedarik sürelerindeki değişiklikler
- Uygun sipariş miktarı ve zamanının belirlenmesi

Proje kapsamında talep tahmin performansının stok yönetimi üzerindeki etkileri karşılaştırmalı olarak incelenmektedir.

## 3. Bilimsel Metodoloji

### 3.1. Veri Seti

Araştırmada gerçek hasta veya eczane kayıtları yerine Gamma-Poisson yaklaşımıyla oluşturulan sentetik ilaç talep verileri kullanılmıştır.

Deney tasarımının temel özellikleri:

| Parametre | Değer |
|---|---|
| Ürün sayısı | 20 |
| Deney senaryosu | 4 |
| Tekrar sayısı | 30 |
| Temel tahmin ufku | 14 gün |
| Veri sıklığı | Günlük |
| Veri dönemi | 2023–2025 |
| Simülasyon dönemi | 2025 |

Veri seti farklı talep profillerine, maliyet yapılarına, tedarik sürelerine, raf ömürlerine ve kritik stok seviyelerine sahip ürünleri kapsamaktadır.

### 3.2. Veri Ayrımı

Zamansal veri sızıntısını önlemek amacıyla eğitim, doğrulama ve test dönemleri kronolojik olarak ayrılmıştır.

| Veri bölümü | Başlangıç | Bitiş |
|---|---|---|
| Eğitim | 01.01.2023 | 30.06.2024 |
| Doğrulama | 01.07.2024 | 31.12.2024 |
| Test | 01.01.2025 | 31.12.2025 |

### 3.3. Talep Tahmin Yöntemleri

Nihai deneylerde aşağıdaki yöntemler kullanılmıştır:

- SMA — Simple Moving Average
- ARIMA — AutoRegressive Integrated Moving Average
- XGBoost — Extreme Gradient Boosting

Talep tahmin performansı aşağıdaki ölçütlerle değerlendirilmiştir:

- MAE — Mean Absolute Error
- RMSE — Root Mean Squared Error
- MASE — Mean Absolute Scaled Error

LSTM başlangıçta alternatif bir yöntem olarak değerlendirilmiş ancak nihai deney kapsamına dahil edilmemiştir.

### 3.4. Stok Yönetimi

Stok simülasyonunda FEFO (First Expired, First Out) yaklaşımı uygulanmıştır.

Bu yaklaşımda son kullanma tarihi en yakın olan kullanılabilir ürün lotlarına tüketim önceliği verilmektedir.

Ürünler lot bazında takip edilerek aşağıdaki bilgiler değerlendirilmektedir:

- Stok miktarı
- Stok giriş tarihi
- Son kullanma tarihi
- Günlük talep
- Karşılanan talep
- Karşılanamayan talep
- Miadı dolan ürün miktarı
- Bekleyen siparişler
- Minimum stok seviyesi

### 3.5. Stok Politikaları

İki farklı stok politikası karşılaştırılmıştır.

#### Standart Stok Politikası — Simple Reorder

Belirlenen sipariş kurallarına ve stok parametrelerine göre sipariş kararları oluşturan karşılaştırma politikasıdır.

#### Optimize Edilmiş Stok Politikası — Weekly MIP

Karma Tamsayılı Programlama (Mixed Integer Programming) kullanılarak sipariş miktarlarının belirlenmesini sağlayan optimizasyon politikasıdır.

Google OR-Tools ve SCIP çözücüsü kullanılmıştır.

Optimizasyon kapsamında satın alma, sipariş, stok bulundurma, karşılanamayan talep, minimum stok eksikliği ve miat kaynaklı maliyetler değerlendirilmektedir.

Planlama kararları haftalık olarak güncellenmektedir.

## 4. Deney Senaryoları

| Senaryo | Açıklama |
|---|---|
| S1 | Normal koşullar |
| S2 | Yüksek talep |
| S3 | Tedarik gecikmesi |
| S4 | Kısa raf ömrü |

Farklı çalışma koşullarında tahmin yöntemlerinin ve stok politikalarının performansları değerlendirilmiştir.

## 5. Bilimsel Deney Sonuçları

Araştırma kapsamında:

- 7.200 MIP simülasyonu
- 2.400 standart stok politikası simülasyonu
- Toplam 9.600 stok simülasyonu
- 3.504.000 günlük simülasyon kaydı
- 381.600 MIP planlama işlemi

gerçekleştirilmiştir.

### 5.1. Talep Tahmin Performansı

Doğrulama veri setinde elde edilen sonuçlar:

| Model | MAE | RMSE | MASE |
|---|---:|---:|---:|
| SMA | 7.2888 | 13.4132 | 0.7594 |
| ARIMA | 7.2237 | 13.2022 | 0.7517 |
| XGBoost | 7.3618 | 13.6325 | 0.7657 |

ARIMA, doğrulama döneminde üç değerlendirme ölçütünde de en düşük hata değerlerini elde etmiştir.

Test senaryolarında ARIMA genel olarak güçlü tahmin performansı gösterirken yüksek talep senaryosunda XGBoost, MAE ve MASE açısından daha başarılı sonuçlar vermiştir.

### 5.2. Optimizasyon Performansı

| Çözücü durumu | Planlama sayısı | Oran |
|---|---:|---:|
| Optimal | 380.295 | %99,658 |
| Feasible | 1.305 | %0,342 |
| Toplam | 381.600 | %100 |

Ortalama optimalite boşluğu yaklaşık %0,0149 olarak hesaplanmıştır.

### 5.3. Stok Politikalarının Karşılaştırılması

Deney sonuçları, daha düşük tahmin hatasının her zaman daha düşük stok maliyeti anlamına gelmediğini göstermiştir.

ARIMA tabanlı stok politikası karşılaştırmalarında standart stok politikası toplam maliyet ve hizmet seviyesi açısından avantaj sağlamıştır.

Bununla birlikte kısa raf ömrü senaryosunda MIP yaklaşımı, miadı dolan ürün miktarını standart stok politikasına kıyasla yaklaşık %95,92 oranında azaltmıştır.

Sonuçlar, stok politikalarının yalnızca toplam maliyet üzerinden değil, hizmet seviyesi ve miat kaynaklı kayıplar gibi farklı performans ölçütleriyle birlikte değerlendirilmesi gerektiğini göstermektedir.

### 5.4. İstatistiksel Değerlendirme

Deney sonuçlarının değerlendirilmesinde Wilcoxon işaretli sıralar testi ve Holm çoklu karşılaştırma düzeltmesi kullanılmıştır.

Hipotezler, tanımlanan değerlendirme ölçütleri ve deneysel sonuçlar doğrultusunda incelenmiştir.

## 6. MİSS — Miatlı İlaç Stok Sistemi

MİSS, araştırma kapsamında geliştirilen talep tahmini, stok optimizasyonu ve simülasyon yöntemlerini kullanıcı dostu bir arayüz üzerinden çalıştırmayı sağlayan yerel bir karar destek uygulamasıdır.

Uygulama beş temel panelden oluşmaktadır.

### 6.1. Genel Bakış

- Sistem durumunun görüntülenmesi
- Toplam ürün sayısı
- Örnek ve kullanıcı ürünlerinin takibi
- Tamamlanan planlama sayısı
- Son planlama sonuçlarının görüntülenmesi

### 6.2. Ürünler

- Yeni ürün oluşturma
- Ürün parametrelerini düzenleme
- Ürün arama ve filtreleme
- Kullanıcı ürünlerini aktif listeden kaldırma
- Örnek ürünlerin görüntülenmesi

Bilimsel deneylerin tekrar kullanılabilirliğini korumak amacıyla örnek ürünlerin değiştirilmesine veya silinmesine izin verilmemektedir.

Kullanıcı ürünlerinde Soft Delete yaklaşımı uygulanmaktadır. Böylece aktif ürün listesinden kaldırılan ürünlerin geçmiş planlama kayıtları korunmaktadır.

### 6.3. Stok Yönetimi

- Senaryo bazlı başlangıç stoku tanımlama
- Lot ekleme, düzenleme ve silme
- Son kullanma tarihi takibi
- Toplam stok miktarının görüntülenmesi
- Yakın miatlı stokların görüntülenmesi
- FEFO sıralamasının görüntülenmesi

### 6.4. Stok Planlama

- Ürün seçimi
- Deney senaryosu seçimi
- Simülasyon süresinin belirlenmesi
- Tekrar numarasının belirlenmesi
- Talep tahmini
- Stok optimizasyonu
- Envanter simülasyonu
- Stok politikalarının karşılaştırılması

### 6.5. Raporlar

- Geçmiş planlama kayıtlarının görüntülenmesi
- Talep tahmin grafikleri
- Günlük stok hareketleri
- Sipariş miktarları
- Maliyet karşılaştırmaları
- Hizmet seviyesi karşılaştırmaları
- Miat kaynaklı kayıplar
- Optimizasyon performansı

Planlama sonuçları SQLite veritabanında kalıcı olarak saklanmaktadır.

## 7. Sistem Mimarisi

Uygulama katmanlı ve modüler bir mimariye sahiptir.

```text
Windows Masaüstü Kısayolu
           |
           v
  MİSS Otomatik Başlatıcı
           |
           v
    ASP.NET Core Web API
       /           \
      v             v
React Arayüzü    Python Analiz Modülü
                     |
                     v
              Talep Tahmini
              MIP Optimizasyonu
              FEFO Simülasyonu

    ASP.NET Core Web API
           |
           v
     Entity Framework Core
           |
           v
      SQLite Veritabanı
```

### Frontend

React ile geliştirilen kullanıcı arayüzü ürün yönetimi, stok yönetimi, planlama ve raporlama işlemlerini gerçekleştirmektedir.

### Backend

ASP.NET Core Web API, kullanıcı isteklerini işleyerek veri doğrulama, iş kuralları, veritabanı işlemleri ve Python entegrasyonunu yönetmektedir.

### Analiz Katmanı

Python analiz modülü sentetik veri üretimi, talep tahmini, stok optimizasyonu ve simülasyon işlemlerini gerçekleştirmektedir.

ASP.NET Core ile Python arasındaki veri aktarımı JSON formatında sağlanmaktadır.

### Veritabanı

SQLite ve Entity Framework Core kullanılarak ürünler, stok lotları, senaryolar ve analiz sonuçları saklanmaktadır.

### Dağıtım

React uygulamasının production çıktısı ASP.NET Core üzerinden sunulmaktadır.

Uygulamanın çalıştırılması için ayrı bir Vite geliştirme sunucusu gerekmemektedir.

## 8. Kullanılan Teknolojiler

| Teknoloji | Kullanım amacı |
|---|---|
| Python 3.10 | Veri analizi ve bilimsel hesaplamalar |
| NumPy | Sayısal işlemler |
| Pandas | Veri işleme |
| Statsmodels | ARIMA tahmin modeli |
| XGBoost | Makine öğrenmesi |
| Google OR-Tools | MIP optimizasyonu |
| SCIP | Optimizasyon çözücüsü |
| SciPy | İstatistiksel analiz |
| ASP.NET Core 10 | Backend ve Web API |
| Entity Framework Core 10 | Veritabanı erişimi |
| SQLite | Kalıcı veri saklama |
| React | Kullanıcı arayüzü |
| Vite | Frontend geliştirme ve derleme |
| Recharts | Veri görselleştirme |
| PowerShell | Otomatik başlatma ve masaüstü entegrasyonu |
| Git | Sürüm kontrolü |

## 9. Proje Klasör Yapısı

```text
Tubitak/
|
|-- configs/
|-- data/
|-- docs/
|-- experiments/
|-- notebooks/
|-- results/
|-- scripts/
|-- src/
|   |-- analytics/
|   |-- backend/
|   |   |-- Tubitak.Api/
|   |-- frontend/
|-- tests/
|
|-- .gitignore
|-- requirements.txt
|-- README.md
|-- Start-MISS.ps1
|-- Create-MISS-Shortcut.ps1
```

| Klasör | Açıklama |
|---|---|
| configs | Deney ve sistem yapılandırmaları |
| data | Araştırmada kullanılan veri dosyaları |
| docs | Proje dokümantasyonu |
| experiments | Bilimsel deney çalışmaları |
| notebooks | Araştırma ve analiz notebook dosyaları |
| results | Bilimsel deney sonuçları |
| scripts | Yardımcı çalıştırma betikleri |
| src/analytics | Python analiz modülü |
| src/backend | ASP.NET Core backend |
| src/frontend | React kullanıcı arayüzü |
| tests | Yazılım testleri |

## 10. Sistem Gereksinimleri

- Windows işletim sistemi
- Python 3.10
- .NET 10 SDK
- Node.js ve npm
- Google Chrome (önerilen)

Uygulama yerel olarak çalışmaktadır. Çalışma zamanında herhangi bir ücretli servis veya bulut hizmetine ihtiyaç duymamaktadır.

Bağımlılıkların ilk kurulumu için internet bağlantısı gerekebilir.

## 11. Kurulum

Aşağıdaki komutlar Windows CMD üzerinden proje ana dizininde çalıştırılmalıdır.

### 11.1. Python Ortamının Hazırlanması

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 11.2. Backend Bağımlılıklarının Kurulması

```cmd
dotnet restore src\backend\Tubitak.Api\Tubitak.Api.csproj
```

### 11.3. Veritabanı Migration İşlemleri

EF Core komut satırı aracı kurulu değilse:

```cmd
dotnet tool install --global dotnet-ef --version 10.0.16
```

Veritabanı şemasını oluşturmak veya güncellemek için:

```cmd
dotnet ef database update --project src\backend\Tubitak.Api\Tubitak.Api.csproj
```

Örnek ürünler ve araştırma verileri için proje kapsamında hazırlanan veri dosyaları ve mevcut veritabanı kullanılmalıdır.

Mevcut veritabanı üzerinde değişiklik yapılmadan önce yedek alınması önerilir.

### 11.4. Frontend Bağımlılıklarının Kurulması

```cmd
cd src\frontend
npm ci
npm run build
cd ..\..
```

Frontend çıktısının backend içerisine aktarılması:

```cmd
xcopy src\frontend\dist\* src\backend\Tubitak.Api\wwwroot\ /E /I /Y
```

## 12. Uygulamanın Çalıştırılması

### 12.1. Masaüstü Kısayolu Oluşturma

Proje ana dizininde aşağıdaki komut bir kez çalıştırılır:

```cmd
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\Create-MISS-Shortcut.ps1"
```

Windows masaüstünde MİSS isimli bir kısayol oluşturulur.

### 12.2. Masaüstünden Çalıştırma

Masaüstündeki MİSS simgesine çift tıklanması yeterlidir.

Otomatik başlatıcı:

1. Backend'in çalışıp çalışmadığını kontrol eder.
2. Gerekiyorsa ASP.NET Core sunucusunu başlatır.
3. Sağlık kontrolünün başarılı olmasını bekler.
4. Kullanıcı arayüzünü açar.

Chrome kuruluysa uygulama adres çubuğu ve tarayıcı sekmeleri olmadan bağımsız pencere görünümünde açılır.

VS Code veya ayrı bir Vite sunucusu çalıştırılması gerekmez.

Uygulama penceresi kapatıldığında backend çalışmaya devam eder.

Proje klasörünün konumu değiştirilirse masaüstü kısayolu yeniden oluşturulmalıdır.

### 12.3. Manuel Çalıştırma

```cmd
dotnet run --project src\backend\Tubitak.Api\Tubitak.Api.csproj --no-launch-profile --urls http://localhost:5080
```

Uygulama adresi:

http://localhost:5080/

Backend sağlık kontrolü:

http://localhost:5080/api/analysis/health

### 12.4. Başlatma Hataları

Otomatik başlatma sırasında oluşturulan kayıt dosyaları:

```text
.miss/backend.log
.miss/backend-error.log
```

## 13. Kullanım Senaryosu

1. MİSS uygulamasını aç.
2. Ürünler panelinden mevcut bir ürünü seç veya yeni ürün oluştur.
3. Stok Yönetimi panelinden başlangıç stok lotlarını tanımla.
4. Stok Planlama panelinden ürün ve senaryo seç.
5. Simülasyon süresini ve tekrar numarasını belirle.
6. Planlama işlemini başlat.
7. Standart ve optimize edilmiş stok politikalarının sonuçlarını karşılaştır.
8. Raporlar panelinden geçmiş analizlere eriş.

## 14. Veri Bütünlüğü

Uygulamada veri bütünlüğünü korumak amacıyla:

- Kullanıcı girdileri doğrulanmaktadır.
- Negatif stok miktarları engellenmektedir.
- Tekrarlanan lot kimlikleri kontrol edilmektedir.
- Geçersiz tarih aralıkları engellenmektedir.
- Veritabanı ilişkileri yabancı anahtarlar ile korunmaktadır.
- Referans ürünlerin değiştirilmesi engellenmektedir.
- Soft Delete ile geçmiş analiz kayıtları korunmaktadır.
- Analiz sonuçları kalıcı olarak saklanmaktadır.
- Eş zamanlı Python analizlerinin çalışması sınırlandırılmaktadır.

## 15. Test ve Doğrulama

Geliştirme sürecinde aşağıdaki işlemler kontrol edilmiştir:

- Ürün oluşturma, listeleme, düzenleme ve silme
- Stok lotu oluşturma, düzenleme ve silme
- Referans veri koruması
- Python ve ASP.NET Core entegrasyonu
- Talep tahmini ve stok optimizasyonu
- Analiz sonuçlarının veritabanına kaydedilmesi
- Geçmiş raporların görüntülenmesi
- Stok ve talep dengesi hesaplamaları
- Soft Delete sonrası raporların korunması
- Frontend production derlemesi
- Backend ve frontend entegrasyonu
- Otomatik uygulama başlatma
- Windows masaüstü kısayolu

## 16. Sınırlılıklar

- Bilimsel deneylerde sentetik talep verileri kullanılmıştır.
- Gerçek eczane veya hastane verileriyle saha doğrulaması gerçekleştirilmemiştir.
- Bilimsel deneylerde kullanılan simülasyon dönemi 2025 yılıdır.
- Standart stok politikası ve MIP farklı karar mekanizmalarına ve planlama yapılarına sahiptir.
- MIP yaklaşımının bütün senaryolarda maliyet ve hizmet seviyesi üstünlüğü bulunmamaktadır.
- LSTM nihai deney kapsamına dahil edilmemiştir.
- Kullanıcı tarafından oluşturulan ürünler için yapılan analizler, kontrollü bilimsel deneylerden ayrı değerlendirilmelidir.
- Uygulama yerel ve tek kullanıcılı çalışma amacıyla geliştirilmiştir.
- Otomatik başlatıcı bağımsız bir Windows kurulum paketi değildir ve mevcut proje ortamına ihtiyaç duymaktadır.

MİSS, gerçek ilaç tedarik kararlarının doğrudan uygulanması için doğrulanmış bir ticari stok yönetim sistemi değil, araştırma ve karar destek amaçlı bir yazılım prototipidir.

## 17. Sonuç

Bu proje kapsamında ilaç talep tahmini, miat duyarlı stok optimizasyonu ve FEFO envanter simülasyonu bütünleşik olarak ele alınmıştır.

Farklı tahmin yöntemleri ve stok politikaları kontrollü deney koşullarında karşılaştırılmış, sonuçlar istatistiksel yöntemlerle değerlendirilmiştir.

Araştırmada geliştirilen yöntemler MİSS uygulaması aracılığıyla kullanıcıların ürün ve stok parametrelerini tanımlayabildiği, planlama işlemlerini gerçekleştirebildiği ve sonuçları karşılaştırmalı olarak inceleyebildiği bir karar destek sistemine dönüştürülmüştür.
