# TradingView → Telegram Relay

Jembatan kecil supaya alert TradingView bisa masuk ke Telegram. TradingView
mengirim POST teks polos ke "URL Webhook"; Telegram butuh format `chat_id` +
`text` sendiri — jadi relay ini yang menjembatani.

## 1. Buat bot Telegram

1. Buka Telegram, chat **@BotFather** → kirim `/newbot` → ikuti instruksinya.
2. Simpan **bot token** yang diberikan (format `123456789:AA...`).
3. Chat bot barumu sekali (kirim pesan apa saja, misalnya "hi") — Telegram
   butuh ini supaya bot boleh kirim pesan balik ke kamu.
4. Cari **chat_id** kamu: chat **@userinfobot**, dia akan membalas dengan
   `Id: <angka>`. Itu `CHAT_ID`-mu.

## 2. Konfigurasi

```
cd tools/tv-telegram-relay
cp .env.example .env
```

Isi `.env`:
- `BOT_TOKEN` — dari BotFather
- `CHAT_ID` — dari @userinfobot
- `RELAY_SECRET` — string acak bikinan sendiri (jadi bagian URL, mencegah
  orang lain nembak webhook-mu dan spam ke Telegram kamu)

## 3. Coba lokal dulu

```
pip install -r requirements.txt
set BOT_TOKEN=123456789:AA...        (PowerShell: $env:BOT_TOKEN="...")
set CHAT_ID=123456789
set RELAY_SECRET=rahasia123
python app.py
```

Tes dengan curl di terminal lain:

```
curl -X POST http://localhost:8787/webhook/rahasia123 -d "Test alert dari curl"
```

Kalau berhasil, pesan "📈 TradingView Alert ... Test alert dari curl" harus
muncul di chat Telegram kamu.

Supaya TradingView (di internet) bisa mencapai server yang masih jalan di
laptopmu, pakai **ngrok** sementara untuk testing:

```
ngrok http 8787
```

Pakai URL https yang diberikan ngrok + `/webhook/rahasia123` sebagai URL
Webhook di TradingView (langkah 5). URL ngrok gratis berubah tiap restart —
cuma cocok buat testing, bukan pemakaian permanen.

## 4. Deploy permanen (biar jalan 24/7)

Paling gampang pakai **Render.com** (ada free tier):

1. Push folder ini ke repo GitHub kamu (boleh repo sakura-tools ini juga).
2. Di Render: **New +** → **Web Service** → connect repo → pilih folder
   `tools/tv-telegram-relay`.
3. Build command: `pip install -r requirements.txt`
   Start command: `gunicorn app:app`
4. Tambahkan environment variables `BOT_TOKEN`, `CHAT_ID`, `RELAY_SECRET` di
   dashboard Render.
5. Deploy → dapat URL permanen seperti `https://xxx.onrender.com`.

Alternatif lain yang juga punya free tier: Railway.app, Fly.io, atau VPS
kamu sendiri (jalankan lewat `gunicorn app:app` + systemd/pm2 supaya auto-
restart).

## 5. Pasang di TradingView

Di dialog **Buat peringatan** → **Notifikasi** → centang **URL Webhook** →
isi:

```
https://<host-kamu>/webhook/<RELAY_SECRET>
```

Contoh: `https://xxx.onrender.com/webhook/rahasia123`

Simpan alert. Begitu alert terpicu, pesannya otomatis nyampe ke Telegram.

## Catatan keamanan

- Jangan commit file `.env` (sudah di-`.gitignore`).
- `RELAY_SECRET` bukan enkripsi kelas atas, cuma pencegah orang iseng.
  Jangan sebar URL webhook-mu ke publik.
