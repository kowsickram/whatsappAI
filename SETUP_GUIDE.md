# Backero Private Limited — WhatsApp AI Bot
## Complete Setup & Deployment Guide

---

## What This Bot Does

| Feature | Details |
|---|---|
| Bot Name | BELLA (Backero's AI Assistant) |
| Languages | English + Tamil (auto-detected) |
| Welcome | Interactive buttons on first message |
| FAQ replies | Powered by Groq AI (Llama 3, free) |
| Lead capture | Saved to Google Sheets automatically |
| Appointment booking | Saves name + phone + preferred time |
| Hosting | Render.com free tier |
| API Cost | ₹0 (inbound replies are free) |

---

## STEP 1 — Meta Developer Setup

1. Go to https://developers.facebook.com
2. Log in with your Facebook account → Register as developer
3. Click **My Apps → Create App → Business**
4. Under "Add Products", click **Set up** under WhatsApp
5. Note your:
   - `Phone Number ID`
   - `WhatsApp Business Account ID`
6. Generate a permanent token:
   - Go to Meta Business Manager → Settings → System Users
   - Create system user → Add asset (your WhatsApp app) → Full control
   - Generate Token → Never expire → Copy it

---

## STEP 2 — Get Free Groq API Key

1. Go to https://console.groq.com
2. Sign up (free) → Create API Key
3. Copy the key (starts with `gsk_...`)
4. Free limit: 14,400 requests/day — more than enough

---

## STEP 3 — Set Up Google Sheets CRM

1. Create a new Google Sheet at https://sheets.google.com
   - Name it: **Backero WhatsApp CRM**
2. Go to **Extensions → Apps Script**
3. Delete default code, paste entire contents of `google_sheets_script.gs`
4. Click **Save** → **Deploy → New Deployment**
   - Type: Web App
   - Execute as: **Me**
   - Who has access: **Anyone**
5. Click Deploy → Authorize → Copy the Web App URL
6. Save this URL — you'll use it as `SHEETS_WEBHOOK_URL`

---

## STEP 4 — Deploy to Render (Free)

1. Create a GitHub repo and push all files:
   ```
   backero_whatsapp/
   ├── app.py
   ├── requirements.txt
   └── render.yaml
   ```

2. Go to https://render.com → Sign up free
3. New → Web Service → Connect GitHub repo
4. Set these Environment Variables:

   | Variable | Value |
   |---|---|
   | `WHATSAPP_TOKEN` | Your Meta System User token |
   | `PHONE_NUMBER_ID` | From Meta Developer Dashboard |
   | `GROQ_API_KEY` | From console.groq.com |
   | `VERIFY_TOKEN` | `backero_verify_2024` |
   | `SHEETS_WEBHOOK_URL` | Google Apps Script Web App URL |

5. Click **Create Web Service**
6. Wait ~2 minutes for deployment
7. Copy your Render URL: `https://backero-whatsapp-bot.onrender.com`

---

## STEP 5 — Register Webhook with Meta

1. In Meta Developer Dashboard → WhatsApp → Configuration
2. **Webhook → Edit**:
   - Callback URL: `https://backero-whatsapp-bot.onrender.com/webhook`
   - Verify Token: `backero_verify_2024`
3. Click **Verify and Save**
4. Under Webhook Fields → Subscribe to: `messages`

---

## STEP 6 — Add Your Real Business Number

1. Meta Dashboard → WhatsApp → Phone Numbers → **Add Phone Number**
2. Enter your business number → Verify via OTP
3. Submit **Business Verification** on Meta Business Manager
   - Upload: GST certificate or Incorporation certificate
   - Takes 1–3 business days

---

## STEP 7 — Test Your Bot

Send a WhatsApp message to your number. You should see:
- Welcome message with 3 buttons (Products / Quote / Callback)
- AI replies in English or Tamil based on your language
- Lead data appearing in Google Sheets

---

## How Leads Are Captured

The bot automatically detects when a customer:
1. Asks for pricing / quote → collects name, company, product, quantity → saves to **Leads** sheet
2. Asks to book a callback → collects name, phone, preferred time → saves to **Appointments** sheet

---

## Customise for Backero

Edit these sections in `app.py`:

### Update product list:
```python
PRODUCTS & SERVICES:
1. Skincare products — [your specific products]
...
```

### Update pricing / MOQ:
```python
MINIMUM ORDER QUANTITY (MOQ):
- Private label: 500 units per product  ← change this
```

### Update contact info:
```python
CONTACT:
Email: info@backero.in  ← update
Website: www.backero.in  ← update
```

---

## Zero Cost Breakdown

| Component | Cost |
|---|---|
| Meta Cloud API | ₹0 (inbound replies free) |
| Groq AI (Llama 3) | ₹0 (14,400 req/day free) |
| Render.com hosting | ₹0 (free tier) |
| Google Sheets CRM | ₹0 |
| **Total monthly cost** | **₹0** |

The only cost is if you send outbound template messages (like broadcast promotions).

---

## Support

For any issues with this setup, check:
- Meta Webhook logs: Meta Developer Dashboard → WhatsApp → Logs
- Render logs: Render Dashboard → Your Service → Logs
- Google Sheets: Check "Leads" and "Appointments" tabs

---

*Built for Backero Private Limited | Coimbatore, Tamil Nadu*
