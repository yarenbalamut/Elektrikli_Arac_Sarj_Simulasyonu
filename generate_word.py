# -*- coding: utf-8 -*-
"""
Elektrikli Araç Şarj Simülasyonu - Word Raporu Oluşturucu
README.md içeriğini ve PNG ekran görüntüleri ile Word belgesi üretir.
"""

import os
import sys
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

# UTF-8 çıktı garantisi
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCREENSHOTS_DIR = os.path.join(SCRIPT_DIR, "screenshots")
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "Elektrikli_Arac_Sarj_Simulasyonu_Raporu.docx")

# ─── Renk sabitleri ───
COLOR_DARK = RGBColor(0x0A, 0x0E, 0x1A)
COLOR_PRIMARY = RGBColor(0x1E, 0x40, 0xAF)
COLOR_ACCENT = RGBColor(0x00, 0x96, 0x88)
COLOR_BLACK = RGBColor(0x21, 0x21, 0x21)
COLOR_GRAY = RGBColor(0x60, 0x60, 0x60)
COLOR_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
COLOR_TABLE_HEADER = "1E40AF"
COLOR_TABLE_ALT = "F0F4FF"
COLOR_GREEN = RGBColor(0x2E, 0x7D, 0x32)
COLOR_RED = RGBColor(0xC6, 0x28, 0x28)


def set_cell_shading(cell, color_hex):
    """Hücre arka plan rengini ayarla."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def add_table_cell_text(cell, text, bold=False, color=COLOR_BLACK, size=10, align=WD_ALIGN_PARAGRAPH.LEFT):
    """Tablo hücresine biçimli metin ekle."""
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = "Calibri"
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)


def create_styled_table(doc, headers, rows, col_widths=None):
    """Stillendirilmiş tablo oluştur."""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Başlık satırı
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        add_table_cell_text(cell, header, bold=True, color=COLOR_WHITE, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_shading(cell, COLOR_TABLE_HEADER)

    # Veri satırları
    for r_idx, row_data in enumerate(rows):
        for c_idx, cell_text in enumerate(row_data):
            cell = table.rows[r_idx + 1].cells[c_idx]
            add_table_cell_text(cell, str(cell_text), size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
            if r_idx % 2 == 0:
                set_cell_shading(cell, COLOR_TABLE_ALT)

    # Tablo kenarlıkları
    tbl = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else parse_xml(f'<w:tblPr {nsdecls("w")}/>')
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '  <w:left w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '  <w:right w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

    if col_widths:
        for r in table.rows:
            for i, w in enumerate(col_widths):
                r.cells[i].width = Cm(w)

    return table


def add_heading_styled(doc, text, level=1):
    """Stillendirilmiş başlık ekle."""
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = COLOR_PRIMARY
        run.font.name = "Calibri"
    return h


def add_paragraph_styled(doc, text, bold=False, italic=False, size=11, color=COLOR_BLACK, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6):
    """Stillendirilmiş paragraf ekle."""
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = "Calibri"
    return p


def add_image_with_caption(doc, image_path, caption, width=Inches(6.2)):
    """Resim ve altyazı ekle."""
    if os.path.exists(image_path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(image_path, width=width)

        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(12)
        run_cap = cap.add_run(caption)
        run_cap.font.size = Pt(9)
        run_cap.font.italic = True
        run_cap.font.color.rgb = COLOR_GRAY
        run_cap.font.name = "Calibri"
    else:
        add_paragraph_styled(doc, f"[Görsel bulunamadı: {image_path}]", italic=True, color=COLOR_RED)


def add_info_box(doc, text, box_type="info"):
    """Bilgi kutusu ekle."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    if box_type == "warning":
        prefix = "⚠ UYARI: "
    elif box_type == "note":
        prefix = "📌 NOT: "
    else:
        prefix = "ℹ "
    run = p.add_run(prefix + text)
    run.font.size = Pt(10)
    run.font.italic = True
    run.font.color.rgb = COLOR_GRAY
    run.font.name = "Calibri"
    # Sol kenarlığı simüle et
    pPr = p._p.get_or_add_pPr()
    ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="360"/>')
    pPr.append(ind)
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:left w:val="single" w:sz="24" w:space="8" w:color="1E40AF"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)


