# CricPlay — Android App Icon Pack

১০টি অ্যাপ আইকন, CricPlay লোগোর রঙ থেকেই তৈরি (সব PNG-তে ট্রান্সপারেন্ট ব্যাকগ্রাউন্ড)।

## ফাইল
| # | ফাইল | ধারণা |
|---|------|-------|
| 01 | `cricplay_icon_01.png` | ক্লাসিক ফ্ল্যাট: লাল ক্রিকেট বল + সাদা **C** |
| 02 | `cricplay_icon_02.png` | গ্রিন গ্রেডিয়েন্ট স্কয়ার্কল + বল + C |
| 03 | `cricplay_icon_03.png` | বল + রিং প্লে-বাটন (স্ট্রিমিং) |
| 04 | `cricplay_icon_04.png` | উইকেট + বেইল + ছোট বল |
| 05 | `cricplay_icon_05.png` | সবুজ swoosh-এ মোড়া বল |
| 06 | `cricplay_icon_06.png` | মিনিমাল / লাইট ভার্সন |
| 07 | `cricplay_icon_07.png` | ডার্ক গ্লাস + নিয়ন রিং (গেমিং লুক) |
| 08 | `cricplay_icon_08.png` | শুধু **C** মনোগ্রাম + বল (ফুল ট্রান্সপারেন্ট) |
| 09 | `cricplay_icon_09.png` | স্পিড-বল / মোশন ট্রেইল |
| 10 | `cricplay_icon_10.png` | ক্রেস্ট ব্যাজ |

- `cricplay_icon_XX.png` → 1024×1024 px (Play Store listing / master)
- `512/cricplay_icon_XX.png` → 512×512 px (Android `mipmap-xxxhdpi` / adaptive icon foreground)
- `preview.png` → সব ১০টি একসাথে

## রঙ (লোগো থেকে)
`#9CDD6E` · `#8ED25B` · `#55C749` · `#2FA937` · `#1F7F2A` · `#E83B3B` · `#C12D2B` · `#7E0D14` · `#FFFFFF`

## আবার জেনারেট করতে
```bash
python3 -m venv .venv && .venv/bin/pip install pillow
python3 assets/icons/generate_icons.py
```

## Android-এ ব্যবহার
```xml
<!-- res/mipmap-anydpi-v26/ic_launcher.xml -->
<adaptive-icon>
  <background android:drawable="@color/ic_launcher_background"/> <!-- #2FA937 -->
  <foreground android:drawable="@drawable/ic_launcher_foreground"/>
</adaptive-icon>
```
Foreground হিসেবে `512/` ফোল্ডারের PNG ব্যবহার করুন, আর ব্যাকগ্রাউন্ডে গ্রিন/রেড সলিড কালার দিলে লোগো ঠিকভাবে বসবে।
