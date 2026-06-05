import requests
import time
from datetime import datetime

# ============================================================
TELEGRAM_BOT_TOKEN = "8611737739:AAH47WvRCfuzxOhBgxLCYWfifaNXwJrKkIE"
TELEGRAM_CHAT_ID   = "5305688017"

CHECK_INTERVAL = 300  # هر ۵ دقیقه

GOLD_CHANGE_THRESHOLD  = 500_000   # ریال - هشدار تغییر طلا
DOLLAR_CHANGE_THRESHOLD = 10_000   # ریال - هشدار تغییر دلار
GOLD_OZ_CHANGE_THRESHOLD = 10      # دلار - هشدار تغییر انس
# ============================================================

last_prices = {
   "gold": None,
   "dollar": None,
   "gold_oz": None
}

def now():
   return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def send_telegram(message):
   url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
   try:
       r = requests.post(url, json={
           "chat_id": TELEGRAM_CHAT_ID,
           "text": message,
           "parse_mode": "HTML"
       }, timeout=10)
       if r.status_code == 200:
           print(f"[{now()}] ✅ پیام ارسال شد")
       else:
           print(f"[{now()}] ❌ خطا: {r.text}")
   except Exception as e:
       print(f"[{now()}] ❌ خطای شبکه: {e}")

def fetch_gold_18():
   """طلای ۱۸ عیار از TGJU"""
   try:
       r = requests.get(
           "https://api.tgju.org/v1/market/indicator/summary-table-data/geram18",
           timeout=10
       )
       rows = r.json().get("data", [])
       if rows:
           return float(rows[0].get("p", "0").replace(",", ""))
   except Exception as e:
       print(f"خطا طلا: {e}")
   return None

def fetch_dollar():
   """قیمت دلار/تتر از Binance (USDT/IRR از TGJU)"""
   try:
       # تتر از بایننس
       r = requests.get(
           "https://api.binance.com/api/v3/ticker/price?symbol=USDTIRT",
           timeout=10
       )
       data = r.json()
       if "price" in data:
           return float(data["price"])
   except:
       pass

   # fallback به TGJU
   try:
       r = requests.get(
           "https://api.tgju.org/v1/market/indicator/summary-table-data/price_dollar_rl",
           timeout=10
       )
       rows = r.json().get("data", [])
       if rows:
           return float(rows[0].get("p", "0").replace(",", ""))
   except Exception as e:
       print(f"خطا دلار: {e}")
   return None

def fetch_gold_oz():
   """انس جهانی از Binance یا metals-api"""
   try:
       # از Binance - XAUUSDT
       r = requests.get(
           "https://api.binance.com/api/v3/ticker/price?symbol=XAUUSDT",
           timeout=10
       )
       data = r.json()
       if "price" in data:
           return float(data["price"])
   except:
       pass

   # fallback از metals.live
   try:
       r = requests.get(
           "https://api.metals.live/v1/spot/gold",
           timeout=10
       )
       data = r.json()
       if data:
           return float(data[0].get("price", 0))
   except Exception as e:
       print(f"خطا انس: {e}")
   return None

def direction_emoji(change):
   return "🚀" if change > 0 else "📉"

def check():
   print(f"\n[{now()}] 🔍 در حال بررسی...")

   gold   = fetch_gold_18()
   dollar = fetch_dollar()
   gold_oz = fetch_gold_oz()

   # ساخت پیام گزارش ۵ دقیقه‌ای
   lines = [f"📊 <b>گزارش قیمت</b> | {now()}\n"]

   if gold:
       prev = last_prices["gold"]
       change = round(gold - prev) if prev else 0
       arrow = direction_emoji(change) if prev else "🟡"
       change_str = f"{arrow} {change:+,.0f} ریال" if prev else "اولین چک"
       lines.append(f"🥇 طلا ۱۸ عیار (گرم): <b>{gold:,.0f}</b> ریال\n   {change_str}")

       if prev and abs(change) >= GOLD_CHANGE_THRESHOLD:
           lines.append(f"   ⚠️ تغییر بزرگ طلا!")

       last_prices["gold"] = gold
       print(f"  🥇 طلا: {gold:,.0f}")

   if dollar:
       prev = last_prices["dollar"]
       change = round(dollar - prev) if prev else 0
       arrow = direction_emoji(change) if prev else "🟡"
       change_str = f"{arrow} {change:+,.0f} ریال" if prev else "اولین چک"
       lines.append(f"\n💵 دلار/تتر: <b>{dollar:,.0f}</b> ریال\n   {change_str}")

       if prev and abs(change) >= DOLLAR_CHANGE_THRESHOLD:
           lines.append(f"   ⚠️ تغییر بزرگ دلار!")

       last_prices["dollar"] = dollar
       print(f"  💵 دلار: {dollar:,.0f}")

   if gold_oz:
       prev = last_prices["gold_oz"]
       change = round(gold_oz - prev, 2) if prev else 0
       arrow = direction_emoji(change) if prev else "🟡"
       change_str = f"{arrow} {change:+.2f}$" if prev else "اولین چک"
       lines.append(f"\n🌍 انس جهانی: <b>{gold_oz:,.2f}$</b>\n   {change_str}")

       if prev and abs(change) >= GOLD_OZ_CHANGE_THRESHOLD:
           lines.append(f"   ⚠️ تغییر بزرگ انس!")

       last_prices["gold_oz"] = gold_oz
       print(f"  🌍 انس: {gold_oz:,.2f}$")

   send_telegram("\n".join(lines))

# شروع
print("=" * 50)
print("🥇 Price Monitor - شروع شد")
print(f"⏱  هر {CHECK_INTERVAL} ثانیه گزارش میده")
print("=" * 50)

send_telegram(
   f"✅ <b>مانیتور شروع شد</b>\n"
   f"⏱ هر ۵ دقیقه گزارش کامل میده\n"
   f"⚠️ هشدار تغییر طلا: {GOLD_CHANGE_THRESHOLD:,} ریال\n"
   f"⚠️ هشدار تغییر دلار: {DOLLAR_CHANGE_THRESHOLD:,} ریال\n"
   f"⚠️ هشدار تغییر انس: {GOLD_OZ_CHANGE_THRESHOLD}$\n"
   f"🕐 {now()}"
)

while True:
   try:
       check()
   except Exception as e:
       print(f"خطا: {e}")
   time.sleep(CHECK_INTERVAL)
