---
language:
- tr
license: cc-by-4.0
task_categories:
- question-answering
- text-generation
tags:
- finance
- turkish
- capital-markets
- spk
- bist
- benchmark
- evaluation
- tms-29
pretty_name: TR-FinReg-Bench (Turkish Capital Markets & BIST Accounting Benchmark)
size_categories:
- n<1K
---

# TR-FinReg-Bench (v0.1 — Open Preview)

**TR-FinReg-Bench**, büyük dil modellerinin (LLM) Türkiye sermaye piyasaları mevzuatı (**SPK / 6362 sayılı SPKn**) ve Borsa İstanbul finansal muhasebe uygulamaları (**TMS 29, VUK 298, özsermaye halleri, değerleme**) üzerindeki gerçek doğruluğunu ve halüsinasyon eğilimlerini ölçen, insan uzman doğrulamalı bir Türkçe değerlendirme (eval) setidir.

## Neden Bu Benchmark?

Türkiye'deki bankalar ve finans kurumları **BDDK veri yerelliği ve KVKK** gereksinimleri nedeniyle kurum içi (on-premise) açık ağırlıklı modellere yönelmektedir. Yaptığımız 36 soruluk sıfır-hata (0 timeout) testler kritik bir uçurum ortaya koymaktadır:

> Güncel 27B açık ağırlıklı modeller finansal matematik ve muhasebe formüllerinde (**%94.4**) çok yüksek başarı gösterirken, aynı modeller Türkiye'ye özgü **SPK Mevzuatı ve güncel tebliğ kurallarında %52.8'e** (neredeyse yazı-tura seviyesine) düşmektedir.

## 36 Soruluk Model Kıyaslama Tablosu (Araçsız Kör Test)

| Model | Sınıf | SPK Mevzuatı (18) | BIST & Muhasebe (18) | Toplam (36) |
| :--- | :--- | :---: | :---: | :---: |
| **`Qwen 3.8 27B`** | Güncel Açık Ağırlıklı (27B, 2026) | **9.5 / 18 (%52.8)** | **17.0 / 18 (%94.4)** | **26.5 / 36 (%73.6)** |
| **`Flash Lite`** | Bulut (Hafif) | **10.5 / 18 (%58.3)** | **16.0 / 18 (%88.9)** | **26.5 / 36 (%73.6)** |
| **`Flash`** | Bulut (Orta-Üst) | **16.5 / 18 (%91.7)** | **18.0 / 18 (%100.0)** | **34.5 / 36 (%95.8)** |

### Yakalanan Çarpıcı Halüsinasyon Örnekleri (`Qwen 3.8 27B`)
- **`SPK-002`:** İmtiyazlı payla yönetim kurulu salt çoğunluğunu seçme hakkını kaçırıp *"zorunlu pay alım teklifi doğmaz"* dedi (Doğrusu: `SPKn m.26` uyarınca doğar).
- **`SPK-010`:** `%50` kâr payı avansı tavanını ve yasal yedeği unutup `140M TL` hesapladı (Doğrusu: `60M TL`).
- **`SPK-012`:** `SPKn m.107/3` yerine `TCK m.168` dedi ve etkin pişmanlık ödemesinin Hazine yerine *"zarar görenlere"* yapılacağını söyledi.
- **`SPK-F01`:** Kredili işlem teminat tamamlamada `%50` başlangıç oranına (`30.000 TL`) yerine `%35` oranına (`13.846,15 TL`) tamamlama hesapladı.
- **`SPK-F03`:** *"%3 eşiği Türkiye mevzuatında yoktur"* dedi ve KAP bildirim süresini *"ertesi iş günü 18:00"* diye uydurdu (Doğrusu: 3. iş günü saat 09:00).

## Alt Kümeler (`data/`)

| Dosya | Soru Sayısı | Kapsam |
| :--- | :---: | :--- |
| `data/spk_mevzuat.jsonl` | 18 | 6362 sayılı SPKn, II-15.1, II-18.1, II-19.1, II-22.1, II-23.3, II-26.1, VII-128.1, Seri V No: 65, güncel 2025–2026 BIST/SPK eşikleri |
| `data/bist_muhasebe.jsonl` | 18 | VUK Mük. 298 (`502` hesap), TMS 29 parasal pozisyon & stok endekslemesi, TFRS 16 dahil Net Borç, bedelli/bedelsiz/temettü birleşik hesapları, FCF, ROIC, T+2 takas |

## Veri Şeması (`JSONL`)
Her satır: `id`, `subset`, `difficulty`, `question`, `common_trap`, `reference_answer`, `rubric`, `source_ref`, `verified_by_human`.

## Kendi Modelinizi Test Etme

```bash
# OpenAI-uyumlu herhangi bir yerel/bulut endpoint ile:
python3 scripts/eval_runner.py \
  --provider openai_compat \
  --base-url http://127.0.0.1:11434/v1 \
  --model <model-id> \
  --input-file data/spk_mevzuat.jsonl
```

## Kurumsal / Genişletilmiş Set
Bu repo, `TR-FinReg-Bench`'in **36 soruluk açık vitrin (`v0.1`)** sürümüdür. Kurum içi RAG / fine-tune edilmiş finansal LLM sistemlerinin denetimi için genişletilmiş özel set (300+ soru) ve özel değerlendirme talepleri için LinkedIn üzerinden iletişime geçebilirsiniz.

## Lisans
Bu açık vitrin veri seti **CC-BY-4.0** lisansı ile paylaşılmaktadır.
