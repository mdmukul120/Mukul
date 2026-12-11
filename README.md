# Mukul
Live TV sport open source streaming platform 

## 🏏 বাংলাদেশের সকল ক্রিকেটার — নাম, ছবি ও তথ্য (JSON)

পুরুষ (Test / ODI / T20I) এবং নারী (ODI / T20I) — বাংলাদেশের হয়ে আন্তর্জাতিক ম্যাচ খেলা
**২২৩ জন** ক্রিকেটারের নাম (ইংরেজি + বাংলা), ছবি, Wikipedia / Wikidata / ESPNcricinfo লিংক এক জায়গায়।

| ফাইল | লিংক |
| --- | --- |
| **JSON ডেটাসেট** | https://raw.githubusercontent.com/mdmukul120/Mukul/main/output/bangladesh_cricketers.json |
| GitHub-এ দেখুন | https://github.com/mdmukul120/Mukul/blob/main/output/bangladesh_cricketers.json |
| ছবিসহ গ্যালারি (HTML) | https://github.com/mdmukul120/Mukul/blob/main/output/bangladesh_cricketers.html |
| jsDelivr CDN (দ্রুত) | https://cdn.jsdelivr.net/gh/mdmukul120/Mukul@main/output/bangladesh_cricketers.json |

**বর্তমান কভারেজ:** ২২৩ জন · পুরুষ ১৭৫ · নারী ৪৮ · ছবি (মুক্ত লাইসেন্স) ৮০ · ESPNcricinfo প্রোফাইল লিংক ২১৭

### JSON স্ট্রাকচার

```json
{
  "meta": {
    "title_bn": "বাংলাদেশ জাতীয় ক্রিকেট দলের খেলোয়াড় তালিকা",
    "generated_at": "2026-12-11T18:07:00Z",
    "count": { "total": 223, "men": 175, "women": 48, "with_image": 80, "with_cricinfo": 217 }
  },
  "players": [
    {
      "id": "shakib-al-hasan",
      "name": "Shakib Al Hasan",
      "name_bn": "সাকিব আল হাসান",
      "gender": "men",
      "formats": ["Test", "ODI", "T20I"],
      "image": "https://.../Shakib_Al_Hasan.jpg",
      "image_original": "https://.../Shakib_Al_Hasan.jpg",
      "image_page": "https://commons.wikimedia.org/wiki/File:Shakib_Al_Hasan.jpg",
      "wikipedia": "https://en.wikipedia.org/wiki/Shakib_Al_Hasan",
      "wikidata": "https://www.wikidata.org/wiki/Q266104",
      "cricinfo": "https://www.espncricinfo.com/cricketers/shakib-al-hasan-56143"
    }
  ]
}
```

### আপডেট কীভাবে হয়

- **স্বয়ংক্রিয়:** প্রতি মাসের ১ তারিখে [`.github/workflows/cricketers.yml`](.github/workflows/cricketers.yml) চলে এবং JSON + HTML গ্যালারি নতুন করে তৈরি করে কমিট করে।
- **ম্যানুয়ালি:** Actions → *Bangladesh Cricketers Dataset (Names + Photos)* → **Run workflow**।
- **লোকালি:** `python bangladesh_cricketers.py`
- **স্ক্রিপ্ট:** [`bangladesh_cricketers.py`](bangladesh_cricketers.py)
- **ডেটা সূত্র:** Wikipedia ক্যাটাগরি → পেজ ছবি → Wikidata (P18) → Wikimedia Commons ক্যাটাগরি → নিবন্ধের ছবি → ESPNcricinfo প্রোফাইল লিংক

### নোট

- সব ছবি **মুক্ত লাইসেন্সে** Wikimedia Commons থেকে নেওয়া; প্রতিটি ছবির `image_page`-এ লাইসেন্স ও অ্যাট্রিবিউশন আছে।
- যেসব খেলোয়াড়ের মুক্ত-লাইসেন্স ছবি নেই, তাদের `image` ফিল্ড `null` — `wikipedia`/`cricinfo` লিংকে গেলে ছবি পাওয়া যাবে।
- বাংলা নাম: বাংলা উইকিপিডিয়ার শিরোনাম (২১৩ জন) অথবা নামের বাংলা প্রতিলিপি।
