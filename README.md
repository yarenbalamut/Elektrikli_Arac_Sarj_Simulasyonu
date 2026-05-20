# ⚡ Elektrikli Araç Şarj İstasyonu Simülasyonu

SimPy tabanlı, gerçek zamanlı web dashboard'u ile elektrikli araç şarj istasyonu simülasyonu.

## 📋 Proje Hakkında

Bu proje, bir elektrikli araç şarj istasyonunun işleyişini simüle eder. AC ve DC şarj üniteleri, kuyruk yönetimi, saatlik yoğunluk senaryoları ve rezervasyon sistemi gibi gerçekçi parametrelerle çalışır.

## 🎯 Temel Özellikler

### 🔌 AC/DC Şarj Üniteleri
- **AC Şarj**: 7-24 kW güç aralığı, düşük maliyet (4.50 ₺/kWh), yavaş şarj
- **DC Şarj**: 50-350 kW güç aralığı, yüksek maliyet (8.75 ₺/kWh), hızlı şarj
- Her ünite bağımsız takip edilir (doluluk, ilerleme, servis sayısı)

### 🚗 Araç Tipleri ve Kapasiteler
| Araç Tipi | Batarya Kapasitesi (kWh) | Emoji |
|-----------|--------------------------|-------|
| Sedan     | 40 - 60                  | 🚗    |
| SUV       | 60 - 85                  | 🚙    |
| Ticari    | 80 - 100                 | 🚐    |
| Hatchback | 30 - 50                  | 🚗    |
| Pickup    | 70 - 110                 | 🛻    |

Şarj süresi aracın batarya kapasitesine, mevcut şarj seviyesine, hedef şarj seviyesine ve şarj ünitesinin gücüne göre dinamik olarak hesaplanır.

### ⏱️ Kuyruktan Vazgeçme (Abandon)
- Araçlar kuyrukta **maksimum 20 dakika** bekler
- 20 dakikayı aşan araçlar kuyruktan ayrılır
- Ayrılan araçlar "Kuyruktan Ayrılanlar" panelinde gösterilir
- Bekleme süreleri ve araç bilgileri kayıt altına alınır

### 📊 Saatlik Yoğunluk Senaryosu
Gerçekçi trafik yoğunluğu simulasyonu:
- **Gece (00:00-05:00)**: Çok düşük yoğunluk (x0.05 - x0.20)
- **Sabah (06:00-09:00)**: Artan yoğunluk (x0.40 - x0.85)
- **Öğle (10:00-14:00)**: Orta-yüksek (x0.60 - x1.00)
- **Akşam (17:00-19:00)**: En yoğun saatler (x1.20 - x1.40)
- **Gece geç (20:00-23:00)**: Azalan yoğunluk (x0.30 - x1.10)

Yoğunluk çarpanları araç geliş aralığını doğrudan etkiler.

### 📋 Rezervasyon Sistemi
- Kullanıcılar araç tipi ve şarj tipi (AC/DC) seçerek rezervasyon yapabilir
- Rezervasyonlu araçlar **P0 önceliği** ile kuyruğa girer
- Sistem otomatik olarak da rastgele rezervasyonlar oluşturur
- Rezervasyon durumları: Aktif, Kullanıldı, Süresi Doldu

### 🏷️ Öncelik Sistemi
| Öncelik | Açıklama        | Batarya Seviyesi |
|---------|-----------------|------------------|
| P0      | Rezervasyon     | -                |
| P1      | Acil            | < %10            |
| P2      | Yüksek          | %10 - %20        |
| P3      | Normal          | %20 - %30        |
| P4      | Düşük           | > %30            |

### 🔬 Optimal Ünite Analizi
- Farklı DC ünite sayılarıyla (1-10) otomatik simülasyon
- Her konfigürasyon 3 kez test edilir
- Hedef: Ort. bekleme ≤ 15 dk, Max bekleme ≤ 30 dk
- Sonuçlar grafik ve tablo olarak görüntülenir

## 🛠️ Teknoloji Yığını

| Bileşen    | Teknoloji          | Açıklama                              |
|------------|--------------------|-----------------------------------------|
| Backend    | Python / Flask     | REST API & SSE (Server-Sent Events)     |
| Simülasyon | SimPy              | Ayrık olay simülasyonu (DES)            |
| Frontend   | HTML/CSS/JS        | Glassmorphism tasarımlı dashboard       |
| Grafikler  | Chart.js           | Gerçek zamanlı veri görselleştirme      |
| Kaynak     | PriorityResource   | Öncelikli kuyruk yönetimi               |

