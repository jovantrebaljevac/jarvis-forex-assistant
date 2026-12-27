import os
import threading
import requests
import re
import yfinance as yf
import feedparser
from openai import OpenAI

# Inicijalizacija klijenta preko environment varijable (OPENAI_API_KEY)
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

# Podaci o tvom nalogu za automatski proračun lotova
TRADING_ACCOUNT_BALANCE = 10000.0  # Nalog od 10k dolara/evra
DEFAULT_RISK_PERCENT = 1.0        # Defaultni rizik od 1% po trejdu

# Deljena istorija razgovora koju app.py uvozi
conversation_history = [
    {
        "role": "system",
        "content": (
            "Ti si JARVIS, vrhunski kvantitativni analitičar i trading asistent za day trading. "
            "Specijalista si za EUR/USD i BTC/USD parove. Odlično poznaješ Price Action i ICT koncepte "
            "(Fair Value Gaps, Order Blocks, Liquidity Sweeps, Premium/Discount zone, OTE). "
            "Tvoji odgovori moraju biti hladnokrvni, kratki i hirurški precizni. Fokus je uvek na upravljanju rizikom. "
            "Pričaš na srpskom jeziku, ali koristiš profesionalni trading žargon (long, short, bias, FVG, liquidity)."
        )
    }
]

# ── TRADING NAPREDNI ALATI ──────────────────────────────────────────────────

def get_live_price(ticker):
    """Povlači trenutnu cenu sa tržišta za Forex ili Kripto."""
    try:
        if "BTC" in ticker or "bitcoin" in ticker.lower():
            res = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd").json()
            return float(res['bitcoin']['usd'])
        else:
            asset = yf.Ticker(ticker)
            todays_data = asset.history(period='1d')
            if not todays_data.empty:
                return float(todays_data['Close'].iloc[-1])
            return None
    except Exception as e:
        print(f"Greška pri povlačenju cene: {e}")
        return None


def calculate_position_size(asset, stop_loss_distance):
    """
    Računa veličinu pozicije (Lot za Forex, Količinu za BTC) na osnovu rizika.
    stop_loss_distance: prosleđuje se u pipsima za EUR/USD, ili u USD za Bitcoin.
    """
    risk_amount = TRADING_ACCOUNT_BALANCE * (DEFAULT_RISK_PERCENT / 100.0)
    
    if "EUR" in asset.upper():
        # Formula: Lot = Risk_Amount / (Stop_Loss_Pips * 10)
        lots = risk_amount / (stop_loss_distance * 10.0)
        return f"Za rizik od {DEFAULT_RISK_PERCENT}% ({risk_amount}$), na nalogu od {TRADING_ACCOUNT_BALANCE}$, sa stopom od {stop_loss_distance} pipsa, tvoj lot je: **{lots:.2f}**"
        
    elif "BTC" in asset.upper():
        # Formula: Količina BTC = Rizik u dolarima / Distanca stop loss-a u dolarima
        btc_amount = risk_amount / stop_loss_distance
        return f"Za rizik od {DEFAULT_RISK_PERCENT}% ({risk_amount}$), sa SL distancom od {stop_loss_distance}$, tvoja pozicija je: **{btc_amount:.4f} BTC**"
    
    return "Nepoznat aset za proračun rizika."


def get_market_structure(ticker):
    """Vraća PDH, PDL i Equilibrium (50%) nivo za analizu Premium/Discount zona."""
    try:
        asset = yf.Ticker(ticker)
        hist = asset.history(period='2d')
        if len(hist) >= 2:
            prev_day = hist.iloc[0]
            high = prev_day['High']
            low = prev_day['Low']
            eq = (high + low) / 2
            
            if "EUR" in ticker:
                return f"Prethodni dan (EUR/USD) -> High (PDH): {high:.5f} | Low (PDL): {low:.5f} | Equilibrium (50%): {eq:.5f}"
            else:
                return f"Prethodni dan (BTC/USD) -> High (PDH): {high:.2f} | Low (PDL): {low:.2f} | Equilibrium (50%): {eq:.2f}"
        return "Nedovoljno podataka za analizu raspona."
    except Exception as e:
        return f"Greška pri analizi strukture: {e}"


