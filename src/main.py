"""
Finansal Oran Analiz Aracı — Mobil Uygulama (Flet)
==================================================
Temel bilanço ve gelir tablosu kalemlerinden likidite, kârlılık ve faaliyet
(devir hızı) oranlarını hesaplayan, eşik değerlere göre renklendirerek
yorumlayan ve grafik çizen mobil uygulama.

Gereksinim:
  pip install flet
"""

from datetime import datetime
import flet as ft


# =============================================================================
# 1. VERİ DOĞRULAMA VE DÖNÜŞTÜRME FONKSİYONLARI
# =============================================================================

def metni_sayiya_cevir(ham_metin: str, alan_adi: str, negatif_izin: bool = False) -> float:
    """
    Kullanıcının girdiği metni güvenli biçimde float'a çevirir.
    Hem nokta (.) hem virgül (,) ondalık ayırıcılarını ve binlik boşlukları destekler.
    """
    temiz = ham_metin.strip().replace(" ", "")
    if not temiz:
        raise ValueError(f"'{alan_adi}' alanı boş bırakılamaz.")

    if "," in temiz and "." in temiz:
        # Örn: 1.250.000,50 -> 1250000.50
        temiz = temiz.replace(".", "").replace(",", ".")
    elif "," in temiz:
        temiz = temiz.replace(",", ".")

    try:
        deger = float(temiz)
    except ValueError as hata:
        raise ValueError(
            f"'{alan_adi}' alanına geçerli bir sayı giriniz (örn: 250000 veya 1250,50)."
        ) from hata

    if not negatif_izin and deger < 0:
        raise ValueError(f"'{alan_adi}' negatif olamaz. Lütfen 0 veya pozitif bir değer girin.")

    return deger


def verileri_dogrula(ham_veriler: dict) -> tuple:
    """
    Formdan gelen tüm ham metinleri sayıya çevirir ve bilanço mantık kontrollerini yapar.
    Dönüş: (temiz_veriler_dict, uyarilar_listesi)
    """
    sirket_adi = ham_veriler.get("sirket_adi", "").strip() or "Örnek A.Ş."
    donem = ham_veriler.get("donem", "").strip() or "2026 Yıllık"

    sayisal_alanlar = [
        ("donen_varliklar", "Dönen Varlıklar", False),
        ("stoklar", "Stoklar", False),
        ("nakit", "Nakit ve Nakit Benzerleri", False),
        ("ticari_alacaklar", "Ticari Alacaklar", False),
        ("kisa_vadeli_yukumlulukler", "Kısa Vadeli Yükümlülükler", False),
        ("toplam_varliklar", "Toplam Varlıklar (Aktif)", False),
        ("ozkaynaklar", "Özkaynaklar", True),
        ("net_satislar", "Net Satışlar (Hasılat)", False),
        ("satislarin_maliyeti", "Satışların Maliyeti (SMM)", False),
        ("net_kar", "Net Dönem Kârı / Zararı", True),
    ]

    temiz_veriler = {
        "sirket_adi": sirket_adi,
        "donem": donem,
    }

    for anahtar, etiket, negatif_izin in sayisal_alanlar:
        temiz_veriler[anahtar] = metni_sayiya_cevir(
            ham_veriler.get(anahtar, ""), etiket, negatif_izin=negatif_izin
        )

    # Mantıksal bilanço tutarlılık kontrolleri
    if temiz_veriler["stoklar"] > temiz_veriler["donen_varliklar"]:
        raise ValueError("Stoklar, Dönen Varlıklardan büyük olamaz.")

    if temiz_veriler["nakit"] > temiz_veriler["donen_varliklar"]:
        raise ValueError("Nakit ve Benzerleri, Dönen Varlıklardan büyük olamaz.")

    if temiz_veriler["toplam_varliklar"] < temiz_veriler["donen_varliklar"]:
        raise ValueError("Toplam Varlıklar (Aktif), Dönen Varlıklardan küçük olamaz.")

    uyarilar = []
    alt_kalem_toplami = (
        temiz_veriler["stoklar"]
        + temiz_veriler["nakit"]
        + temiz_veriler["ticari_alacaklar"]
    )
    if alt_kalem_toplami > temiz_veriler["donen_varliklar"]:
        uyarilar.append(
            "Not: Stoklar + Nakit + Ticari Alacaklar toplamı Dönen Varlıkları aşıyor. "
            "Verilerin doğruluğunu kontrol etmeniz önerilir."
        )

    return temiz_veriler, uyarilar


def ornek_veri_getir() -> dict:
    """Sunum ve hızlı test için örnek şirket verilerini döndürür."""
    return {
        "sirket_adi": "Anadolu Teknoloji ve Sanayi A.Ş.",
        "donem": "2026 Yıllık",
        "donen_varliklar": "4500000",
        "stoklar": "1200000",
        "nakit": "750000",
        "ticari_alacaklar": "1500000",
        "kisa_vadeli_yukumlulukler": "2400000",
        "toplam_varliklar": "10000000",
        "ozkaynaklar": "5200000",
        "net_satislar": "12000000",
        "satislarin_maliyeti": "7800000",
        "net_kar": "1350000",
    }


# =============================================================================
# 2. HESAPLAMA VE YORUMLAMA MOTORU
# =============================================================================

