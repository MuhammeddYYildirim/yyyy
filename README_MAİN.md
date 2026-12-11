# Finansal Oran Analiz Aracı (Flet Mobil Uygulaması)

Temel bilanço ve gelir tablosu kalemlerini kullanarak şirketlerin **likidite**, **kârlılık** ve **faaliyet (devir hızı)** oranlarını hesaplayan, sonuçları genel finansal eşik değerlere göre renklendirerek yorumlayan ve görselleştiren mobil uyumlu Python (Flet) uygulamasıdır.

## Özellikler

- **Akıllı Veri Doğrulama:** Nokta (`.`), virgül (`,`) ve binlik ayırıcı formatlarını destekler; bilanço tutarlılık kontrollerini (ör. stokların dönen varlıkları aşmaması) otomatik olarak yapar.
- **Kapsamlı Oran Hesaplama:** 10 temel finansal oran ile birlikte **Ortalama Stokta Kalma Süresi (OSTS)** ve **Ortalama Tahsilat Süresi (OTS)** göstergelerini hesaplar.
- **Otomatik Yorumlama ve Genel Sağlık Puanı:** Her oranı `ÇOK İYİ`, `İYİ`, `DİKKAT`, `YÜKSEK` veya `RİSKLİ` şeklinde sınıflandırır ve şirketin genel finansal durumunu özetler.
- **Ek Kütüphanesiz Mobil Grafikler:** Harici grafik kütüphanesi gerektirmeden Flet bileşenleriyle oluşturulmuş yatay çubuk grafikler sunar.
- **Dahili Formül ve Eşik Rehberi:** Tüm oranların formüllerini ve referans aralıklarını uygulama içinde gösterir.
- **Hızlı Test / Demo Modu:** Tek dokunuşla örnek şirket verilerini yükleyerek uygulamayı anında test etme imkânı sağlar.

## Hesaplanan Finansal Oranlar

| Kategori | Oran Adı | Formül | Referans Eşik |
| :--- | :--- | :--- | :--- |
| **Likidite** | Cari Oran | Dönen Varlıklar / Kısa Vadeli Yükümlülükler | 1,50 - 2,50 |
| **Likidite** | Asit-Test (Likidite) Oranı | (Dönen Varlıklar - Stoklar) / Kısa Vadeli Yükümlülükler | >= 1,00 |
| **Likidite** | Nakit Oranı | Nakit ve Benzerleri / Kısa Vadeli Yükümlülükler | 0,20 - 0,50 |
| **Kârlılık** | ROA (Aktif Kârlılığı) | (Net Dönem Kârı / Toplam Varlıklar) × 100 | >= %5 |
| **Kârlılık** | ROE (Özkaynak Kârlılığı) | (Net Dönem Kârı / Özkaynaklar) × 100 | >= %15 |
| **Kârlılık** | Net Kâr Marjı | (Net Dönem Kârı / Net Satışlar) × 100 | >= %5 |
| **Faaliyet / Devir** | Stok Devir Hızı | Satışların Maliyeti / Stoklar | 3x - 8x |
| **Faaliyet / Devir** | Alacak Devir Hızı | Net Satışlar / Ticari Alacaklar | 4x - 10x |
| **Faaliyet / Devir** | Aktif Devir Hızı | Net Satışlar / Toplam Varlıklar | 0,50x - 1,50x |
| **Faaliyet / Devir** | Özkaynak Devir Hızı | Net Satışlar / Özkaynaklar | 1,00x - 3,00x |

> **Ek Süre Göstergeleri:**
> - **OSTS (Stokta Kalma Süresi):** `365 / Stok Devir Hızı`
> - **OTS (Tahsilat Süresi):** `365 / Alacak Devir Hızı`

## Uygulama Sekmeleri

1. **Veri Girişi:** Şirket bilgileri, bilanço kalemleri ve gelir tablosu kalemlerinin girildiği form ekranı.
2. **Sonuçlar:** 2x2 KPI özet kartları, faaliyet süreleri, genel finansal sağlık değerlendirmesi ve her oran için renkli yorum kartları.
3. **Grafik:** Likidite, Kârlılık ve Faaliyet/Devir hızlarının kategori bazlı yatay çubuk grafikleri.
4. **Rehber:** Uygulamada kullanılan tüm oranların formülleri ve referans eşik değerleri.

## Kurulum ve Çalıştırma

### Gereksinimler
- Python 3.8 veya üzeri
- [Flet](https://flet.dev/) kütüphanesi

### Adımlar

1. Gerekli kütüphaneyi yükleyin:
   ```bash
   pip install flet
   ```

2. Uygulamayı başlatın:
   ```bash
   python main.py
   ```

> **Not:** Masaüstünde çalıştırıldığında pencere otomatik olarak mobil önizleme boyutunda (`410x820`) ve açık temada açılır.

## Yasal Uyarı

Uygulamada yer alan eşik değerler genel finans literatürü referans alınarak belirlenmiştir. Yatırım veya kredi kararları için sonuçların ilgili şirketin faaliyet gösterdiği sektör ortalamalarıyla kıyaslanması önerilir.