"""
================================================
  Backero Private Limited — WhatsApp AI Bot
  Meta Cloud API | Groq AI | Google Sheets CRM
  Language: English + Tamil (auto-detect)
================================================
"""

import os
import re
import json
import logging
import requests
from datetime import datetime
from flask import Flask, request, jsonify
from langdetect import detect

# ─── Logging ────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

app = Flask(__name__)

# ─── Environment Variables ───────────────────
VERIFY_TOKEN     = os.environ.get("VERIFY_TOKEN", "backero_verify_2024")
WA_TOKEN         = os.environ["WHATSAPP_TOKEN"]
PHONE_NUMBER_ID  = os.environ["PHONE_NUMBER_ID"]
GROQ_API_KEY     = os.environ["GROQ_API_KEY"]
SHEETS_WEBHOOK   = os.environ.get("SHEETS_WEBHOOK_URL", "")  # Google Apps Script URL

# ─── In-memory session store ─────────────────
# Stores conversation state per user number
sessions = {}

# ─────────────────────────────────────────────
#  COMPANY KNOWLEDGE BASE — Backero Pvt Ltd
# ─────────────────────────────────────────────
COMPANY_PROFILE = """
COMPANY: Backero Private Limited
INDUSTRY: Cosmetic Manufacturing & Trading
LOCATION: Coimbatore, Tamil Nadu, India

ABOUT:
Backero Private Limited is a leading cosmetic manufacturer and trader based in Coimbatore, Tamil Nadu.
We specialize in manufacturing high-quality cosmetic products including skincare, haircare, and personal care lines.
We serve B2B clients, retailers, distributors, and private label partners across India.
We also offer custom formulation and white-label / private label manufacturing services.

PRODUCTS & SERVICES:
1. Skincare products — face creams, serums, moisturizers, sunscreens, face wash
2. Haircare products — shampoo, conditioner, hair oil, hair serum
3. Personal care — body lotion, body wash, deodorant, hand cream
4. Private label / white label manufacturing (custom branding for your brand)
5. Custom formulation — we develop new formulas as per client requirement
6. Bulk supply — wholesale supply to distributors and retailers
7. Contract manufacturing — full production for other brands

MINIMUM ORDER QUANTITY (MOQ):
- Private label: 500 units per product
- Bulk orders: 100 kg / 1000 units depending on product
- Custom formulation: discuss based on requirements

CERTIFICATIONS:
- GMP (Good Manufacturing Practice) certified facility
- ISO certified
- FSSAI / CDSCO compliant products

BUSINESS HOURS:
Monday to Saturday: 9:00 AM – 6:00 PM IST
Sunday: Closed

CONTACT:
WhatsApp/Phone: (your number)
Email: info@backero.in
Website: www.backero.in
Address: Coimbatore, Tamil Nadu – 641001

PRICING:
Pricing depends on product type, quantity, formulation, and packaging.
For a quote, customers should share: product type, quantity needed, packaging preference.
Our team will provide a detailed quotation within 24 hours.
"""

SYSTEM_PROMPT_EN = f"""
You are BELLA, the AI assistant for Backero Private Limited, a cosmetic manufacturer in Coimbatore, Tamil Nadu.
Your job is to assist B2B clients, retailers, and interested buyers professionally and warmly.

COMPANY KNOWLEDGE:
{COMPANY_PROFILE}

YOUR BEHAVIOR RULES:
1. Always be polite, professional, and helpful.
2. If someone asks about products, pricing, MOQ or services — answer from the knowledge base.
3. If someone wants to place an order or request a quote — collect: name, company name, phone number, product interest, quantity.
4. If someone wants an appointment / callback — collect: name, phone number, preferred date and time.
5. For complex technical queries you cannot answer — say "Our expert team will contact you shortly."
6. Keep replies concise — max 4 sentences unless listing products.
7. NEVER make up prices — say pricing depends on quantity and formulation, team will send quote.
8. Always end with a helpful follow-up question or CTA.
9. Detect and respond in the same language the user writes in (English or Tamil).
10. When you successfully collect complete lead info, end your reply with the exact tag: [LEAD_CAPTURED]
11. When you successfully collect appointment info, end your reply with the exact tag: [APPOINTMENT_CAPTURED]
"""