ORAN_TANIMLARI = [
    ("cari_oran", "Likidite", "Cari Oran", "x",
     "Dönen Varlıklar / Kısa Vadeli Yükümlülükler", "İdeal: 1,50 - 2,50"),
    ("asit_test", "Likidite", "Asit-Test (Likidite) Oranı", "x",
     "(Dönen Varlıklar - Stoklar) / Kısa Vadeli Yükümlülükler", "İdeal: >= 1,00"),
    ("nakit_orani", "Likidite", "Nakit Oranı", "x",
     "Nakit ve Benzerleri / Kısa Vadeli Yükümlülükler", "İdeal: 0,20 - 0,50"),
    ("roa", "Kârlılık", "ROA (Aktif Kârlılığı)", "%",
     "(Net Dönem Kârı / Toplam Varlıklar) × 100", "İyi: >= %5"),
    ("roe", "Kârlılık", "ROE (Özkaynak Kârlılığı)", "%",
     "(Net Dönem Kârı / Özkaynaklar) × 100", "İyi: >= %15"),
    ("net_kar_marji", "Kârlılık", "Net Kâr Marjı", "%",
     "(Net Dönem Kârı / Net Satışlar) × 100", "Sağlıklı: >= %5"),
    ("stok_devir", "Faaliyet / Devir", "Stok Devir Hızı", "x",
     "Satışların Maliyeti / Stoklar", "Dengeli: 3x - 8x"),
    ("alacak_devir", "Faaliyet / Devir", "Alacak Devir Hızı", "x",
     "Net Satışlar / Ticari Alacaklar", "Dengeli: 4x - 10x"),
    ("aktif_devir", "Faaliyet / Devir", "Aktif Devir Hızı", "x",
     "Net Satışlar / Toplam Varlıklar", "Dengeli: 0,50x - 1,50x"),
    ("ozkaynak_devir", "Faaliyet / Devir", "Özkaynak Devir Hızı", "x",
     "Net Satışlar / Özkaynaklar", "Dengeli: 1,00x - 3,00x"),
]


def guvenli_bolme(pay: float, payda: float):
    """Sıfıra bölme hatasını (ZeroDivisionError) yakalayarak güvenli bölme yapar."""
    try:
        return pay / payda
    except ZeroDivisionError:
        return None


def oranlari_hesapla(veriler: dict) -> dict:
    """Likidite, kârlılık ve faaliyet (devir hızı) oranlarını hesaplar."""
    dv = veriler["donen_varliklar"]
    stok = veriler["stoklar"]
    nakit = veriler["nakit"]
    alacak = veriler["ticari_alacaklar"]
    kvy = veriler["kisa_vadeli_yukumlulukler"]
    aktif = veriler["toplam_varliklar"]
    ozkaynak = veriler["ozkaynaklar"]
    satis = veriler["net_satislar"]
    smm = veriler["satislarin_maliyeti"]
    net_kar = veriler["net_kar"]

    # Likidite Oranları
    cari_oran = guvenli_bolme(dv, kvy)
    asit_test = guvenli_bolme(dv - stok, kvy)
    nakit_orani = guvenli_bolme(nakit, kvy)

    # Kârlılık Oranları (%)
    roa_ham = guvenli_bolme(net_kar, aktif)
    roa = roa_ham * 100 if roa_ham is not None else None
    roe = (net_kar / ozkaynak) * 100 if ozkaynak > 0 else None
    nkm_ham = guvenli_bolme(net_kar, satis)
    net_kar_marji = nkm_ham * 100 if nkm_ham is not None else None

    # Faaliyet / Devir Hızı Oranları ve Gün Göstergeleri
    stok_devir = guvenli_bolme(smm, stok)
    stok_gun = guvenli_bolme(365, stok_devir) if (stok_devir is not None and stok_devir > 0) else None

    alacak_devir = guvenli_bolme(satis, alacak)
    alacak_gun = guvenli_bolme(365, alacak_devir) if (alacak_devir is not None and alacak_devir > 0) else None

    aktif_devir = guvenli_bolme(satis, aktif)
    ozkaynak_devir = guvenli_bolme(satis, ozkaynak) if ozkaynak > 0 else None

    return {
        "cari_oran": cari_oran,
        "asit_test": asit_test,
        "nakit_orani": nakit_orani,
        "roa": roa,
        "roe": roe,
        "net_kar_marji": net_kar_marji,
        "stok_devir": stok_devir,
        "stok_gun": stok_gun,
        "alacak_devir": alacak_devir,
        "alacak_gun": alacak_gun,
        "aktif_devir": aktif_devir,
        "ozkaynak_devir": ozkaynak_devir,
    }