def add_bullet(doc, text, bold_prefix="", size=11):
    """Madde işareti ekle."""
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        run_b = p.add_run(bold_prefix)
        run_b.font.bold = True
        run_b.font.size = Pt(size)
        run_b.font.name = "Calibri"
        run_b.font.color.rgb = COLOR_BLACK
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.name = "Calibri"
    run.font.color.rgb = COLOR_BLACK
    return p


def create_cover_page(doc):
    """Kapak sayfası oluştur."""
    # Üst boşluk
    for _ in range(6):
        doc.add_paragraph()

    # Başlık
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("ELEKTRİKLİ ARAÇ ŞARJ İSTASYONU\nSİMÜLASYONU")
    run.font.size = Pt(32)
    run.font.bold = True
    run.font.color.rgb = COLOR_PRIMARY
    run.font.name = "Calibri"

    # Alt başlık
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(8)
    run2 = p2.add_run("AC/DC Şarj Üniteleri • Kuyruk Yönetimi\nRezarvasyon Sistemi • Saatlik Yoğunluk Senaryosu")
    run2.font.size = Pt(16)
    run2.font.color.rgb = COLOR_ACCENT
    run2.font.name = "Calibri"

    # Çizgi
    p_line = doc.add_paragraph()
    p_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_line.paragraph_format.space_before = Pt(30)
    p_line.paragraph_format.space_after = Pt(30)
    run_line = p_line.add_run("_" * 60)
    run_line.font.color.rgb = COLOR_PRIMARY
    run_line.font.size = Pt(12)

    # Bilgi alanı
    info_lines = [
        ("Ad Soyad:", "Yaren Balamut"),
        ("Ders:", "Benzetim Programlama"),
        ("Tarih:", "Mayıs 2026"),
    ]
    for label, value in info_lines:
        p_info = doc.add_paragraph()
        p_info.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_info.paragraph_format.space_after = Pt(4)
        run_label = p_info.add_run(label + "  ")
        run_label.font.size = Pt(14)
        run_label.font.bold = True
        run_label.font.color.rgb = COLOR_BLACK
        run_label.font.name = "Calibri"
        run_value = p_info.add_run(value)
        run_value.font.size = Pt(14)
        run_value.font.color.rgb = COLOR_GRAY
        run_value.font.name = "Calibri"

    # Alt boşluk ile teknoloji badge
    for _ in range(4):
        doc.add_paragraph()
    p_tech = doc.add_paragraph()
    p_tech.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_tech = p_tech.add_run("Python 3  |  SimPy 4.1.1  |  Flask 3.1.0  |  Chart.js 4.4.4  |  AC/DC Şarj")
    run_tech.font.size = Pt(10)
    run_tech.font.color.rgb = COLOR_GRAY
    run_tech.font.name = "Calibri"
    run_tech.font.italic = True

    doc.add_page_break()


def create_toc(doc):
    """İçindekiler sayfası oluştur."""
    add_heading_styled(doc, "İçindekiler", level=1)

    toc_items = [
        "1. Proje Hakkında",
        "2. Amaç ve Hedefler",
        "3. Kullanılan Teknolojiler",
        "4. Sistem Mimarisi",
        "5. Simülasyon Parametreleri",
        "6. AC/DC Şarj Üniteleri",
        "7. Kuyruktan Vazgeçme Mekanizması",
        "8. Saatlik Yoğunluk Senaryosu",
        "9. Rezervasyon Sistemi",
        "10. Öncelik Sistemi",
        "11. Kurulum ve Çalıştırma",
        "12. Dashboard Görünümü ve Ekran Görüntüleri",
        "13. Sonuç ve Değerlendirme",
    ]
    for item in toc_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(item)
        run.font.size = Pt(12)
        run.font.name = "Calibri"
        run.font.color.rgb = COLOR_BLACK
        # Sol girinti
        pPr = p._p.get_or_add_pPr()
        ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="720"/>')
        pPr.append(ind)

    doc.add_page_break()


