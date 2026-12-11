# Mukul
Live TV sport open source streaming platform 

## 🏏 Bangladesh Cricketers Dataset (Names + Photos)

All international cricketers of Bangladesh — men (Test / ODI / T20I) and women (ODI / T20I) —
with English & Bengali names, photos (Wikimedia Commons), and profile links.

| File | Link |
| --- | --- |
| JSON dataset | https://raw.githubusercontent.com/mdmukul120/Mukul/main/output/bangladesh_cricketers.json |
| Photo gallery | https://github.com/mdmukul120/Mukul/blob/main/output/bangladesh_cricketers.html |

- Generator: [`bangladesh_cricketers.py`](bangladesh_cricketers.py)
- Auto-update workflow: [`.github/workflows/cricketers.yml`](.github/workflows/cricketers.yml) (monthly + manual)
- Sources: English Wikipedia categories → page images → Wikidata (P18) → Wikimedia Commons

JSON structure:

```json
{
  "meta": { "count": { "total": 0, "men": 0, "women": 0, "with_image": 0 } },
  "players": [
    {
      "id": "shakib-al-hasan",
      "name": "Shakib Al Hasan",
      "name_bn": "সাকিব আল হাসান",
      "gender": "men",
      "formats": ["Test", "ODI", "T20I"],
      "image": "https://...jpg",
      "image_original": "https://...jpg",
      "image_page": "https://commons.wikimedia.org/wiki/File:...",
      "wikipedia": "https://en.wikipedia.org/wiki/Shakib_Al_Hasan",
      "wikidata": "https://www.wikidata.org/wiki/Q266104"
    }
  ]
}
```