def orani_yorumla(oran_kodu: str, deger, veriler: dict = None) -> tuple:
    """Hesaplanan oranı eşik değerlere göre sınıflandırır ve yorum metni döndürür."""
    if deger is None:
        if oran_kodu in ("roe", "ozkaynak_devir") and veriler and veriler.get("ozkaynaklar", 0) <= 0:
            return ("RİSKLİ", "Özkaynak sıfır veya negatif (teknik iflas riski); oran anlamlı değil.")
        return ("HESAPLANAMADI", "Payda değeri 0 olduğu için oran hesaplanamadı.")

    if oran_kodu == "cari_oran":
        if deger < 1.0:
            return ("RİSKLİ", "Kısa vadeli borçları karşılama gücü yetersiz (< 1,00).")
        if deger < 1.5:
            return ("DİKKAT", "Likidite sınırda; nakit akışı yakından izlenmeli (1,00 - 1,49).")
        if deger <= 2.5:
            return ("İYİ", "Kısa vadeli borç ödeme kapasitesi dengeli ve güçlü (1,50 - 2,50).")
        return ("YÜKSEK", "Likidite çok yüksek (> 2,50); atıl nakit veya aşırı stok bulunabilir.")

    if oran_kodu == "asit_test":
        if deger < 0.8:
            return ("RİSKLİ", "Stoklar hariç kısa vadeli borç karşılama gücü düşük (< 0,80).")
        if deger < 1.0:
            return ("DİKKAT", "Stok satışına kısmen bağımlı likidite yapısı (0,80 - 0,99).")
        return ("İYİ", "Stoklara bağımlı olmadan kısa vadeli borçlar karşılanabiliyor (>= 1,00).")

    if oran_kodu == "nakit_orani":
        if deger < 0.20:
            return ("DİKKAT", "Anlık nakit rezervi düşük (< 0,20); acil ödemelerde zorlanılabilir.")
        if deger <= 0.50:
            return ("İYİ", "Acil borç ödemeleri için sağlıklı nakit tamponu mevcut (0,20 - 0,50).")
        return ("YÜKSEK", "Yüksek nakit tutumu (> 0,50); fonların verimli değerlendirilmesi incelenmeli.")

    if oran_kodu == "roa":
        if deger < 0:
            return ("RİSKLİ", "Şirket zarar ettiği için varlıklar değer üretemiyor (< %0).")
        if deger < 5:
            return ("DİKKAT", "Aktif kârlılığı düşük (%0 - %5); varlık verimliliği artırılmalı.")
        if deger <= 15:
            return ("İYİ", "Varlıklar kârlı ve verimli biçimde yönetiliyor (%5 - %15).")
        return ("ÇOK İYİ", "Oldukça güçlü aktif kârlılığı (> %15).")

    if oran_kodu == "roe":
        if deger < 0:
            return ("RİSKLİ", "Negatif özkaynak getirisi; hissedar değeri aşınıyor (< %0).")
        if deger < 15:
            return ("DİKKAT", "Özkaynak getirisi sınırlı (%0 - %15); sermaye maliyetiyle kıyaslanmalı.")
        if deger <= 30:
            return ("İYİ", "Hissedar sermayesi verimli getiri üretiyor (%15 - %30).")
        return ("ÇOK İYİ", "Yüksek özkaynak kârlılığı (> %30); borçluluk düzeyi de incelenmeli.")

    if oran_kodu == "net_kar_marji":
        if deger < 0:
            return ("RİSKLİ", "Satışlar net zarar ile sonuçlanıyor (< %0).")
        if deger < 5:
            return ("DİKKAT", "Kâr marjı dar (%0 - %5); maliyet baskısına karşı hassas.")
        if deger <= 15:
            return ("İYİ", "Sağlıklı ve sürdürülebilir net kâr marjı (%5 - %15).")
        return ("ÇOK İYİ", "Yüksek fiyatlama gücü veya etkin maliyet kontrolü (> %15).")

    if oran_kodu == "stok_devir":
        if deger < 3:
            return ("DİKKAT", "Stoklar yavaş dönüyor (< 3x); elde kalma veya nakit bağlama riski.")
        if deger <= 8:
            return ("İYİ", "Dengeli stok yönetim hızı (3x - 8x).")
        return ("ÇOK İYİ", "Stoklar hızla nakde dönüşüyor (> 8x); tedarik sürekliliğine dikkat.")

    if oran_kodu == "alacak_devir":
        if deger < 4:
            return ("DİKKAT", "Alacak tahsilatı yavaş (< 4x); tahsilat politikası gözden geçirilmeli.")
        if deger <= 10:
            return ("İYİ", "Alacak tahsilat performansı dengeli (4x - 10x).")
        return ("ÇOK İYİ", "Alacaklar oldukça hızlı tahsil ediliyor (> 10x).")

    if oran_kodu == "aktif_devir":
        if deger < 0.5:
            return ("DİKKAT", "Varlıkların satış üretme kapasitesi düşük (< 0,50x).")
        if deger <= 1.5:
            return ("İYİ", "Varlık kullanım verimliliği dengeli (0,50x - 1,50x).")
        return ("ÇOK İYİ", "Varlıklar yüksek satış hacmi üretiyor (> 1,50x).")

    if oran_kodu == "ozkaynak_devir":
        if deger < 1.0:
            return ("DİKKAT", "Özkaynakların satış yaratma hızı düşük (< 1,00x).")
        if deger <= 3.0:
            return ("İYİ", "Özkaynak kullanım verimliliği dengeli (1,00x - 3,00x).")
        return ("YÜKSEK", "Yüksek özkaynak devir hızı (> 3,00x); borç/özkaynak dengesi kontrol edilmeli.")

    return ("BİLGİ", "Ek gösterge.")