def get_economic_calendar():
    """
    Povlači najvažnije ekonomske vesti sa fokusom na visoki uticaj (High Impact / Crveni folderi).
    """
    try:
        url = "https://www.dailyfx.com/feeds/economic-calendar"
        feed = feedparser.parse(url)
        
        if not feed.entries:
            return "Trenutno nema zabeleženih ključnih ekonomskih događaja za danas."
            
        vesti_izvestaj = "Ekonomske vesti za danas:\n"
        brojac = 0
        
        for entry in feed.entries:
            title = entry.title
            
            # Filtriramo vesti koje direktno pomeraju USD, EUR i Kripto tržišta
            if any(val in title.upper() for val in ["USD", "EUR", "FOMC", "CPI", "FED", "RATE", "PAYROLLS"]):
                vesti_izvestaj += f"• **{title}**\n"
                brojac += 1
                if brojac >= 5:  # Top 5 vesti radi preglednosti
                    break
                    
        if brojac == 0:
            return "Nema najavljenih vesti visokog uticaja (High Impact) za USD/EUR parove danas."
            
        return vesti_izvestaj
    except Exception as e:
        return f"Greška pri povlačenju ekonomskog kalendara: {e}"


# ── GLAVNE INTEGRACIONE FUNKCIJE ──────────────────────────────────────────────

def transcribe(audio_bytes):
    """Služi za slanje audio bajtova na OpenAI Whisper API."""
    try:
        import io
        audio_file = io.BytesIO(audio_bytes)
        audio_file.name = "audio.webm"
        # Nova sintaksa za Whisper
        transcript = client.audio.transcriptions.create(
            model="whisper-1", 
            file=audio_file
        )
        return transcript.text
    except Exception as e:
        print(f"Whisper API greška: {e}")
        return ""


def chat(user_message, history):
    """Procesira poruku, automatski ubacuje tražene market podatke i šalje LLM-u koristeći novi klijent."""
    msg_lower = user_message.lower()
    context_msg = ""

    # Presretanje i izvršavanje trading alata
    if any(rec in msg_lower for rec in ["vesti", "kalendar", "ekonomski", "fomc", "cpi"]):
        context_msg = get_economic_calendar()

    elif "cena" in msg_lower:
        if "eur" in msg_lower:
            cena = get_live_price("EURUSD=X")
            context_msg = f"Trenutna cena za EUR/USD je {cena:.5f}." if cena else ""
        elif "btc" in msg_lower or "bitcoin" in msg_lower:
            cena = get_live_price("bitcoin")
            context_msg = f"Trenutna cena za BTC/USD je {cena:.2f}$." if cena else ""

    elif "rizik" in msg_lower or "lot" in msg_lower:
        brojevi = re.findall(r'\d+', msg_lower)
        if brojevi:
            sl_distanca = float(brojevi[0])
            asset = "EUR" if "eur" in msg_lower else "BTC"
            context_msg = calculate_position_size(asset, sl_distanca)

    elif any(rec in msg_lower for rec in ["struktura", "nivoi", "raspon", "pdh", "pdl"]):
        ticker = "EURUSD=X" if "eur" in msg_lower else "BTC-USD"
        context_msg = get_market_structure(ticker)

    # Injektovanje živih sistemskih podataka u prompt
    full_prompt = user_message
    if context_msg:
        full_prompt += f" \n[SISTEMSKI PODATAK ZA TVOJU ANALIZU: {context_msg}]"

    history.append({"role": "user", "content": full_prompt})
    
    try:
        # Nova OpenAI v1.0.0+ sintaksa
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=history
        )
        assistant_text = response.choices[0].message.content
        
        # Čuvamo čist odgovor u istoriji
        history.append({"role": "assistant", "content": assistant_text})
        return assistant_text
    except Exception as e:
        return f"Gospodine, došlo je do greške u mom centralnom procesoru: {e}"


def speak_async(text):
    """Pokreće izgovor asinhrono u pozadinskom thread-u."""
    def worker():
        print(f"\n[JARVIS GLAS]: {text}")
        
    threading.Thread(target=worker, daemon=True).start()


def stop_speaking():
    """Zaustavlja trenutni audio proces."""
    pass