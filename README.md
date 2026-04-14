# 🎬 OK.ru Video Uploader — Telegram Bot

`.mkv` files (100 MB – 2 GB) Telegram se ok.ru pe upload karo aur CDN link pao!

---

## ⚙️ Setup — Step by Step

### 1. Telegram credentials

| Var | Kahan se milega |
|---|---|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) → `/newbot` |
| `API_ID` / `API_HASH` | [my.telegram.org](https://my.telegram.org) → *API Development Tools* |
| `OWNER_ID` | [@userinfobot](https://t.me/userinfobot) se pata karo |

---

### 2. ok.ru App banana

1. **ok.ru account** banao (ya login karo): https://ok.ru
2. **Developer console** kholo: https://ok.ru/devaccess
3. **"Create App"** click karo → `External application` type chunno
4. App save karo — tumhe milega:
   - `Application ID`
   - `Public Key` → ye hai **`OK_APP_KEY`**
   - `Secret Key` → ye hai **`OK_SECRET_KEY`**

---

### 3. ok.ru Access Token banana ⬅️ (sabse important)

Browser mein ye URL open karo (values replace karo):

```
https://connect.ok.ru/oauth/authorize
  ?client_id=YOUR_APPLICATION_ID
  &scope=VALUABLE_ACCESS;VIDEO_CONTENT
  &response_type=token
  &redirect_uri=http://localhost
```

- Login karo → **"Allow"** click karo
- Browser redirect hoga kuch aisa:
  ```
  http://localhost/#access_token=tkn_XXXXXXXX&token_type=bearer&...
  ```
- URL mein se `access_token=tkn_XXXXXXXX` copy karo → ye hai **`OK_ACCESS_TOKEN`**

> ⚠️ Token expire hota hai (~90 days). Expire hone pe dobara ye step karo.

---

### 4. Install & Run

```bash
# Clone / files copy karo
cd okru_bot

# Dependencies install
pip install -r requirements.txt

# .env file banao
cp .env.example .env
# .env mein apni values fill karo

# Bot run karo
python bot.py
```

---

### 5. Railway pe deploy karna

```bash
# Procfile banao
echo "worker: python bot.py" > Procfile
```

Railway dashboard mein ye env vars add karo:
- `BOT_TOKEN`
- `API_ID`
- `API_HASH`
- `OK_ACCESS_TOKEN`
- `OK_APP_KEY`
- `OK_SECRET_KEY`

> **Note:** Pyrogram session file (`okru_bot.session`) Railway restarts pe delete ho jaata hai.
> Agar problem ho to MongoDB session storage add karo (mujhse poochho).

---

## 🤖 Bot Usage

1. Bot se `/start` karo
2. Koi bhi `.mkv` file send karo (100 MB – 2 GB)
3. Bot:
   - ⬇️ Telegram se download karega (progress dikhayega)
   - ⬆️ ok.ru pe upload karega
   - ⏳ Processing ka wait karega
   - ✅ CDN link + embed link dega

---

## 📁 Files

```
okru_bot/
├── bot.py          ← Telegram bot (Pyrogram)
├── okru.py         ← ok.ru API wrapper
├── requirements.txt
└── .env.example
```

---

## ❓ FAQ

**Q: 2GB se badi file?**
A: ok.ru ka limit ~4GB hai lekin Telegram MTProto 2GB tak allow karta hai.

**Q: Token expire ho gaya?**
A: Step 3 dobara karo, naya token `.env` mein update karo.

**Q: Video "PROCESSING" pe stuck hai?**
A: ok.ru 5–30 min leta hai encode karne mein. Bot 30 min tak poll karta rahega.

**Q: Session file kho gayi Railway pe?**
A: Mujhse poochho — MongoDB mein session store karne ka code dunga.