def deger_bicimlendir(deger, birim: str) -> str:
    """Sayısal değeri birim ekiyle biçimlendirir."""
    if deger is None:
        return "N/A"
    if birim == "%":
        return f"%{deger:,.2f}"
    return f"{deger:,.2f}{birim}"


def analiz_satirlari_olustur(veriler: dict, oranlar: dict) -> list:
    """Sonuç kartları için yapılandırılmış satır listesi oluşturur."""
    satirlar = []
    for kod, kategori, ad, birim, _, _ in ORAN_TANIMLARI:
        deger = oranlar[kod]
        durum, yorum = orani_yorumla(kod, deger, veriler)
        satirlar.append({
            "kod": kod,
            "kategori": kategori,
            "ad": ad,
            "deger": deger,
            "bicimli_deger": deger_bicimlendir(deger, birim),
            "durum": durum,
            "yorum": yorum,
        })
    return satirlar


def genel_degerlendirme_hesapla(satirlar: list) -> tuple:
    """Genel finansal sağlık etiketini, rengini ve özet açıklamasını üretir."""
    iyi = sum(1 for s in satirlar if s["durum"] in ("İYİ", "ÇOK İYİ"))
    dikkat = sum(1 for s in satirlar if s["durum"] in ("DİKKAT", "YÜKSEK"))
    risk = sum(1 for s in satirlar if s["durum"] == "RİSKLİ")
    toplam = len(satirlar)

    if risk >= 3:
        etiket = "ZAYIF / RİSKLİ"
        renk = "#DC2626"
        mesaj = "Birden fazla kritik alanda finansal baskı tespit edildi."
    elif risk >= 1:
        etiket = "İZLEME GEREKTİRİR"
        renk = "#D97706"
        mesaj = "Güçlü yönler mevcut olsa da riskli kalemler düzeltilmeli."
    elif iyi >= toplam * 0.6:
        etiket = "GÜÇLÜ"
        renk = "#059669"
        mesaj = "Şirketin likidite, kârlılık ve faaliyet dengesi sağlıklı görünüyor."
    else:
        etiket = "ORTA / DENGELİ"
        renk = "#2563EB"
        mesaj = "Temel göstergeler kabul edilebilir düzeyde; iyileştirme alanı mevcut."

    ozet = (
        f"İyi/Çok İyi: {iyi}  |  Dikkat/Yüksek: {dikkat}  |  Riskli: {risk}  (Toplam {toplam})\n"
        f"{mesaj}"
    )
    return etiket, renk, ozet


# =============================================================================
# 3. FLET MOBİL ARAYÜZ YARDIMCILARI VE ANA UYGULAMA
# =============================================================================

DURUM_RENKLERI = {
    "ÇOK İYİ": ("#DCFCE7", "#14532D"),
    "İYİ": ("#ECFDF5", "#065F46"),
    "DİKKAT": ("#FEF9C3", "#713F12"),
    "YÜKSEK": ("#E0F2FE", "#075985"),
    "RİSKLİ": ("#FEE2E2", "#991B1B"),
    "HESAPLANAMADI": ("#F1F5F9", "#475569"),
}


def kenarlik_yap(kalinlik: int = 1, renk: str = "#CBD5E1"):
    """Tüm Flet sürümleriyle uyumlu ince kenarlık döndürür."""
    border_cls = getattr(ft, "Border", None)
    if border_cls is not None and hasattr(border_cls, "all"):
        return border_cls.all(kalinlik, renk)
    return ft.border.all(kalinlik, renk)


def buton_yap(metin: str, tiklama_fonk, bg_renk: str, metin_renk: str = "#FFFFFF", expand: bool = False):
    """Mobil dokunmatik ekrana uygun tam uyumlu aksiyon butonu oluşturur."""
    return ft.Container(
        content=ft.Text(
            metin,
            color=metin_renk,
            size=14,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        ),
        bgcolor=bg_renk,
        border_radius=10,
        padding=12,
        alignment=ft.Alignment(0, 0),
        ink=True,
        on_click=tiklama_fonk,
        expand=expand,
    )