## 📁 Proje Yapısı

```
Elektrikli_Arac_Sarj_Simulasyonu/
├── app.py                  # Flask sunucusu & API endpoint'leri
├── simulation.py           # SimPy simülasyon motoru
├── requirements.txt        # Python bağımlılıkları
├── README.md               # Proje dokümantasyonu
├── templates/
│   └── index.html          # Ana dashboard HTML
├── static/
│   ├── style.css           # Glassmorphism CSS tasarımı
│   └── app.js              # Dashboard JavaScript mantığı
├── screenshots/            # Ekran görüntüleri
└── venv/                   # Python sanal ortamı
```

## 🚀 Kurulum ve Çalıştırma

### Gereksinimler
- Python 3.8+
- pip

### Adımlar

```bash
# 1. Sanal ortam oluştur
python -m venv venv

# 2. Sanal ortamı aktifle
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 3. Bağımlılıkları yükle
pip install -r requirements.txt

# 4. Uygulamayı çalıştır
python app.py
```

Tarayıcıda `http://localhost:5000` adresine gidin.

## 📡 API Endpoint'leri

| Method | Endpoint            | Açıklama                     |
|--------|---------------------|-------------------------------|
| GET    | `/`                 | Ana dashboard sayfası         |
| POST   | `/api/start`        | Simülasyonu başlat            |
| POST   | `/api/stop`         | Simülasyonu durdur            |
| POST   | `/api/pause`        | Simülasyonu duraklat/devam et |
| POST   | `/api/speed`        | Hız çarpanını ayarla          |
| POST   | `/api/reservation`  | Yeni rezervasyon ekle         |
| GET    | `/api/stream`       | SSE gerçek zamanlı veri akışı |
| POST   | `/api/optimize`     | Optimal ünite analizi çalıştır|

## 📐 Şarj Süresi Hesaplama

```
Gerekli Enerji (kWh) = (Hedef% - Mevcut%) / 100 × Batarya Kapasitesi (kWh)
Şarj Süresi (saat) = Gerekli Enerji / (Şarj Gücü × Verimlilik)
Şarj Süresi (dakika) = Şarj Süresi (saat) × 60
```

**Verimlilik**: AC = %88, DC = %92

### Örnek Hesaplama
- Araç: SUV, 75 kWh batarya, %15 şarj → %80 hedef
- DC şarj (150 kW, %92 verimlilik):
  - Enerji = (80-15)/100 × 75 = 48.75 kWh
  - Süre = 48.75 / (150 × 0.92) = 0.353 saat = **21.2 dakika**
- AC şarj (22 kW, %88 verimlilik):
  - Süre = 48.75 / (22 × 0.88) = 2.518 saat = **151.1 dakika**

## 📊 Dashboard Özellikleri

- **6 KPI Kartı**: Şarj edilen, ort. bekleme, doluluk, vazgeçen, >15dk bekleyen, gelir
- **Şarj Üniteleri Görselleştirme**: Her AC/DC ünitenin durumu, ilerleme çubuğu
- **Bekleme Kuyruğu**: Öncelik renkli araç kartları
- **Kuyruktan Ayrılanlar Paneli**: 20dk+ bekleyip giden araçlar
- **Saatlik Yoğunluk Grafiği**: 24 saatlik trafik çarpanları
- **Rezervasyon Paneli**: Aktif/kullanılmış rezervasyonlar
- **Gerçek Zamanlı Grafikler**: Bekleme süresi trendi, doluluk & kuyruk
- **Olay Günlüğü**: Geliş, şarj başlangıç, tamamlanma, vazgeçme, rezervasyon

## 🎓 Akademik Bilgi

Bu simülasyon **Ayrık Olay Simülasyonu (Discrete Event Simulation - DES)** yöntemini kullanır. SimPy kütüphanesi ile Python tabanlı olarak gerçeklenmiştir. PriorityResource yapısı ile öncelikli kuyruk yönetimi sağlanır.

### Simülasyon Parametreleri
- Araç geliş süreleri: Üstel dağılım (exponential distribution)
- Batarya kapasiteleri: Düzgün dağılım (uniform distribution)
- Saatlik yoğunluk: Önceden tanımlanmış çarpan tablosu
- Kuyruk vazgeçme: Sabit eşik (20 dakika)

## 📝 Lisans

Bu proje eğitim amaçlıdır.