def main():
    doc = Document()

    # ─── Sayfa ayarları ───
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    # Varsayılan font ayarla
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)
    font.color.rgb = COLOR_BLACK

    # ════════════════════════════════════════════
    # KAPAK SAYFASI
    # ════════════════════════════════════════════
    create_cover_page(doc)

    # ════════════════════════════════════════════
    # İÇİNDEKİLER
    # ════════════════════════════════════════════
    create_toc(doc)

    # ════════════════════════════════════════════
    # 1. PROJE HAKKINDA
    # ════════════════════════════════════════════
    add_heading_styled(doc, "1. Proje Hakkında", level=1)

    add_paragraph_styled(doc,
        "Bu proje, SimPy kesikli olay simülasyon kütüphanesi ve Flask web çatısı kullanılarak "
        "geliştirilmiş kapsamlı bir Elektrikli Araç Şarj İstasyonu Simülasyonu'dur. "
        "Simülasyon, AC (7-24 kW) ve DC (50-350 kW) şarj üniteleri, kuyruktan vazgeçme mekanizması, "
        "saatlik trafik yoğunluk senaryosu ve rezervasyon sistemi içerir."
    )

    add_paragraph_styled(doc,
        "Proje, canlı bir web dashboard üzerinden gerçek zamanlı olarak izlenebilen, "
        "etkileşimli ve parametre ayarlanabilir bir simülasyon ortamı sunar. "
        "Araçların batarya kapasitelerine göre şarj süreleri dinamik hesaplanır."
    )

    # ════════════════════════════════════════════
    # 2. AMAÇ VE HEDEFLER
    # ════════════════════════════════════════════
    add_heading_styled(doc, "2. Amaç ve Hedefler", level=1)

    create_styled_table(doc,
        ["Hedef", "Açıklama"],
        [
            ["AC/DC Şarj", "AC (7-24 kW, ucuz/yavaş) ve DC (50-350 kW, pahalı/hızlı) şarj desteği"],
            ["Kuyruk Yönetimi", "20 dk'dan fazla bekleyen araçların kuyruktan ayrılması"],
            ["Yoğunluk Senaryosu", "Sabah-akşam saatlerine göre değişen trafik yoğunluğu"],
            ["Rezervasyon", "Araç tipi ve şarj tipi seçilerek öncelikli rezervasyon yapma"],
            ["Öncelik Yönetimi", "Batarya seviyesi ve rezervasyon durumuna göre önceliklendirme"],
            ["Optimal Analiz", "Farklı ünite sayılarıyla karşılaştırmalı analiz"],
        ],
        col_widths=[4, 12]
    )

    # ════════════════════════════════════════════
    # 3. KULLANILAN TEKNOLOJİLER
    # ════════════════════════════════════════════
    add_heading_styled(doc, "3. Kullanılan Teknolojiler", level=1)

    create_styled_table(doc,
        ["Teknoloji", "Versiyon", "Kullanım Amacı"],
        [
            ["Python", "3.13", "Ana programlama dili"],
            ["SimPy", "4.1.1", "Kesikli olay simülasyonu (PriorityResource)"],
            ["Flask", "3.1.0", "Web sunucusu ve API endpoints"],
            ["Chart.js", "4.4.4", "Gerçek zamanlı grafik görselleştirme"],
            ["SSE", "-", "Server-Sent Events ile canlı veri akışı"],
            ["HTML/CSS/JS", "-", "Dashboard arayüzü (dark theme)"],
        ],
        col_widths=[3.5, 2.5, 10]
    )

    # ════════════════════════════════════════════
    # 4. SİSTEM MİMARİSİ
    # ════════════════════════════════════════════
    add_heading_styled(doc, "4. Sistem Mimarisi", level=1)

    add_paragraph_styled(doc,
        "Sistem üç katmanlı bir mimari üzerine kuruludur:"
    )

    add_heading_styled(doc, "Kullanıcı Katmanı (Tarayıcı)", level=2)
    add_bullet(doc, " Canlı Dashboard (index.html) – KPI kartları, grafikler, şarj ünite görselleri", bold_prefix="Arayüz:")
    add_bullet(doc, " Slider'lar ile dinamik parametre ayarlama", bold_prefix="Kontrol:")
    add_bullet(doc, " Chart.js ile bekleme süresi trendi ve doluluk grafikleri", bold_prefix="Grafikler:")

    add_heading_styled(doc, "Sunucu Katmanı (Flask – app.py)", level=2)
    add_bullet(doc, " /api/start, /api/stop, /api/pause – Simülasyon kontrolü", bold_prefix="REST API:")
    add_bullet(doc, " /api/stream – Server-Sent Events ile canlı veri akışı", bold_prefix="SSE:")
    add_bullet(doc, " /api/optimize – Toplu analiz çalıştırma", bold_prefix="Optimizasyon:")

    add_heading_styled(doc, "Simülasyon Motoru (SimPy – simulation.py)", level=2)
    add_bullet(doc, " DC şarj üniteleri için öncelikli kaynak yönetimi", bold_prefix="PriorityResource:")
    add_bullet(doc, " Poisson süreci ile rastgele araç üretimi", bold_prefix="Araç Üreteci:")
    add_bullet(doc, " Enerji hesabına dayalı dinamik süre belirleme", bold_prefix="Şarj Süreci:")

    # ════════════════════════════════════════════
    # 5. SİMÜLASYON PARAMETRELERİ
    # ════════════════════════════════════════════
    add_heading_styled(doc, "5. Simülasyon Parametreleri", level=1)

    add_heading_styled(doc, "Ayarlanabilir Parametreler", level=2)

    create_styled_table(doc,
        ["Parametre", "Varsayılan", "Aralık", "Açıklama"],
        [
            ["AC Şarj Ünitesi", "2", "0 – 6", "AC şarj ünite sayısı"],
            ["DC Şarj Ünitesi", "3", "1 – 10", "DC hızlı şarj ünite sayısı"],
            ["AC Şarj Gücü", "22 kW", "7 – 24 kW", "AC şarj çıkış gücü"],
            ["DC Şarj Gücü", "150 kW", "50 – 350 kW", "DC hızlı şarj çıkış gücü"],
            ["Araç Geliş Aralığı", "5 dk", "1 – 15 dk", "Poisson dağılımlı ortalama geliş süresi"],
            ["Simülasyon Süresi", "8 saat", "1 – 24 saat", "Toplam simülasyon zaman penceresi"],
            ["Başlangıç Saati", "06:00", "0 – 23", "Simülasyonun başladığı saat"],
            ["Hız Çarpanı", "5x", "1x – 50x", "Görselleştirme hızı"],
            ["Kuyruk Vazgeçme", "20 dk", "Sabit", "Maksimum bekleme toleransı"],
        ],
        col_widths=[3.5, 2.5, 2.5, 7.5]
    )

    add_heading_styled(doc, "Araç Tipleri ve Batarya Kapasiteleri", level=2)

    create_styled_table(doc,
        ["Araç Tipi", "Min Kapasite (kWh)", "Max Kapasite (kWh)"],
        [
            ["Sedan", "40", "60"],
            ["SUV", "60", "85"],
            ["Ticari", "80", "100"],
            ["Hatchback", "30", "50"],
            ["Pickup", "70", "110"],
        ],
        col_widths=[5, 5.5, 5.5]
    )

    # ════════════════════════════════════════════
    # 6. AC/DC ŞARJ ÜNİTELERİ
    # ════════════════════════════════════════════
    add_heading_styled(doc, "6. AC/DC Şarj Üniteleri", level=1)

    add_paragraph_styled(doc,
        "Simülasyon iki farklı şarj ünitesi tipini destekler. AC üniteleri daha ucuz ancak yavaş, "
        "DC üniteleri ise daha pahalı ancak hızlı şarj sunar."
    )

    create_styled_table(doc,
        ["Özellik", "AC Şarj", "DC Şarj"],
        [
            ["Güç Aralığı", "7 – 24 kW", "50 – 350 kW"],
            ["Fiyat (₺/kWh)", "4.50 ₺", "8.75 ₺"],
            ["Verimlilik", "%88", "%92"],
            ["Şarj Hızı", "Yavaş (saatler)", "Hızlı (dakikalar)"],
            ["Örnek Süre (50 kWh)", "~2.6 saat", "~22 dakika"],
            ["Kullanım Senaryosu", "Uzun park, gece şarj", "Hızlı mola, acil ihtiyaç"],
        ],
        col_widths=[4, 6, 6]
    )

    add_paragraph_styled(doc, "Şarj Süresi Hesaplama Formülü:", bold=True)
    add_paragraph_styled(doc,
        "Enerji (kWh) = (Hedef% - Mevcut%) / 100 × Batarya Kapasitesi\n"
        "Süre (saat) = Enerji / (Şarj Gücü × Verimlilik)"
    )

    add_info_box(doc, "Araçlar batarya seviyesine göre otomatik olarak AC veya DC'ye yönlendirilir. "
        "Bataryası %15 altında olan araçlar doğrudan DC'ye gider.")

    # ════════════════════════════════════════════
    # 7. KUYRUKTAN VAZGEÇME
    # ════════════════════════════════════════════
    add_heading_styled(doc, "7. Kuyruktan Vazgeçme Mekanizması", level=1)

    add_paragraph_styled(doc,
        "Gerçek dünyada olduğu gibi, kuyrukta çok uzun bekleyen araçlar istasyondan ayrılır. "
        "Simülasyonda bu eşik 20 dakika olarak belirlenmiştir."
    )

    add_bullet(doc, " Araç kuyruğa girer ve beklemeye başlar", bold_prefix="1. Geliş:")
    add_bullet(doc, " 20 dakika içinde şarj ünitesi boşalmazsa araç kuyruktan ayrılır", bold_prefix="2. Zamanaşımı:")
    add_bullet(doc, " Ayrılan araçlar 'Kuyruktan Ayrılanlar' panelinde görüntülenir", bold_prefix="3. Kayıt:")
    add_bullet(doc, " Bekleme süresi, araç tipi ve şarj tipi bilgileri saklanır", bold_prefix="4. İstatistik:")

    add_info_box(doc, "Kuyruktan vazgeçme oranı, istasyonun kapasitesinin yeterliliğini ölçmek "
        "için önemli bir performans göstergesidir.", "note")

    # ════════════════════════════════════════════
    # 8. SAATLİK YOĞUNLUK
    # ════════════════════════════════════════════
    add_heading_styled(doc, "8. Saatlik Yoğunluk Senaryosu", level=1)

    add_paragraph_styled(doc,
        "Gerçek dünya trafik paternlerini modellemek için 24 saatlik bir yoğunluk senaryosu "
        "uygulanır. Sabah saatlerinde trafik az, akşam saatlerinde yoğundur."
    )

    create_styled_table(doc,
        ["Saat Dilimi", "Yoğunluk", "Çarpan", "Açıklama"],
        [
            ["00:00 – 05:00", "Çok düşük", "x0.05 – x0.20", "Gece saatleri, minimum trafik"],
            ["06:00 – 09:00", "Artan", "x0.40 – x0.85", "Sabah işe gidiş saatleri"],
            ["10:00 – 14:00", "Orta-yüksek", "x0.60 – x1.00", "Gün ortası, öğle molası"],
            ["15:00 – 16:00", "Orta", "x0.65 – x0.80", "Öğleden sonra"],
            ["17:00 – 19:00", "En yoğun", "x1.20 – x1.40", "Akşam trafiği, pik saatler"],
            ["20:00 – 23:00", "Azalan", "x0.30 – x1.10", "Gece geç, düşen trafik"],
        ],
        col_widths=[3.5, 3, 3, 6.5]
    )

    add_paragraph_styled(doc,
        "Yoğunluk çarpanı, araç geliş aralığını doğrudan etkiler. Örneğin x1.40 çarpanı ile "
        "araçlar normalden %40 daha sık gelir.", italic=True, color=COLOR_GRAY
    )

    # ════════════════════════════════════════════
    # 9. REZERVASYON SİSTEMİ
    # ════════════════════════════════════════════
    add_heading_styled(doc, "9. Rezervasyon Sistemi", level=1)

    add_paragraph_styled(doc,
        "Kullanıcılar araç tipi ve şarj tipi (AC/DC) seçerek önceden rezervasyon yapabilir. "
        "Rezervasyonlu araçlar en yüksek öncelik seviyesi olan P0 ile kuyruğa girer."
    )

    add_bullet(doc, " Araç tipi (Sedan, SUV, Ticari, Hatchback, Pickup) seçilir", bold_prefix="1. Araç Seçimi:")
    add_bullet(doc, " Şarj tipi (AC veya DC) belirlenir", bold_prefix="2. Şarj Tipi:")
    add_bullet(doc, " Rezervasyon sisteme kaydedilir ve P0 önceliği atanır", bold_prefix="3. Kayıt:")
    add_bullet(doc, " Aktif, Kullanıldı veya Süresi Doldu olarak takip edilir", bold_prefix="4. Durum:")

    add_info_box(doc, "Sistem otomatik olarak da rastgele rezervasyonlar oluşturur "
        "ve bu araçlar geldiğinde öncelikli olarak şarj edilir.")

    # ════════════════════════════════════════════
    # 10. ÖNCELİK SİSTEMİ
    # ════════════════════════════════════════════
    add_heading_styled(doc, "10. Öncelik Sistemi", level=1)

    add_paragraph_styled(doc,
        "Simülasyon, PriorityResource kullanarak batarya seviyesi ve rezervasyon durumuna göre "
        "5 kademeli önceliklendirme uygular."
    )

    create_styled_table(doc,
        ["Öncelik", "Seviye", "Koşul", "Açıklama"],
        [
            ["P0", "Rezervasyon", "Rezervasyonlu", "En yüksek öncelik, önceden yer ayırtmış"],
            ["P1", "Acil", "< %10 batarya", "Bataryası kritik seviyede"],
            ["P2", "Yüksek", "%10 – %20 batarya", "Düşük batarya, yüksek öncelik"],
            ["P3", "Normal", "%20 – %30 batarya", "Standart şarj ihtiyacı"],
            ["P4", "Düşük", "> %30 batarya", "Yeterli batarya, en düşük öncelik"],
        ],
        col_widths=[2, 2.5, 3.5, 8]
    )

    add_info_box(doc, "20 dakikadan fazla bekleyen araçlar otomatik olarak kuyruktan ayrılır.", "warning")

    # ════════════════════════════════════════════
    # 11. KURULUM VE ÇALIŞTIRMA
    # ════════════════════════════════════════════
    add_heading_styled(doc, "11. Kurulum ve Çalıştırma", level=1)

    add_heading_styled(doc, "Gereksinimler", level=2)
    add_bullet(doc, " 3.8+", bold_prefix="Python")
    add_bullet(doc, " paket yöneticisi", bold_prefix="pip")

    add_heading_styled(doc, "Terminal Komutları", level=2)

    commands = [
        "# 1. Sanal ortam oluştur",
        "python -m venv venv",
        "",
        "# 2. Sanal ortamı aktifleştir (Windows)",
        "venv\\Scripts\\activate",
        "",
        "# 3. Bağımlılıkları kur",
        "pip install -r requirements.txt",
        "",
        "# 4. Uygulamayı başlat",
        "python app.py",
    ]

    for cmd in commands:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(cmd)
        run.font.size = Pt(10)
        run.font.name = "Consolas"
        if cmd.startswith("#"):
            run.font.color.rgb = COLOR_GRAY
            run.font.italic = True
        else:
            run.font.color.rgb = COLOR_PRIMARY
            run.font.bold = True
        pPr = p._p.get_or_add_pPr()
        ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="720"/>')
        pPr.append(ind)

    add_paragraph_styled(doc, "Tarayıcıda http://127.0.0.1:5000 adresine giderek dashboard kullanılabilir.")
    doc.add_page_break()

    # ════════════════════════════════════════════
    # 12. DASHBOARD GÖRÜNÜMÜ
    # ════════════════════════════════════════════
    add_heading_styled(doc, "12. Dashboard Görünümü ve Ekran Görüntüleri", level=1)

    add_heading_styled(doc, "Başlangıç Durumu", level=2)
    add_paragraph_styled(doc,
        "Dashboard açıldığında, AC ve DC şarj üniteleri, saatlik yoğunluk grafiği, "
        "rezervasyon paneli ve kontrol ayarları görüntülenir."
    )
    add_image_with_caption(doc,
        os.path.join(SCREENSHOTS_DIR, "01_dashboard_baslangic.png"),
        "Şekil 1: Dashboard Başlangıç Durumu – AC/DC üniteleri, saatlik yoğunluk grafiği ve kontroller"
    )

    add_heading_styled(doc, "Simülasyon Çalışırken – Üst Bölüm", level=2)
    add_paragraph_styled(doc,
        "Simülasyon aktif çalışırken 6 KPI kartı güncellenir: Şarj Edilen, Ort. Bekleme, "
        "Doluluk, Vazgeçen, >15dk Bekleyen ve Gelir (₺)."
    )
    add_image_with_caption(doc,
        os.path.join(SCREENSHOTS_DIR, "03_simulasyon_aktif_ust.png"),
        "Şekil 2: Simülasyon Aktif – KPI kartları, şarj üniteleri ve kuyruk durumu"
    )

    add_paragraph_styled(doc, "Dashboard Bileşenleri:", bold=True)
    add_bullet(doc, " 6 KPI kartı (şarj edilen, bekleme, doluluk, vazgeçen, >15dk, gelir)", bold_prefix="KPI:")
    add_bullet(doc, " AC ve DC ünitelerin ayrı ayrı durumu ve ilerleme çubuğu", bold_prefix="Şarj Üniteleri:")
    add_bullet(doc, " Öncelik renkli araç kartları, AC/DC bilgisiyle", bold_prefix="Bekleme Kuyruğu:")
    add_bullet(doc, " 20dk+ bekleyip ayrılan araçlar listesi", bold_prefix="Kuyruktan Ayrılanlar:")

    add_heading_styled(doc, "Alt Bölüm – Grafikler ve Vazgeçenler", level=2)
    add_paragraph_styled(doc,
        "Dashboard'un alt kısmında bekleme süresi trendi, doluluk/kuyruk grafiği, "
        "kuyruktan ayrılanlar paneli ve olay günlüğü yer alır."
    )
    add_image_with_caption(doc,
        os.path.join(SCREENSHOTS_DIR, "05_simulasyon_alt_grafikler.png"),
        "Şekil 3: Grafikler, Kuyruktan Ayrılanlar, Rezervasyonlar ve Olay Günlüğü"
    )

    add_paragraph_styled(doc, "Grafik Açıklamaları:", bold=True)
    add_bullet(doc, " Yeşil: Ort. bekleme, Kırmızı: Max bekleme, Sarı: 15dk hedef", bold_prefix="Bekleme Trendi:")
    add_bullet(doc, " Mavi: Doluluk %, Mor: Kuyruk uzunluğu", bold_prefix="Doluluk & Kuyruk:")

    doc.add_page_break()

    # ════════════════════════════════════════════
    # 13. SONUÇ VE DEĞERLENDİRME
    # ════════════════════════════════════════════
    add_heading_styled(doc, "13. Sonuç ve Değerlendirme", level=1)

    add_heading_styled(doc, "Temel Bulgular", level=2)

    add_paragraph_styled(doc, "1. AC/DC ayrımı gerçekçi sonuçlar sağlar:", bold=True)
    add_paragraph_styled(doc,
        "AC üniteleri uzun şarj süreleri nedeniyle kuyruk oluşumuna katkıda bulunurken, "
        "DC üniteleri hızlı şarj ile bekleme sürelerini minimize eder."
    )

    add_paragraph_styled(doc, "2. Kuyruktan vazgeçme mekanizması etkilidir:", bold=True)
    add_paragraph_styled(doc,
        "20 dakikalık eşik ile müşteri memnuniyetsizliği ölçülebilir hale gelir. "
        "Vazgeçme oranı, istasyon kapasitesinin yeterliliğini doğrudan gösterir."
    )

    add_paragraph_styled(doc, "3. Saatlik yoğunluk senaryosu gerçekçidir:", bold=True)
    add_paragraph_styled(doc,
        "Sabah saatlerinde düşük, akşam saatlerinde yüksek trafik yoğunluğu ile "
        "gerçek dünya koşulları başarıyla simüle edilmektedir."
    )

    add_paragraph_styled(doc, "4. Rezervasyon sistemi kuyruk yönetimini iyileştirir:", bold=True)
    add_paragraph_styled(doc,
        "P0 öncelikli rezervasyonlar ile planlı şarj talepleri hızlıca karşılanır, "
        "bu da genel müşteri memnuniyetini artırır."
    )

    add_heading_styled(doc, "Projenin Katkıları", level=2)

    add_bullet(doc, "AC ve DC şarj ünitelerinin karşılaştırmalı analizi")
    add_bullet(doc, "Kuyruktan vazgeçme ile gerçekçi müşteri davranışı modelleme")
    add_bullet(doc, "24 saatlik trafik yoğunluk senaryosu ile dinamik simülasyon")
    add_bullet(doc, "Rezervasyon sistemi ile planlı şarj yönetimi")
    add_bullet(doc, "Gerçek zamanlı web dashboard ile canlı izleme")
    add_bullet(doc, "Fiyatlandırma ve gelir takibi (₺/kWh)")

    # ─── Son sayfa: imza ───
    doc.add_paragraph()
    doc.add_paragraph()
    p_final = doc.add_paragraph()
    p_final.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_final.paragraph_format.space_before = Pt(40)
    run_f = p_final.add_run("_" * 50)
    run_f.font.color.rgb = COLOR_PRIMARY

    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_n = p_name.add_run("Yaren Balamut")
    run_n.font.size = Pt(14)
    run_n.font.bold = True
    run_n.font.color.rgb = COLOR_BLACK
    run_n.font.name = "Calibri"

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_c = p_course.add_run("Benzetim Programlama | 2026")
    run_c.font.size = Pt(12)
    run_c.font.color.rgb = COLOR_GRAY
    run_c.font.name = "Calibri"

    # ─── Kaydet ───
    doc.save(OUTPUT_FILE)
    print(f"✅ Word belgesi başarıyla oluşturuldu: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