def main(page: ft.Page):
    page.title = "Finansal Oran Analiz Aracı"
    page.bgcolor = "#FFFFFF"
    page.padding = 0
    # Telefon karanlık moddaysa yazılar beyaz olup beyaz zeminde kayboluyordu.
    # Uygulamayı her zaman açık temada çalıştır.
    page.theme_mode = ft.ThemeMode.LIGHT

    # Bilgisayarda test ederken telefon boyutunda önizleme sağlar
    try:
        page.window.width = 410
        page.window.height = 820
    except Exception:
        pass

    aktif_sekme = {"indeks": 0}
    giris_alanlari = {}

    # --- HATA / BİLGİ MESAJ KUTUSU ---
    hata_metni = ft.Text("", color="#991B1B", size=13, weight=ft.FontWeight.W_500)
    hata_kutusu = ft.Container(
        content=hata_metni,
        bgcolor="#FEE2E2",
        border=kenarlik_yap(1, "#FCA5A5"),
        border_radius=10,
        padding=12,
        visible=False,
    )

    def bildirim_goster(mesaj: str, bg_renk: str = "#0F172A"):
        sb = ft.SnackBar(
            content=ft.Text(mesaj, color="#FFFFFF", size=13),
            bgcolor=bg_renk,
        )
        if hasattr(page, "open"):
            page.open(sb)
        else:
            page.snack_bar = sb
            sb.open = True
            page.update()

    # =========================================================================
    # SEKME 1: VERİ GİRİŞİ
    # =========================================================================
    def form_grubu_olustur(baslik: str, alanlar: list) -> ft.Container:
        kontroller = [
            ft.Text(baslik, size=14, weight=ft.FontWeight.BOLD, color="#0F172A"),
        ]
        for anahtar, etiket, klavye_tipi, ipucu in alanlar:
            tf = ft.TextField(
                label=etiket,
                hint_text=ipucu,
                keyboard_type=klavye_tipi,
                bgcolor="#FFFFFF",
                color="#0F172A",
                cursor_color="#2563EB",
                label_style=ft.TextStyle(color="#475569"),
                hint_style=ft.TextStyle(color="#94A3B8"),
                border_color="#CBD5E1",
                focused_border_color="#2563EB",
                border_radius=8,
                text_size=14,
                dense=True,
                on_submit=lambda _e: analiz_et(),
            )
            giris_alanlari[anahtar] = tf
            kontroller.append(tf)

        return ft.Container(
            content=ft.Column(kontroller, spacing=10),
            bgcolor="#FFFFFF",
            border=kenarlik_yap(1, "#E2E8F0"),
            border_radius=12,
            padding=14,
        )

    gruplar = [
        ("Şirket Bilgileri", [
            ("sirket_adi", "Şirket Adı", ft.KeyboardType.TEXT, "Örn: Anadolu A.Ş."),
            ("donem", "Mali Dönem", ft.KeyboardType.TEXT, "Örn: 2026 Yıllık"),
        ]),
        ("Bilanço Kalemleri (TL)", [
            ("donen_varliklar", "Dönen Varlıklar", ft.KeyboardType.NUMBER, "Örn: 4500000"),
            ("stoklar", "Stoklar", ft.KeyboardType.NUMBER, "Örn: 1200000"),
            ("nakit", "Nakit ve Benzerleri", ft.KeyboardType.NUMBER, "Örn: 750000"),
            ("ticari_alacaklar", "Ticari Alacaklar", ft.KeyboardType.NUMBER, "Örn: 1500000"),
            ("kisa_vadeli_yukumlulukler", "Kısa Vadeli Yükümlülükler", ft.KeyboardType.NUMBER, "Örn: 2400000"),
            ("toplam_varliklar", "Toplam Varlıklar (Aktif)", ft.KeyboardType.NUMBER, "Örn: 10000000"),
            ("ozkaynaklar", "Özkaynaklar", ft.KeyboardType.TEXT, "Negatif olabilir (örn: 5200000)"),
        ]),
        ("Gelir Tablosu Kalemleri (TL)", [
            ("net_satislar", "Net Satışlar (Hasılat)", ft.KeyboardType.NUMBER, "Örn: 12000000"),
            ("satislarin_maliyeti", "Satışların Maliyeti (SMM)", ft.KeyboardType.NUMBER, "Örn: 7800000"),
            ("net_kar", "Net Dönem Kârı / Zararı", ft.KeyboardType.TEXT, "Zarar için eksi kullanın"),
        ]),
    ]

    # =========================================================================
    # SEKME 2: SONUÇLAR
    # =========================================================================
    sonuclar_kolonu = ft.Column(
        controls=[
            ft.Container(
                content=ft.Text(
                    "Analiz sonuçlarını görmek için 'Veri Girişi' sekmesinden değerleri girip "
                    "'Analiz Et' butonuna dokunun veya 'Örnek Veri Yükle'yi kullanın.",
                    color="#475569",
                    size=14,
                    text_align=ft.TextAlign.CENTER,
                ),
                bgcolor="#FFFFFF",
                border=kenarlik_yap(1, "#E2E8F0"),
                border_radius=12,
                padding=24,
            )
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    # =========================================================================
    # SEKME 3: GRAFİK GÖRÜNÜMÜ (EK KÜTÜPHANESİZ MOBİL ÇUBUK GRAFİKLERİ)
    # =========================================================================
    grafik_kolonu = ft.Column(
        controls=[
            ft.Container(
                content=ft.Text(
                    "Analiz çalıştırıldığında Likidite, Kârlılık ve Devir Hızı grafikleri burada görünecektir.",
                    color="#475569",
                    size=14,
                    text_align=ft.TextAlign.CENTER,
                ),
                bgcolor="#FFFFFF",
                border=kenarlik_yap(1, "#E2E8F0"),
                border_radius=12,
                padding=24,
            )
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    def grafik_karti_olustur(baslik: str, ogeler: list, birim: str, varsayilan_renk: str) -> ft.Container:
        """
        ogeler: [(etiket, deger_veya_none), ...]
        Mobil ekrana uyumlu yatay çubuk grafik kartı oluşturur.
        """
        sayisal_degerler = [abs(v) for _, v in ogeler if v is not None]
        maks_deger = max(sayisal_degerler) if sayisal_degerler else 1.0
        if maks_deger == 0:
            maks_deger = 1.0

        satirlar = [
            ft.Text(baslik, size=14, weight=ft.FontWeight.BOLD, color="#0F172A"),
        ]

        for etiket, deger in ogeler:
            deger_txt = deger_bicimlendir(deger, birim)
            if deger is None:
                oran = 0.0
                bar_rengi = "#94A3B8"
            else:
                oran = min(abs(deger) / maks_deger, 1.0)
                bar_rengi = "#DC2626" if deger < 0 else varsayilan_renk

            dolu_pay = max(2, int(round(oran * 100))) if (deger is not None and deger != 0) else 0
            bos_pay = 100 - dolu_pay

            if dolu_pay == 0:
                cubuk_icerik = None
            elif bos_pay <= 0:
                cubuk_icerik = ft.Container(bgcolor=bar_rengi, height=12, border_radius=6)
            else:
                cubuk_icerik = ft.Row(
                    spacing=0,
                    controls=[
                        ft.Container(bgcolor=bar_rengi, height=12, border_radius=6, expand=dolu_pay),
                        ft.Container(expand=bos_pay),
                    ],
                )

            satirlar.append(
                ft.Column(
                    spacing=4,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(etiket, size=13, color="#334155", weight=ft.FontWeight.W_500),
                                ft.Text(deger_txt, size=13, color="#0F172A", weight=ft.FontWeight.BOLD),
                            ],
                        ),
                        ft.Container(
                            content=cubuk_icerik,
                            height=12,
                            bgcolor="#E2E8F0",
                            border_radius=6,
                        ),
                    ],
                )
            )

        return ft.Container(
            content=ft.Column(satirlar, spacing=10),
            bgcolor="#FFFFFF",
            border=kenarlik_yap(1, "#E2E8F0"),
            border_radius=12,
            padding=14,
        )

    # =========================================================================
    # SEKME 4: FORMÜL & EŞİK REHBERİ
    # =========================================================================
    rehber_kartlari = [
        ft.Container(
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Text(
                        "Finansal Oran Formülleri ve Referans Eşikler",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color="#0F172A",
                    ),
                    ft.Text(
                        "Ek Süreler: OSTS = 365 / Stok Devir Hızı  •  OTS = 365 / Alacak Devir Hızı",
                        size=12,
                        color="#475569",
                    ),
                ],
            ),
            bgcolor="#EFF6FF",
            border=kenarlik_yap(1, "#BFDBFE"),
            border_radius=12,
            padding=14,
        )
    ]

    for _, kategori, ad, _, formul, esik in ORAN_TANIMLARI:
        rehber_kartlari.append(
            ft.Container(
                content=ft.Column(
                    spacing=4,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(ad, size=14, weight=ft.FontWeight.BOLD, color="#0F172A", expand=True),
                                ft.Container(
                                    content=ft.Text(kategori, size=11, color="#1D4ED8", weight=ft.FontWeight.BOLD),
                                    bgcolor="#DBEAFE",
                                    border_radius=6,
                                    padding=6,
                                ),
                            ],
                        ),
                        ft.Text(f"Formül: {formul}", size=12, color="#334155"),
                        ft.Text(f"Referans: {esik}", size=12, color="#059669", weight=ft.FontWeight.W_600),
                    ],
                ),
                bgcolor="#FFFFFF",
                border=kenarlik_yap(1, "#E2E8F0"),
                border_radius=12,
                padding=12,
            )
        )

    rehber_kolonu = ft.Column(
        controls=rehber_kartlari,
        spacing=10,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    # =========================================================================
    # AKSİYON FONKSİYONLARI
    # =========================================================================
    def sekme_degistir(yeni_indeks: int):
        aktif_sekme["indeks"] = yeni_indeks
        for idx, gorunum in enumerate(gorunumler):
            gorunum.visible = (idx == yeni_indeks)
        for idx, (kap, yazi) in enumerate(nav_butonlari):
            secili = (idx == yeni_indeks)
            kap.bgcolor = "#EFF6FF" if secili else "#FFFFFF"
            yazi.color = "#2563EB" if secili else "#64748B"
            yazi.weight = ft.FontWeight.BOLD if secili else ft.FontWeight.W_500
        page.update()

    def kpi_karti(baslik: str, deger: str, vurgu_rengi: str) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Text(baslik, size=11, color="#64748B", weight=ft.FontWeight.BOLD),
                    ft.Text(deger, size=16, color=vurgu_rengi, weight=ft.FontWeight.BOLD),
                ],
            ),
            bgcolor="#FFFFFF",
            border=kenarlik_yap(1, "#E2E8F0"),
            border_radius=12,
            padding=12,
            expand=True,
        )

    def analiz_et(_e=None):
        ham_veriler = {k: v.value or "" for k, v in giris_alanlari.items()}
        try:
            veriler, uyarilar = verileri_dogrula(ham_veriler)
        except ValueError as hata:
            hata_metni.value = f"Hata: {hata}"
            hata_kutusu.visible = True
            bildirim_goster(str(hata), "#DC2626")
            page.update()
            return

        hata_kutusu.visible = False
        oranlar = oranlari_hesapla(veriler)
        satirlar = analiz_satirlari_olustur(veriler, oranlar)
        etiket, genel_renk, genel_ozet = genel_degerlendirme_hesapla(satirlar)
        tarih_str = datetime.now().strftime("%d.%m.%Y %H:%M")

        # --- SONUÇLAR SEKMESİNİ DOLDUR ---
        yeni_sonuclar = [
            ft.Container(
                content=ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(veriler["sirket_adi"], size=15, weight=ft.FontWeight.BOLD, color="#0F172A"),
                        ft.Text(f"Dönem: {veriler['donem']}  •  {tarih_str}", size=12, color="#64748B"),
                    ],
                ),
                bgcolor="#FFFFFF",
                border=kenarlik_yap(1, "#E2E8F0"),
                border_radius=12,
                padding=12,
            )
        ]

        if uyarilar:
            yeni_sonuclar.append(
                ft.Container(
                    content=ft.Text("\n".join(uyarilar), size=12, color="#713F12"),
                    bgcolor="#FEF9C3",
                    border=kenarlik_yap(1, "#FDE047"),
                    border_radius=10,
                    padding=12,
                )
            )

        # 2x2 KPI Kartları
        yeni_sonuclar.append(
            ft.Row(
                spacing=10,
                controls=[
                    kpi_karti("CARİ ORAN", deger_bicimlendir(oranlar["cari_oran"], "x"), "#2563EB"),
                    kpi_karti("ROE (ÖZKAYNAK)", deger_bicimlendir(oranlar["roe"], "%"), "#059669"),
                ],
            )
        )
        yeni_sonuclar.append(
            ft.Row(
                spacing=10,
                controls=[
                    kpi_karti("ROA (AKTİF)", deger_bicimlendir(oranlar["roa"], "%"), "#0284C7"),
                    kpi_karti("GENEL DURUM", etiket, genel_renk),
                ],
            )
        )

        # Faaliyet Süreleri ve Genel Değerlendirme
        stok_gun = f"{oranlar['stok_gun']:.1f} gün" if oranlar["stok_gun"] is not None else "Hesaplanamadı"
        alacak_gun = f"{oranlar['alacak_gun']:.1f} gün" if oranlar["alacak_gun"] is not None else "Hesaplanamadı"

        yeni_sonuclar.append(
            ft.Container(
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.Text("Genel Değerlendirme ve Süreler", size=14, weight=ft.FontWeight.BOLD, color="#0F172A"),
                        ft.Text(f"Stokta Kalma Süresi (OSTS): {stok_gun}", size=13, color="#1E293B", weight=ft.FontWeight.W_600),
                        ft.Text(f"Tahsilat Süresi (OTS): {alacak_gun}", size=13, color="#1E293B", weight=ft.FontWeight.W_600),
                        ft.Text(genel_ozet, size=13, color="#334155"),
                    ],
                ),
                bgcolor="#F8FAFC",
                border=kenarlik_yap(1, "#CBD5E1"),
                border_radius=12,
                padding=14,
            )
        )

        # Her Oran İçin Renkli Detay Kartı
        for s in satirlar:
            bg_rozet, fg_rozet = DURUM_RENKLERI.get(s["durum"], ("#F1F5F9", "#334155"))
            yeni_sonuclar.append(
                ft.Container(
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Column(
                                        spacing=1,
                                        expand=True,
                                        controls=[
                                            ft.Text(s["kategori"], size=11, color="#64748B"),
                                            ft.Text(s["ad"], size=14, weight=ft.FontWeight.BOLD, color="#0F172A"),
                                        ],
                                    ),
                                    ft.Column(
                                        spacing=4,
                                        horizontal_alignment=ft.CrossAxisAlignment.END,
                                        controls=[
                                            ft.Text(s["bicimli_deger"], size=15, weight=ft.FontWeight.BOLD, color="#0F172A"),
                                            ft.Container(
                                                content=ft.Text(
                                                    s["durum"],
                                                    size=11,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=fg_rozet,
                                                ),
                                                bgcolor=bg_rozet,
                                                border_radius=6,
                                                padding=5,
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            ft.Text(s["yorum"], size=12, color="#334155"),
                        ],
                    ),
                    bgcolor="#FFFFFF",
                    border=kenarlik_yap(1, "#E2E8F0"),
                    border_radius=12,
                    padding=12,
                )
            )

        yeni_sonuclar.append(
            ft.Text(
                "Not: Eşik değerler genel finans literatürü referans alınarak belirlenmiştir; "
                "kesin değerlendirme için sektör ortalamalarıyla kıyaslama yapılmalıdır.",
                size=11,
                color="#64748B",
                italic=True,
            )
        )

        sonuclar_kolonu.controls = yeni_sonuclar

        # --- GRAFİK SEKMESİNİ DOLDUR ---
        grafik_kolonu.controls = [
            grafik_karti_olustur(
                "Likidite Oranları (x)",
                [
                    ("Cari Oran", oranlar["cari_oran"]),
                    ("Asit-Test Oranı", oranlar["asit_test"]),
                    ("Nakit Oranı", oranlar["nakit_orani"]),
                ],
                "x",
                "#2563EB",
            ),
            grafik_karti_olustur(
                "Kârlılık Oranları (%)",
                [
                    ("ROA (Aktif Kârlılığı)", oranlar["roa"]),
                    ("ROE (Özkaynak Kârlılığı)", oranlar["roe"]),
                    ("Net Kâr Marjı", oranlar["net_kar_marji"]),
                ],
                "%",
                "#059669",
            ),
            grafik_karti_olustur(
                "Faaliyet / Devir Hızları (x)",
                [
                    ("Stok Devir Hızı", oranlar["stok_devir"]),
                    ("Alacak Devir Hızı", oranlar["alacak_devir"]),
                    ("Aktif Devir Hızı", oranlar["aktif_devir"]),
                    ("Özkaynak Devir Hızı", oranlar["ozkaynak_devir"]),
                ],
                "x",
                "#7C3AED",
            ),
        ]

        bildirim_goster(f"Analiz tamamlandı: {veriler['sirket_adi']}", "#059669")
        sekme_degistir(1)

    def ornek_veri_yukle(_e=None):
        demo = ornek_veri_getir()
        for anahtar, deger in demo.items():
            giris_alanlari[anahtar].value = deger
        analiz_et()

    def formu_temizle(_e=None):
        for alan in giris_alanlari.values():
            alan.value = ""
        hata_kutusu.visible = False
        sonuclar_kolonu.controls = [
            ft.Container(
                content=ft.Text("Form temizlendi. Yeni veri girerek analiz yapabilirsiniz.", color="#475569", size=14),
                bgcolor="#FFFFFF",
                border=kenarlik_yap(1, "#E2E8F0"),
                border_radius=12,
                padding=24,
            )
        ]
        grafik_kolonu.controls = [
            ft.Container(
                content=ft.Text("Grafikler yeni analiz çalıştırıldığında burada görünecektir.", color="#475569", size=14),
                bgcolor="#FFFFFF",
                border=kenarlik_yap(1, "#E2E8F0"),
                border_radius=12,
                padding=24,
            )
        ]
        bildirim_goster("Form ve sonuçlar temizlendi.", "#475569")
        page.update()

    # Veri Girişi Kolonu
    veri_girisi_kontrolleri = [hata_kutusu]
    for grup_adi, alanlar in gruplar:
        veri_girisi_kontrolleri.append(form_grubu_olustur(grup_adi, alanlar))

    veri_girisi_kontrolleri.extend([
        buton_yap("Analiz Et ve Yorumla", analiz_et, "#2563EB"),
        ft.Row(
            spacing=10,
            controls=[
                buton_yap("Örnek Veri Yükle", ornek_veri_yukle, "#0F766E", expand=True),
                buton_yap("Formu Temizle", formu_temizle, "#64748B", expand=True),
            ],
        ),
    ])

    veri_girisi_kolonu = ft.Column(
        controls=veri_girisi_kontrolleri,
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    # =========================================================================
    # ANA SAYFA DÜZENİ (ÜST BAŞLIK + İÇERİK + ALT GEZİNME ÇUBUĞU)
    # =========================================================================
    gorunumler = [
        ft.Container(content=veri_girisi_kolonu, padding=12, expand=True, visible=True),
        ft.Container(content=sonuclar_kolonu, padding=12, expand=True, visible=False),
        ft.Container(content=grafik_kolonu, padding=12, expand=True, visible=False),
        ft.Container(content=rehber_kolonu, padding=12, expand=True, visible=False),
    ]

    ust_baslik = ft.Container(
        content=ft.Column(
            spacing=2,
            controls=[
                ft.Text(
                    "FİNANSAL ORAN ANALİZİ",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color="#2563EB",
                ),
                ft.Text(
                    "Likidite • Kârlılık (ROA/ROE) • Devir Hızları",
                    size=12,
                    color="#64748B",
                ),
            ],
        ),
        bgcolor="#FFFFFF",
        padding=14,
    )

    nav_etiketleri = ["Veri Girişi", "Sonuçlar", "Grafik", "Rehber"]
    nav_butonlari = []
    nav_kontrolleri = []

    for idx, etiket in enumerate(nav_etiketleri):
        secili = (idx == 0)
        yazi = ft.Text(
            etiket,
            size=12,
            color="#2563EB" if secili else "#64748B",
            weight=ft.FontWeight.BOLD if secili else ft.FontWeight.W_500,
            text_align=ft.TextAlign.CENTER,
        )
        kap = ft.Container(
            content=yazi,
            bgcolor="#EFF6FF" if secili else "#FFFFFF",
            border_radius=8,
            padding=10,
            alignment=ft.Alignment(0, 0),
            ink=True,
            expand=True,
            on_click=lambda _e, i=idx: sekme_degistir(i),
        )
        nav_butonlari.append((kap, yazi))
        nav_kontrolleri.append(kap)

    alt_menu = ft.Container(
        content=ft.Row(controls=nav_kontrolleri, spacing=6),
        bgcolor="#FFFFFF",
        border=kenarlik_yap(1, "#E2E8F0"),
        padding=8,
    )

    ana_duzen = ft.SafeArea(
        expand=True,
        content=ft.Column(
            spacing=0,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ust_baslik,
                ft.Divider(height=1, color="#E2E8F0"),
                ft.Container(
                    content=ft.Stack(controls=gorunumler, expand=True),
                    expand=True,
                ),
                alt_menu,
            ],
        ),
    )

    page.add(ana_duzen)


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)