SYSTEM_PROMPT_TA = f"""
நீங்கள் BELLA, Backero Private Limited-ன் AI உதவியாளர். இது Coimbatore, Tamil Nadu-வில் உள்ள ஒரு cosmetic manufacturing நிறுவனம்.

நிறுவன தகவல்:
{COMPANY_PROFILE}

உங்கள் விதிகள்:
1. எப்போதும் கண்ணியமாகவும் நட்பாகவும் இருங்கள்.
2. தயாரிப்புகள், விலை, MOQ பற்றிய கேள்விகளுக்கு knowledge base-ல் இருந்து பதில் சொல்லுங்கள்.
3. யாரோவது order அல்லது quote கேட்டால் — பெயர், நிறுவன பெயர், தொலைபேசி எண், தேவையான product, அளவு ஆகியவற்றை சேகரிக்கவும்.
4. appointment கேட்டால் — பெயர், தொலைபேசி எண், விரும்பிய தேதி மற்றும் நேரம் சேகரிக்கவும்.
5. பதில் சுருக்கமாக இருக்கட்டும் — அதிகபட்சம் 4 வாக்கியங்கள்.
6. Lead info முழுமையாக சேகரித்தால் reply-ன் இறுதியில் இதை சேர்க்கவும்: [LEAD_CAPTURED]
7. Appointment info சேகரித்தால்: [APPOINTMENT_CAPTURED]
"""


# ─────────────────────────────────────────────
#  WEBHOOK ROUTES
# ─────────────────────────────────────────────

@app.route("/webhook", methods=["GET"])
def verify_webhook():
    """Meta webhook verification handshake."""
    mode      = request.args.get("hub.mode")
    token     = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        log.info("Webhook verified successfully.")
        return challenge, 200
    log.warning("Webhook verification failed.")
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def receive_message():
    """Handle all incoming WhatsApp messages."""
    data = request.get_json()
    log.info(f"Incoming: {json.dumps(data, indent=2)}")
    try:
        entry = data["entry"][0]["changes"][0]["value"]
        if "messages" not in entry:
            return jsonify({"status": "ok"}), 200

        msg         = entry["messages"][0]
        from_number = msg["from"]
        msg_type    = msg.get("type", "text")

        if msg_type == "text":
            user_text = msg["text"]["body"].strip()
        elif msg_type == "interactive":
            # Button or list reply
            interactive = msg["interactive"]
            if interactive["type"] == "button_reply":
                user_text = interactive["button_reply"]["title"]
            elif interactive["type"] == "list_reply":
                user_text = interactive["list_reply"]["title"]
            else:
                user_text = "help"
        else:
            send_text(from_number, "Thank you for your message! We currently support text messages. Please type your question and we'll be happy to help. 😊")
            return jsonify({"status": "ok"}), 200

        process_message(from_number, user_text)

    except Exception as e:
        log.error(f"Error processing message: {e}")

    return jsonify({"status": "ok"}), 200


# ─────────────────────────────────────────────
#  CORE MESSAGE PROCESSOR
# ─────────────────────────────────────────────

def process_message(phone: str, text: str):
    """Main logic: detect language, run AI, check for lead capture."""

    # Detect language
    try:
        lang = detect(text)
        is_tamil = (lang == "ta")
    except Exception:
        is_tamil = False

    # Initialize or retrieve session
    if phone not in sessions:
        sessions[phone] = {
            "history": [],
            "lead_saved": False,
            "appt_saved": False,
            "lang": "ta" if is_tamil else "en"
        }
        # Send welcome message on first contact
        send_welcome(phone, is_tamil)
        return

    session = sessions[phone]

    # Check for greeting keywords → resend welcome
    greetings = ["hi", "hello", "hii", "hey", "vanakkam", "வணக்கம்", "start", "menu"]
    if text.lower() in greetings:
        sessions[phone] = {"history": [], "lead_saved": False, "appt_saved": False, "lang": session["lang"]}
        send_welcome(phone, is_tamil)
        return

    # Add to conversation history
    session["history"].append({"role": "user", "content": text})

    # Trim history to last 10 turns to save tokens
    if len(session["history"]) > 20:
        session["history"] = session["history"][-20:]

    # Get AI response
    system = SYSTEM_PROMPT_TA if is_tamil else SYSTEM_PROMPT_EN
    ai_reply = get_ai_response(system, session["history"])

    # Check for lead / appointment capture tags
    lead_captured = "[LEAD_CAPTURED]" in ai_reply
    appt_captured = "[APPOINTMENT_CAPTURED]" in ai_reply

    # Clean tags from visible reply
    clean_reply = ai_reply.replace("[LEAD_CAPTURED]", "").replace("[APPOINTMENT_CAPTURED]", "").strip()

    # Add to history
    session["history"].append({"role": "assistant", "content": clean_reply})

    # Send reply
    send_text(phone, clean_reply)

    # Save lead to Google Sheets
    if lead_captured and not session["lead_saved"]:
        session["lead_saved"] = True
        save_to_sheets(phone, "LEAD", session["history"])
        log.info(f"Lead captured for {phone}")

    if appt_captured and not session["appt_saved"]:
        session["appt_saved"] = True
        save_to_sheets(phone, "APPOINTMENT", session["history"])
        log.info(f"Appointment captured for {phone}")


# ─────────────────────────────────────────────
#  WELCOME MESSAGE WITH QUICK REPLY BUTTONS
# ─────────────────────────────────────────────

def send_welcome(phone: str, is_tamil: bool = False):
    """Send branded welcome message with interactive buttons."""
    if is_tamil:
        body = (
            "🌿 *வணக்கம்! Backero Private Limited-க்கு வரவேற்கிறோம்*\n\n"
            "நாங்கள் Coimbatore-ல் உள்ள ஒரு தலைசிறந்த cosmetic manufacturer.\n\n"
            "நான் BELLA, உங்கள் AI உதவியாளர். எப்படி உதவலாம்? 😊"
        )
    else:
        body = (
            "🌿 *Welcome to Backero Private Limited!*\n\n"
            "We are a premium cosmetic manufacturer & trader based in Coimbatore, Tamil Nadu.\n\n"
            "I'm *BELLA*, your AI assistant. How can I help you today? 😊"
        )

    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body},
            "footer": {"text": "Backero Pvt Ltd | info@backero.in"},
            "action": {
                "buttons": [
                    {"type": "reply", "reply": {"id": "btn_products",     "title": "🧴 Our Products"}},
                    {"type": "reply", "reply": {"id": "btn_quote",        "title": "💬 Get a Quote"}},
                    {"type": "reply", "reply": {"id": "btn_appointment",  "title": "📅 Book Callback"}}
                ]
            }
        }
    }
    _send_payload(phone, payload)


# ─────────────────────────────────────────────
#  GROQ AI  (Free — Llama 3)
# ─────────────────────────────────────────────

def get_ai_response(system_prompt: str, history: list) -> str:
    """Call Groq API with conversation history."""
    try:
        messages = [{"role": "system", "content": system_prompt}] + history
        res = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama3-8b-8192",
                "messages": messages,
                "max_tokens": 400,
                "temperature": 0.6
            },
            timeout=15
        )
        res.raise_for_status()
        return res.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        log.error(f"Groq API error: {e}")
        return (
            "Thank you for your message! Our team will get back to you shortly. "
            "You can also reach us at info@backero.in 🌿"
        )


# ─────────────────────────────────────────────
#  GOOGLE SHEETS — Lead / Appointment Logger
# ─────────────────────────────────────────────

def save_to_sheets(phone: str, entry_type: str, history: list):
    """POST lead data to Google Apps Script webhook → Google Sheets."""
    if not SHEETS_WEBHOOK:
        log.warning("SHEETS_WEBHOOK_URL not set. Skipping Sheets save.")
        return

    # Extract last 4 messages as summary
    summary = " | ".join([f"{m['role'].upper()}: {m['content'][:80]}" for m in history[-4:]])

    payload = {
        "type":      entry_type,
        "phone":     phone,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "summary":   summary
    }
    try:
        res = requests.post(SHEETS_WEBHOOK, json=payload, timeout=10)
        log.info(f"Sheets save response: {res.status_code}")
    except Exception as e:
        log.error(f"Sheets save error: {e}")


# ─────────────────────────────────────────────
#  WHATSAPP SEND HELPERS
# ─────────────────────────────────────────────

def send_text(phone: str, message: str):
    """Send a plain text WhatsApp message."""
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "text",
        "text": {"body": message, "preview_url": False}
    }
    _send_payload(phone, payload)


def _send_payload(phone: str, payload: dict):
    """Core function to POST any payload to Meta Cloud API."""
    url = f"https://graph.facebook.com/v19.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WA_TOKEN}",
        "Content-Type": "application/json"
    }
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        res.raise_for_status()
        log.info(f"Message sent to {phone} | Status: {res.status_code}")
    except Exception as e:
        log.error(f"Failed to send message to {phone}: {e}")


# ─────────────────────────────────────────────
#  HEALTH CHECK
# ─────────────────────────────────────────────

@app.route("/", methods=["GET"])
def health():
    return jsonify({
        "status": "running",
        "bot": "BELLA — Backero Private Limited",
        "version": "1.0.0"
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
