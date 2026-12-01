from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import yfinance as yf
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

import os
import re
import math
import time
import csv
import gzip
import io
import difflib
import urllib.request
import urllib.parse

from datetime import datetime, timezone


# ============================================================
# APP CONFIGURATION
# ============================================================
from routes.stocks import stocks_bp
app = Flask(__name__)
CORS(app)
app.register_blueprint(stocks_bp)

try:
    yf.config.network.retries = 2
except Exception:
    pass


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "smart_investment")
}


# ============================================================
# FRONTEND PATH
# ============================================================

FRONTEND_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend")
)

if not os.path.isdir(FRONTEND_FOLDER):
    FRONTEND_FOLDER = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "Frontend")
    )


@app.route("/")
def home():
    return send_from_directory(FRONTEND_FOLDER, "dashboard.html")


@app.route("/<path:path>")
def frontend_files(path):

    file_path = os.path.join(FRONTEND_FOLDER, path)

    if os.path.isfile(file_path):
        return send_from_directory(FRONTEND_FOLDER, path)

    return send_from_directory(FRONTEND_FOLDER, "index.html")


# ============================================================
# DATABASE
# ============================================================

def get_db_connection():

    return mysql.connector.connect(**DB_CONFIG)


def initialize_database():

    try:

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(150) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS watchlist (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                ticker VARCHAR(50) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_watchlist (user_id, ticker)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(150) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sip_plans (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                monthly_investment DECIMAL(15,2),
                annual_return DECIMAL(8,4),
                years INT,
                total_investment DECIMAL(15,2),
                estimated_returns DECIMAL(15,2),
                future_value DECIMAL(15,2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()

        cursor.execute("SELECT COUNT(*) FROM admins")
        count = cursor.fetchone()[0]

        if count == 0:

            cursor.execute("""
                INSERT INTO admins
                (name, email, password)
                VALUES (%s, %s, %s)
            """, (
                "Administrator",
                "admin@smartinvestment.com",
                generate_password_hash("admin123")
            ))

            connection.commit()

            print()
            print("Default admin created")
            print("Email    : admin@smartinvestment.com")
            print("Password : admin123")
            print()

        cursor.close()
        connection.close()

        print("Database initialized successfully.")

    except Error as e:

        print("Database initialization error:", e)


# ============================================================
# BASIC HELPERS
# ============================================================

def clean_value(value):

    if value is None:
        return None

    try:

        if isinstance(value, float):

            if math.isnan(value) or math.isinf(value):
                return None

    except Exception:
        pass

    return value


def safe_float(value, digits=2):

    value = clean_value(value)

    if value is None:
        return None

    try:
        return round(float(value), digits)
    except Exception:
        return None


def safe_int(value):

    try:
        return int(float(value))
    except Exception:
        return 0


def normalize_search_text(text):

    if not text:
        return ""

    text = str(text).upper().strip()

    text = re.sub(r"[^A-Z0-9 ]", "", text)

    text = re.sub(r"\s+", " ", text)

    return text


# ============================================================
# CACHE
# ============================================================

CACHE = {}


def cache_get(key, ttl=300):

    item = CACHE.get(key)

    if not item:
        return None

    if time.time() - item["time"] > ttl:

        CACHE.pop(key, None)

        return None

    return item["value"]


def cache_set(key, value):

    CACHE[key] = {
        "time": time.time(),
        "value": value
    }

    return value


# ============================================================
# YFINANCE HELPERS
# ============================================================

def safe_yf_info(stock):

    for attempt in range(3):

        try:

            return stock.get_info() or {}

        except Exception as e:

            if attempt == 2:
                print("Yahoo info warning:", e)

            time.sleep(0.5)

    return {}


def safe_history(stock, **kwargs):

    for attempt in range(3):

        try:

            return stock.history(**kwargs)

        except Exception as e:

            if attempt == 2:
                print("Yahoo history warning:", e)

            time.sleep(0.5)

    return None


def latest_price(stock, info=None, history=None):

    info = info or {}

    try:

        fast = stock.fast_info

        price = fast.get("last_price")

        if price is not None:
            return price

    except Exception:
        pass

    for key in [
        "currentPrice",
        "regularMarketPrice"
    ]:

        if info.get(key) is not None:
            return info[key]

    if history is not None:

        try:

            close = history["Close"].dropna()

            if not close.empty:
                return close.iloc[-1]

        except Exception:
            pass

    return None


def market_metadata():

    return {
        "dataSource": "Yahoo Finance",
        "serverTime": datetime.now(timezone.utc).isoformat(),
        "disclaimer":
            "Market data is provided by the upstream data provider."
    }


# ============================================================
# COMMON STOCK DATABASE
# ============================================================

COMMON_STOCKS = {

    # TCS
    "TCS": {
        "name": "Tata Consultancy Services",
        "nse": "TCS.NS",
        "bse": "532540"
    },

    "TATA CONSULTANCY SERVICES": {
        "name": "Tata Consultancy Services",
        "nse": "TCS.NS",
        "bse": "532540"
    },

    # INFOSYS
    "INFY": {
        "name": "Infosys",
        "nse": "INFY.NS",
        "bse": "500209"
    },

    "INFOSYS": {
        "name": "Infosys",
        "nse": "INFY.NS",
        "bse": "500209"
    },

    # RELIANCE
    "RELIANCE": {
        "name": "Reliance Industries",
        "nse": "RELIANCE.NS",
        "bse": "500325"
    },

    "RELIANCE INDUSTRIES": {
        "name": "Reliance Industries",
        "nse": "RELIANCE.NS",
        "bse": "500325"
    },

    # HDFC BANK
    "HDFCBANK": {
        "name": "HDFC Bank",
        "nse": "HDFCBANK.NS",
        "bse": "500180"
    },

    "HDFC BANK": {
        "name": "HDFC Bank",
        "nse": "HDFCBANK.NS",
        "bse": "500180"
    },

    # ICICI BANK
    "ICICIBANK": {
        "name": "ICICI Bank",
        "nse": "ICICIBANK.NS",
        "bse": "532174"
    },

    "ICICI BANK": {
        "name": "ICICI Bank",
        "nse": "ICICIBANK.NS",
        "bse": "532174"
    },

    # SBI
    "SBIN": {
        "name": "State Bank of India",
        "nse": "SBIN.NS",
        "bse": "500112"
    },

    "SBI": {
        "name": "State Bank of India",
        "nse": "SBIN.NS",
        "bse": "500112"
    },

    "STATE BANK OF INDIA": {
        "name": "State Bank of India",
        "nse": "SBIN.NS",
        "bse": "500112"
    },

    # ITC
    "ITC": {
        "name": "ITC Limited",
        "nse": "ITC.NS",
        "bse": "500875"
    },

    # L&T
    "LT": {
        "name": "Larsen & Toubro",
        "nse": "LT.NS",
        "bse": "500510"
    },

    "LARSEN TOUBRO": {
        "name": "Larsen & Toubro",
        "nse": "LT.NS",
        "bse": "500510"
    },

    # AIRTEL
    "BHARTIARTL": {
        "name": "Bharti Airtel",
        "nse": "BHARTIARTL.NS",
        "bse": "532454"
    },

    "BHARTI AIRTEL": {
        "name": "Bharti Airtel",
        "nse": "BHARTIARTL.NS",
        "bse": "532454"
    },

    # AXIS BANK
    "AXISBANK": {
        "name": "Axis Bank",
        "nse": "AXISBANK.NS",
        "bse": "532215"
    },

    "AXIS BANK": {
        "name": "Axis Bank",
        "nse": "AXISBANK.NS",
        "bse": "532215"
    },

    # KOTAK
    "KOTAKBANK": {
        "name": "Kotak Mahindra Bank",
        "nse": "KOTAKBANK.NS",
        "bse": "500247"
    },

    "KOTAK MAHINDRA BANK": {
        "name": "Kotak Mahindra Bank",
        "nse": "KOTAKBANK.NS",
        "bse": "500247"
    },

    # HUL
    "HINDUNILVR": {
        "name": "Hindustan Unilever",
        "nse": "HINDUNILVR.NS",
        "bse": "500696"
    },

    "HINDUSTAN UNILEVER": {
        "name": "Hindustan Unilever",
        "nse": "HINDUNILVR.NS",
        "bse": "500696"
    },

    # MARUTI
    "MARUTI": {
        "name": "Maruti Suzuki India",
        "nse": "MARUTI.NS",
        "bse": "532500"
    },

    "MARUTI SUZUKI": {
        "name": "Maruti Suzuki India",
        "nse": "MARUTI.NS",
        "bse": "532500"
    },

    # TATA MOTORS
    "TATAMOTORS": {
        "name": "Tata Motors",
        "nse": "TATAMOTORS.NS",
        "bse": "500570"
    },

    "TATA MOTORS": {
        "name": "Tata Motors",
        "nse": "TATAMOTORS.NS",
        "bse": "500570"
    },

    # SUN PHARMA
    "SUNPHARMA": {
        "name": "Sun Pharmaceutical Industries",
        "nse": "SUNPHARMA.NS",
        "bse": "524715"
    },

    "SUN PHARMA": {
        "name": "Sun Pharmaceutical Industries",
        "nse": "SUNPHARMA.NS",
        "bse": "524715"
    },

    # WIPRO
    "WIPRO": {
        "name": "Wipro",
        "nse": "WIPRO.NS",
        "bse": "507685"
    },

    # HCL
    "HCLTECH": {
        "name": "HCL Technologies",
        "nse": "HCLTECH.NS",
        "bse": "532281"
    },

    "HCL TECHNOLOGIES": {
        "name": "HCL Technologies",
        "nse": "HCLTECH.NS",
        "bse": "532281"
    },

    # TECH MAHINDRA
    "TECHM": {
        "name": "Tech Mahindra",
        "nse": "TECHM.NS",
        "bse": "532755"
    },

    "TECH MAHINDRA": {
        "name": "Tech Mahindra",
        "nse": "TECHM.NS",
        "bse": "532755"
    },

    # ASIAN PAINTS
    "ASIANPAINT": {
        "name": "Asian Paints",
        "nse": "ASIANPAINT.NS",
        "bse": "500820"
    },

    "ASIAN PAINTS": {
        "name": "Asian Paints",
        "nse": "ASIANPAINT.NS",
        "bse": "500820"
    },

    # TITAN
    "TITAN": {
        "name": "Titan Company",
        "nse": "TITAN.NS",
        "bse": "500114"
    },

    "TITAN COMPANY": {
        "name": "Titan Company",
        "nse": "TITAN.NS",
        "bse": "500114"
    },

    # ========================================================
    # ADANI
    # ========================================================

    "ADANIENT": {
        "name": "Adani Enterprises",
        "nse": "ADANIENT.NS",
        "bse": "512599"
    },

    "ADANI ENTERPRISES": {
        "name": "Adani Enterprises",
        "nse": "ADANIENT.NS",
        "bse": "512599"
    },

    "ADANIPORTS": {
        "name": "Adani Ports and Special Economic Zone",
        "nse": "ADANIPORTS.NS",
        "bse": "532921"
    },

    # ⭐ IMPORTANT ADANI POWER FIX
    "ADANIPOWER": {
        "name": "Adani Power",
        "nse": "ADANIPOWER.NS",
        "bse": "533096"
    },

    "ADANI POWER": {
        "name": "Adani Power",
        "nse": "ADANIPOWER.NS",
        "bse": "533096"
    },

    # POWER
    "NTPC": {
        "name": "NTPC Limited",
        "nse": "NTPC.NS",
        "bse": "532555"
    },

    "POWERGRID": {
        "name": "Power Grid Corporation of India",
        "nse": "POWERGRID.NS",
        "bse": "532898"
    },

    "COALINDIA": {
        "name": "Coal India",
        "nse": "COALINDIA.NS",
        "bse": "533278"
    },

    "ONGC": {
        "name": "Oil and Natural Gas Corporation",
        "nse": "ONGC.NS",
        "bse": "500312"
    },

    "JSWSTEEL": {
        "name": "JSW Steel",
        "nse": "JSWSTEEL.NS",
        "bse": "500228"
    },

    "JSW STEEL": {
        "name": "JSW Steel",
        "nse": "JSWSTEEL.NS",
        "bse": "500228"
    },

    "TATASTEEL": {
        "name": "Tata Steel",
        "nse": "TATASTEEL.NS",
        "bse": "500470"
    },

    "TATA STEEL": {
        "name": "Tata Steel",
        "nse": "TATASTEEL.NS",
        "bse": "500470"
    }
}


# ============================================================
# ETF DATA
# ============================================================

ETF_SYMBOLS = {

    "NIFTYBEES": {
        "ticker": "NIFTYBEES.NS",
        "name": "Nippon India ETF Nifty BeES"
    },

    "BANKBEES": {
        "ticker": "BANKBEES.NS",
        "name": "Nippon India ETF Bank BeES"
    },

    "GOLDBEES": {
        "ticker": "GOLDBEES.NS",
        "name": "Nippon India ETF Gold BeES"
    },

    "ITBEES": {
        "ticker": "ITBEES.NS",
        "name": "Nippon India ETF IT BeES"
    },

    "JUNIORBEES": {
        "ticker": "JUNIORBEES.NS",
        "name": "Nippon India ETF Nifty Junior BeES"
    },

    "MON100": {
        "ticker": "MON100.NS",
        "name": "Motilal Oswal Nasdaq 100 ETF"
    },

    "SETFNIF50": {
        "ticker": "SETFNIF50.NS",
        "name": "SBI ETF Nifty 50"
    },

    "ICICINIFTY": {
        "ticker": "ICICINIFTY.NS",
        "name": "ICICI Prudential Nifty ETF"
    },

    "HDFCNIFTY": {
        "ticker": "HDFCNIFTY.NS",
        "name": "HDFC Nifty 50 ETF"
    }
}


# ============================================================
# TICKER RESOLUTION
# ============================================================

def resolve_ticker(query):

    if not query:
        return None

    original = str(query).strip()
    upper = original.upper()

    # Indexes
    if upper in ["^NSEI", "NIFTY", "NIFTY 50", "NIFTY50"]:
        return "^NSEI"

    if upper in ["^BSESN", "SENSEX"]:
        return "^BSESN"

    # Already a Yahoo ticker
    if upper.endswith(".NS") or upper.endswith(".BO"):
        return upper

    normalized = normalize_search_text(original)

    # ========================================================
    # ETF
    # ========================================================

    if normalized in ETF_SYMBOLS:
        return ETF_SYMBOLS[normalized]["ticker"]

    # ========================================================
    # COMMON STOCKS
    # ========================================================

    if normalized in COMMON_STOCKS:

        return COMMON_STOCKS[normalized]["nse"]

    # ========================================================
    # ALIAS WITHOUT SPACES
    # ========================================================

    compact = normalized.replace(" ", "")

    for key, data in COMMON_STOCKS.items():

        if key.replace(" ", "") == compact:

            return data["nse"]

    # ========================================================
    # BSE CODE
    # ========================================================

    if normalized.isdigit() and len(normalized) >= 6:

        return normalized + ".BO"

    # ========================================================
    # YAHOO SEARCH FALLBACK
    # ========================================================

    try:

        search = yf.Search(
            original,
            max_results=20
        )

        quotes = getattr(search, "quotes", []) or []

        for quote in quotes:

            symbol = str(
                quote.get("symbol", "")
            ).upper()

            if symbol.endswith(".NS"):
                return symbol

            if symbol.endswith(".BO"):
                return symbol

    except Exception as e:

        print("Yahoo search warning:", e)

    return None


def get_stock(query):

    ticker = resolve_ticker(query)

    if not ticker:
        return None, None

    return yf.Ticker(ticker), ticker


# ============================================================
# HEALTH
# ============================================================

@app.route("/api/health")
def health():

    return jsonify({
        "status": "OK",
        "message": "Smart Investment Analysis System backend is running"
    })


# ============================================================
# SEARCH STOCK
# ============================================================

@app.route("/api/search-stock")
def search_stock():

    query = request.args.get("query", "").strip()

    if not query:

        return jsonify({
            "error": "Please enter stock name or symbol"
        }), 400

    normalized = normalize_search_text(query)

    results = []

    # Direct common-stock match
    if normalized in COMMON_STOCKS:

        item = COMMON_STOCKS[normalized]

        results.append({

            "name": item["name"],

            "symbol":
                item["nse"].replace(".NS", ""),

            "displaySymbol":
                item["nse"].replace(".NS", ""),

            "nseTicker":
                item["nse"],

            "bseCode":
                item.get("bse"),

            "bseTicker":
                item.get("bse") + ".BO"
                if item.get("bse")
                else None,

            "exchange": "NSE/BSE"

        })

    # Compact-name match
    if not results:

        compact = normalized.replace(" ", "")

        for key, item in COMMON_STOCKS.items():

            if key.replace(" ", "") == compact:

                results.append({

                    "name": item["name"],

                    "symbol":
                        item["nse"].replace(".NS", ""),

                    "displaySymbol":
                        item["nse"].replace(".NS", ""),

                    "nseTicker":
                        item["nse"],

                    "bseCode":
                        item.get("bse"),

                    "bseTicker":
                        item.get("bse") + ".BO"
                        if item.get("bse")
                        else None,

                    "exchange": "NSE/BSE"

                })

                break

    # Yahoo fallback
    if not results:

        ticker = resolve_ticker(query)

        if ticker:

            try:

                stock = yf.Ticker(ticker)

                info = safe_yf_info(stock)

                name = (
                    info.get("longName")
                    or info.get("shortName")
                    or query
                )

                symbol = ticker.split(".")[0]

                results.append({

                    "name": name,

                    "symbol": symbol,

                    "displaySymbol": symbol,

                    "nseTicker":
                        ticker
                        if ticker.endswith(".NS")
                        else None,

                    "bseTicker":
                        ticker
                        if ticker.endswith(".BO")
                        else None,

                    "bseCode":
                        symbol
                        if ticker.endswith(".BO")
                        else None,

                    "exchange":
                        "NSE"
                        if ticker.endswith(".NS")
                        else "BSE"

                })

            except Exception as e:

                print("Search info warning:", e)

    if not results:

        return jsonify({

            "error": "Company not found",

            "query": query,

            "message":
                "Try company name, NSE symbol or BSE code."

        }), 404

    return jsonify({

        "query": query,

        "results": results[:10]

    })


# ============================================================
# STOCK INFO
# ============================================================

@app.route("/api/stock-info/<path:ticker>")
def stock_info(ticker):

    try:

        stock, resolved = get_stock(ticker)

        if not stock:

            return jsonify({
                "error": "Company not found",
                "query": ticker
            }), 404

        info = safe_yf_info(stock)

        history = safe_history(
    stock,
    period="1y",
    interval="1d",
    auto_adjust=False
)
        current_price = latest_price(
            stock,
            info,
            history
        )
        # Historical market data fallback
        try:
            if history is not None and not history.empty:
                if info.get("regularMarketOpen") is None:
                    info["regularMarketOpen"] = float(history["Open"].dropna().iloc[-1])

                if info.get("dayHigh") is None:
                    info["dayHigh"] = float(history["High"].dropna().iloc[-1])

                if info.get("dayLow") is None:
                    info["dayLow"] = float(history["Low"].dropna().iloc[-1])

                if info.get("volume") is None:
                    info["volume"] = int(history["Volume"].dropna().iloc[-1])

                if info.get("fiftyTwoWeekHigh") is None:
                    info["fiftyTwoWeekHigh"] = float(history["High"].max())

                if info.get("fiftyTwoWeekLow") is None:
                    info["fiftyTwoWeekLow"] = float(history["Low"].min())

        except Exception as e:
            print("Historical market data fallback:", e)

        previous_close = info.get(
            "previousClose"
        )

        if previous_close is None:

            try:

                closes = history["Close"].dropna()

                if len(closes) >= 2:

                    previous_close = closes.iloc[-2]

            except Exception:
                pass

        change = None
        change_percent = None

        if current_price is not None and previous_close:

            change = float(current_price) - float(previous_close)

            change_percent = (
                change / float(previous_close)
            ) * 100

        company_name = (
            info.get("longName")
            or info.get("shortName")
        )

        if not company_name:

            normalized = normalize_search_text(
                resolved.split(".")[0]
            )

            company_name = (
                COMMON_STOCKS.get(
                    normalized,
                    {}
                ).get("name")
                or resolved.split(".")[0]
            )

        data = {

            "ticker": resolved,

            "symbol":
                resolved.split(".")[0],

            "companyName":
                company_name,

            "name":
                company_name,

            "currentPrice":
                safe_float(current_price),

            "previousClose":
                safe_float(previous_close),

            "change":
                safe_float(change),

            "changePercent":
                safe_float(change_percent),

            "open":
                safe_float(
                    info.get("regularMarketOpen")
                    or info.get("open")
                ),

            "dayHigh":
                safe_float(
                    info.get("dayHigh")
                    or info.get("regularMarketDayHigh")
                ),

            "dayLow":
                safe_float(
                    info.get("dayLow")
                    or info.get("regularMarketDayLow")
                ),

            "52WeekHigh":
                safe_float(
                    info.get("fiftyTwoWeekHigh")
                ),

            "52WeekLow":
                safe_float(
                    info.get("fiftyTwoWeekLow")
                ),

            "volume":
                safe_int(
                    info.get("volume")
                    or info.get("regularMarketVolume")
                ),

            "averageVolume":
                safe_int(
                    info.get("averageVolume")
                ),

            "marketCap":
                safe_int(
                    info.get("marketCap")
                ),

            "peRatio":
                safe_float(
                    info.get("trailingPE")
                ),

            "forwardPE":
                safe_float(
                    info.get("forwardPE")
                ),

            "eps":
                safe_float(
                    info.get("trailingEps")
                ),

            "dividendYield":
                safe_float(
                    info.get("dividendYield")
                ),

            "bookValue":
                safe_float(
                    info.get("bookValue")
                ),

            "priceToBook":
                safe_float(
                    info.get("priceToBook")
                ),

            "sector":
                info.get("sector"),

            "industry":
                info.get("industry"),

            "website":
                info.get("website"),

            "country":
                info.get("country"),

            "exchange":
                info.get("exchange"),

            "currency":
                info.get("currency", "INR")

        }

        data.update(market_metadata())

        return jsonify(data)

    except Exception as e:

        print("Stock info error:", e)

        return jsonify({

            "error":
                "Unable to load stock data",

            "message":
                str(e),

            "query":
                ticker

        }), 500


# ============================================================
# STOCK HISTORY
# ============================================================

@app.route("/api/stock-history/<path:ticker>")
def stock_history(ticker):

    try:

        period = request.args.get(
            "period",
            "1y"
        )

        allowed_periods = {

            "1d": "1d",
            "5d": "5d",
            "1mo": "1mo",
            "3mo": "3mo",
            "6mo": "6mo",
            "1y": "1y",
            "2y": "2y",
            "5y": "5y",
            "10y": "10y",
            "max": "max"

        }

        period = allowed_periods.get(
            period,
            "1y"
        )

        stock, resolved = get_stock(ticker)

        if not stock:

            return jsonify({
                "error": "Company not found"
            }), 404

        history = safe_history(
            stock,
            period=period,
            interval="1d",
            auto_adjust=False
        )

        if history is None or history.empty:

            return jsonify({

                "ticker": resolved,

                "period": period,

                "data": []

            })

        data = []

        for index, row in history.iterrows():

            close = clean_value(
                row.get("Close")
            )

            open_price = clean_value(
                row.get("Open")
            )

            high = clean_value(
                row.get("High")
            )

            low = clean_value(
                row.get("Low")
            )

            volume = clean_value(
                row.get("Volume")
            )

            data.append({

                "date":
                    index.strftime("%Y-%m-%d"),

                "open":
                    safe_float(open_price),

                "high":
                    safe_float(high),

                "low":
                    safe_float(low),

                "close":
                    safe_float(close),

                "volume":
                    safe_int(volume)

            })

        return jsonify({

            "ticker": resolved,

            "period": period,

            "data": data

        })

    except Exception as e:

        print("History error:", e)

        return jsonify({

            "error":
                "Unable to load historical data",

            "message":
                str(e)

        }), 500

# ============================================================
# TECHNICAL ANALYSIS
# ============================================================

@app.route("/api/technical/<path:ticker>")
def technical_analysis(ticker):
    try:
        stock, resolved = get_stock(ticker)

        if not stock:
            return jsonify({"error": "Company not found"}), 404

        history = safe_history(
            stock,
            period="2y",
            interval="1d",
            auto_adjust=True
        )

        if history is None or history.empty:
            return jsonify({"error": "Historical data unavailable"}), 503

        close = history["Close"].dropna()

        if len(close) < 20:
            return jsonify({"error": "Not enough historical data"}), 503

        sma20 = close.rolling(20).mean()
        sma50 = close.rolling(50).mean()
        sma200 = close.rolling(200).mean()

        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.ewm(
            alpha=1/14, min_periods=14, adjust=False
        ).mean()

        avg_loss = loss.ewm(
            alpha=1/14, min_periods=14, adjust=False
        ).mean()

        rs = avg_gain / avg_loss.replace(0, float("nan"))
        rsi = 100 - (100 / (1 + rs))

        if avg_loss.iloc[-1] == 0 and avg_gain.iloc[-1] > 0:
            rsi.iloc[-1] = 100

        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26

        return jsonify({
            "ticker": resolved,
            "SMA20": safe_float(sma20.iloc[-1]),
            "SMA50": safe_float(sma50.iloc[-1]),
            "SMA200": safe_float(sma200.iloc[-1]),
            "RSI14": safe_float(rsi.iloc[-1]),
            "MACD": safe_float(macd.iloc[-1])
        })

    except Exception as e:
        print("Technical analysis error:", e)
        return jsonify({
            "error": "Unable to calculate technical indicators",
            "message": str(e)
        }), 500
# ============================================================
# FUNDAMENTALS
# ============================================================

@app.route("/api/fundamentals/<path:ticker>")
def fundamentals(ticker):
    try:
        import os
        import requests

        stock, resolved = get_stock(ticker)

        if not stock:
            return jsonify({"error": "Company not found"}), 404

        api_key = os.getenv("INDIAN_STOCK_API_KEY")

        if not api_key:
            return jsonify({
                "error": "Indian Stock API key missing"
            }), 500

        # Convert ticker into company search name.
        search_name = (
            ticker.upper()
            .replace(".NS", "")
            .replace(".BO", "")
            .replace("^", "")
        )

        response = requests.get(
            "https://stock.indianapi.in/stock",
            params={"name": search_name},
            headers={"X-Api-Key": api_key},
            timeout=25
        )
        response.raise_for_status()
        data = response.json()

        metrics = data.get("keyMetrics") or {}

        def metric(group, key):
            for item in metrics.get(group, []) or []:
                if item.get("key") == key:
                    return item.get("value")
            return None

        def number(value, default=0):
            try:
                if value is None or value == "":
                    return default
                return float(str(value).replace(",", "").replace("%", "").strip())
            except (ValueError, TypeError):
                return default

        profile = data.get("companyProfile") or {}
        price_data = data.get("currentPrice") or {}

        financials = data.get("financials") or []
        income = {}
        balance = {}

        for entry in financials:
            if not isinstance(entry, dict):
                continue

            stock_map = entry.get("stockFinancialMap") or {}

            for item in stock_map.get("INC") or []:
                if isinstance(item, dict):
                    income[item.get("key")] = item.get("value")

            for item in stock_map.get("BAL") or []:
                if isinstance(item, dict):
                    balance[item.get("key")] = item.get("value")

        revenue = metric("incomeStatement", "revenueTrailing12Month)")
        if revenue is None:
            revenue = metric("incomeStatement", "revenueMostRecentFiscalYear")

       
        return jsonify({
            "ticker": resolved,
            "companyName": data.get("companyName"),

            "marketCap": safe_int(metric("priceandVolume", "marketCap")),
           "enterpriseValue": 0,
            "peRatio": safe_float(metric("valuation", "pPerEBasicExcludingExtraordinaryItemsTTM")),
            "forwardPE": safe_float(metric("valuation", "pPerEExcludingExtraordinaryItemsMostRecentFiscalYear")),
            "pegRatio": safe_float(metric("valuation", "pegRatio")),
            "priceToBook": safe_float(metric("valuation", "priceToBookMostRecentFiscalYear")),

            "eps": safe_float(metric("persharedata", "ePSBasicExcludingExtraordinaryItemsItrailing12Month")),
            "forwardEps": safe_float(metric("incomeStatement", "earningsPerShareNormalizedExcludingExtraordinaryItemsAvgDilutedSharesOutstandingTTM")),
            "bookValue": safe_float(metric("persharedata", "bookValuePerShareMostRecentFiscalYear")),
            "dividendYield": safe_float(metric("valuation", "currentDividendYieldCommonStockPrimaryIssueLTM")),

            "profitMargins": safe_float(metric("margins", "netProfitMarginPercentTrailing12Month"), 4),
            "operatingMargins": safe_float(metric("margins", "operatingMarginTrailing12Month"), 4),
            "returnOnEquity": safe_float(metric("mgmtEffectiveness", "returnOnAverageEquityTrailing12Month"), 4),
            "returnOnAssets": safe_float(metric("mgmtEffectiveness", "returnOnAverageAssetsTrailing12Month"), 4),

            "revenue": safe_int(revenue),
            "revenueGrowth": safe_float(metric("growth", "revenueChangePercentTTMPOverTTM"), 4),
            "grossProfit": safe_int(income.get("GrossProfit")),
            "grossMargins": safe_float(metric("margins", "grossMarginTrailing12Month"), 4),
            "ebitda": safe_int(metric("incomeStatement", "eBITDTrailing12Month")),

            "sector": profile.get("mgIndustry"),
            "industry": data.get("industry") or profile.get("mgIndustry"),
            "fullTimeEmployees": safe_int(profile.get("fullTimeEmployees")),
            "currentPrice": number(price_data.get("NSE") or price_data.get("BSE"))
        })

    except requests.exceptions.RequestException as e:
        return jsonify({
            "error": "Indian Stock API request failed",
            "message": str(e)
        }), 502

    except Exception as e:
        return jsonify({
            "error": "Unable to load fundamentals",
            "message": str(e)
        }), 500


# ============================================================
# NIFTY 50
# ============================================================


# ============================================================
# NIFTY 50
# ============================================================

@app.route("/api/nifty50")
def nifty50():
    try:
        stock = yf.Ticker("^NSEI")

        # Use one consistent daily data source for price and change.
        history = safe_history(
            stock,
            period="5d",
            interval="1d",
            auto_adjust=False
        )

        if history is None or history.empty:
            return jsonify({
                "name": "NIFTY 50",
                "ticker": "^NSEI",
                "currentPrice": None,
                "previousClose": None,
                "change": None,
                "changePercent": None,
                "dataAvailable": False,
                "message": "Nifty data is temporarily unavailable."
            }), 503

        closes = history["Close"].dropna()

        if closes.empty:
            return jsonify({
                "name": "NIFTY 50",
                "ticker": "^NSEI",
                "currentPrice": None,
                "dataAvailable": False,
                "message": "Nifty price is unavailable."
            }), 503

        # Latest available daily close, not guaranteed live.
        price = float(closes.iloc[-1])

        # Previous trading day's close.
        previous = (
            float(closes.iloc[-2])
            if len(closes) >= 2
            else None
        )

        change = (
            price - previous
            if previous is not None
            else None
        )

        change_percent = (
            change / previous * 100
            if previous not in (None, 0)
            else None
        )

        return jsonify({
            "name": "NIFTY 50",
            "ticker": "^NSEI",
            "currentPrice": safe_float(price),
            "previousClose": safe_float(previous),
            "change": safe_float(change),
            "changePercent": safe_float(change_percent),
            "currency": "INR",
            "dataAvailable": True,
            "priceType": "Latest available daily close",
            "dataSource": "Yahoo Finance",
            "serverTime": datetime.now(timezone.utc).isoformat()
        })

    except Exception as e:
        print("Nifty data error:", e)
        return jsonify({
            "error": "Unable to load Nifty data",
            "dataAvailable": False
        }), 503


# ============================================================
# NIFTY HISTORY
# ============================================================

@app.route("/api/nifty50/history")
def nifty_history():

    try:

        period = request.args.get(
            "period",
            "1y"
        )

        stock = yf.Ticker("^NSEI")

        history = safe_history(
            stock,
            period=period,
            interval="1d"
        )

        if history is None or history.empty:

            return jsonify({
                "data": []
            })

        data = []

        for index, row in history.iterrows():

            data.append({

                "date":
                    index.strftime("%Y-%m-%d"),

                "close":
                    safe_float(
                        row.get("Close")
                    )

            })

        return jsonify({
            "data": data
        })

    except Exception as e:

        return jsonify({

            "error":
                str(e)

        }), 500


# ============================================================
# GOLD - INR PER GRAM (22K AND 24K)
# ============================================================

INDIAN_GOLD_API_URL = os.getenv(
    "INDIAN_GOLD_API_URL",
    "https://freegoldprice.org/api/v2"
).strip()

INDIAN_GOLD_API_KEY = os.getenv(
    "INDIAN_GOLD_API_KEY",
    ""
).strip()


def fetch_indian_gold_rates():
    # Reuse cached rates to avoid unnecessary API credits.
    cached = cache_get("indian_gold_rates", 3600)

    if cached is not None:
        return cached

    if (
        not INDIAN_GOLD_API_KEY
        or INDIAN_GOLD_API_KEY == "YOUR_REAL_API_KEY"
    ):
        raise RuntimeError(
            "Missing API key. Configure INDIAN_GOLD_API_KEY."
        )

    params = urllib.parse.urlencode({
        "key": INDIAN_GOLD_API_KEY,
        "action": "GSJM"
    })

    url = f"{INDIAN_GOLD_API_URL}?{params}"

    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "SmartInvest/1.0"
        }
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            payload = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        # Log provider response without logging the API key or URL.
        try:
            body = error.read().decode(
                "utf-8", errors="replace"
            )[:500]
        except Exception:
            body = ""

        app.logger.error(
            "Gold provider HTTP %s: %s",
            error.code,
            body
        )

        if error.code == 403:
            raise RuntimeError(
                "Provider denied access (403). Check domain "
                "whitelist, account status and API permissions."
            ) from None

        if error.code == 402:
            raise RuntimeError(
                "Provider reports insufficient credits (402)."
            ) from None

        raise RuntimeError(
            f"Gold provider returned HTTP {error.code}."
        ) from None

    gold_data = payload.get("gold", {})
    inr_data = gold_data.get("INR", {})

    try:
        price_24k = float(inr_data["ask"])
    except (KeyError, TypeError, ValueError):
        raise RuntimeError(
            "Provider response has no valid gold.INR.ask field."
        ) from None

    if not math.isfinite(price_24k) or price_24k <= 0:
        raise RuntimeError("Provider returned an invalid gold price.")

    # Approximate 22K price from 24K purity.
    price_22k = price_24k * (22 / 24)

    rates = {
        "22k": round(price_22k, 2),
        "24k": round(price_24k, 2),
        "source": "FreeGoldPrice API; indicative spot estimate",
        "updatedAt": payload.get("date")
    }

    return cache_set("indian_gold_rates", rates)


@app.route("/api/gold")
def gold():
    try:
        rates = fetch_indian_gold_rates()

        return jsonify({
            "name": "Gold Price Estimates",
            "currency": "INR",
            "unit": "gram",
            "priceType": "Indicative international spot estimate",
            "currentPrice": rates["24k"],
            "prices": {
                "22k": rates["22k"],
                "24k": rates["24k"]
            },
            "change": None,
            "changePercent": None,
            "dataAvailable": True,
            "dataSource": rates["source"],
            "updatedAt": rates["updatedAt"],
            "serverTime": datetime.now(timezone.utc).isoformat(),
            "note": (
                "22K is estimated as 22/24 of 24K. "
                "These are not guaranteed Indian retail rates. "
                "Taxes, local premiums and making charges are excluded."
            )
        })

    except Exception as error:
        app.logger.warning(
            "Gold data unavailable: %s", error
        )

        return jsonify({
            "name": "Gold Price Estimates",
            "currency": "INR",
            "unit": "gram",
            "prices": {
                "22k": None,
                "24k": None
            },
            "dataAvailable": False,
            "dataSource": "FreeGoldPrice API",
            "message": str(error)
        }), 503


@app.route("/api/gold/history")
def gold_history():
    return jsonify({
        "name": "Gold Price Estimates History",
        "currency": "INR",
        "unit": "gram",
        "data": [],
        "dataAvailable": False,
        "message": (
            "Historical INR gold-rate data is not configured."
        )
    }), 503
# ============================================================
# AMFI MUTUAL FUND DATA
# ============================================================

NAV_FILE = os.path.join(
    os.path.dirname(__file__),
    "NAVAll.txt"
)


def read_amfi_nav():

    cache_key = "amfi_nav"

    cached = cache_get(
        cache_key,
        300
    )

    if cached is not None:
        return cached

    text = ""

    try:

        if os.path.isfile(NAV_FILE):

            with open(
                NAV_FILE,
                "r",
                encoding="utf-8",
                errors="ignore"
            ) as file:

                text = file.read()

        else:

            url = (
                "https://portal.amfiindia.com/"
                "spages/NAVAll.txt"
            )

            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent":
                        "Mozilla/5.0"
                }
            )

            with urllib.request.urlopen(
                req,
                timeout=15
            ) as response:

                text = response.read().decode(
                    "utf-8",
                    errors="ignore"
                )

    except Exception as e:

        print(
            "AMFI data warning:",
            e
        )

        return []

    rows = []

    for line in text.splitlines():

        parts = [
            item.strip()
            for item in line.split(";")
        ]

        # Actual AMFI format:
        #
        # scheme code
        # ISIN growth
        # ISIN dividend/reinvestment
        # scheme name
        # plan
        # option
        # NAV
        # date

        if len(parts) < 8:
            continue

        if not parts[0].isdigit():
            continue

        try:

            nav = float(parts[6])

        except Exception:

            continue

        rows.append({

            "schemeCode":
                parts[0],

            "isinGrowth":
                parts[1],

            "isinReinvestment":
                parts[2],

            "name":
                parts[3],

            "plan":
                parts[4],

            "option":
                parts[5],

            "nav":
                nav,

            "date":
                parts[7]

        })

    return cache_set(
        cache_key,
        rows
    )


# ============================================================
# MUTUAL FUND SEARCH
# ============================================================

def amfi_nav_rows():
    """Read mutual-fund NAV data from the local NAVAll.txt file."""
    import os

    nav_file = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "NAVAll.txt"
    )

    rows = []

    try:
        with open(nav_file, "r", encoding="utf-8", errors="replace") as file:
            for line in file:
                parts = [item.strip() for item in line.split(";")]

                if len(parts) < 8 or not parts[0].isdigit():
                    continue

                try:
                    nav = float(parts[6])
                except (ValueError, TypeError):
                    continue

                rows.append({
                    "schemeCode": parts[0],
                    "isinGrowth": parts[1],
                    "isinReinvestment": parts[2],
                    "name": parts[3],
                    "plan": parts[4],
                    "option": parts[5],
                    "nav": nav,
                    "date": parts[7]
                })

    except OSError as error:
        print("AMFI NAV file error:", error)

    print(f"Mutual fund NAV rows loaded: {len(rows)}")
    return rows


@app.route("/api/mutual-fund/search")
def mutual_fund_search():
    query = request.args.get("query", "").strip()

    if not query:
        return jsonify({
            "query": query,
            "count": 0,
            "results": []
        })

    try:
        rows = amfi_nav_rows()

        # Normalize the search text and fund names
        def normalize(text):
            return " ".join(
                str(text or "").lower().replace("-", " ").split()
            )

        search_query = normalize(query)
        query_words = search_query.split()
        matches = []

        for row in rows:
            name = normalize(row.get("name", ""))
            scheme_code = normalize(row.get("schemeCode", ""))
            isin_growth = normalize(row.get("isinGrowth", ""))
            isin_reinvestment = normalize(
                row.get("isinReinvestment", "")
            )

            searchable_text = " ".join([
                name,
                scheme_code,
                isin_growth,
                isin_reinvestment
            ])

            # Exact phrase, scheme code or ISIN match
            if (
                search_query in searchable_text
                or search_query == scheme_code
            ):
                score = 100
            else:
                # Allow searches with extra words, such as
                # "SBI Contra Fund", to match scheme names.
                matched_words = sum(
                    1 for word in query_words
                    if word in name
                )

                if not query_words or matched_words == 0:
                    continue

                score = matched_words / len(query_words) * 100

            matches.append((score, row))

        # Highest matching score first
        matches.sort(key=lambda item: item[0], reverse=True)

        results = [row for score, row in matches[:30]]

        return jsonify({
            "query": query,
            "count": len(results),
            "results": results,
            "dataSource": "AMFI India"
        })

    except Exception as error:
        print("Mutual fund search error:", error)

        return jsonify({
            "query": query,
            "count": 0,
            "results": [],
            "error": "Unable to retrieve mutual fund NAV data."
        }), 500


# ============================================================
# MUTUAL FUNDS
# ============================================================

@app.route("/api/mutual-funds")
def mutual_funds():

    rows = read_amfi_nav()

    query = request.args.get(
        "query",
        ""
    ).strip().lower()

    if query:

        rows = [
            row
            for row in rows
            if query in row["name"].lower()
        ]

    return jsonify({

        "count":
            len(rows),

        "data":
            rows[:100]

    })


# ============================================================
# ETF LIST
# ============================================================

@app.route("/api/etf")
def etf_list():

    results = []

    for symbol, item in ETF_SYMBOLS.items():

        try:

            stock = yf.Ticker(
                item["ticker"]
            )

            info = safe_yf_info(stock)

            history = safe_history(
                stock,
                period="5d",
                interval="1d"
            )

            price = latest_price(
                stock,
                info,
                history
            )

            results.append({

                "symbol": symbol,

                "ticker":
                    item["ticker"],

                "name":
                    item["name"],

                "currentPrice":
                    safe_float(price),

                "changePercent":
                    safe_float(
                        info.get(
                            "regularMarketChangePercent"
                        )
                    )

            })

        except Exception:

            results.append({

                "symbol": symbol,

                "ticker":
                    item["ticker"],

                "name":
                    item["name"],

                "currentPrice":
                    None,

                "changePercent":
                    None

            })

    return jsonify({

        "data":
            results

    })


# ============================================================
# ETF DETAILS
# ============================================================

@app.route("/api/etf/<path:ticker>")
def etf_details(ticker):

    normalized = normalize_search_text(
        ticker
    )

    if normalized in ETF_SYMBOLS:

        resolved = ETF_SYMBOLS[
            normalized
        ]["ticker"]

    else:

        resolved = resolve_ticker(
            ticker
        )

    if not resolved:

        return jsonify({
            "error": "ETF not found"
        }), 404

    try:

        stock = yf.Ticker(
            resolved
        )

        info = safe_yf_info(
            stock
        )

        history = safe_history(
            stock,
            period="1y",
            interval="1d"
        )

        price = latest_price(
            stock,
            info,
            history
        )

        return jsonify({

            "ticker":
                resolved,

            "name":
                info.get(
                    "longName"
                )
                or info.get(
                    "shortName"
                ),

            "currentPrice":
                safe_float(price),

            "previousClose":
                safe_float(
                    info.get(
                        "previousClose"
                    )
                ),

            "expenseRatio":
                safe_float(
                    info.get(
                        "annualReportExpenseRatio"
                    )
                ),

            "changePercent":
                safe_float(
                    info.get(
                        "regularMarketChangePercent"
                    )
                ),

            "currency":
                info.get("currency") or "INR",


            "marketCap":
                safe_int(
                    info.get(
                        "marketCap"
                    )
                )

        })

    except Exception as e:

        return jsonify({

            "error":
                "Unable to load ETF",

            "message":
                str(e)

        }), 500


# ============================================================
# SIP CALCULATOR
# ============================================================

@app.route("/api/sip-calculator", methods=["GET", "POST"])
def sip_calculator():

    data = (
        request.get_json(silent=True)
        or request.args.to_dict()
    )

    try:

        monthly = float(
            data.get(
                "monthlyInvestment",
                data.get(
                    "monthly_investment",
                    0
                )
            )
        )

        annual_return = float(
            data.get(
                "annualReturn",
                data.get(
                    "annual_return",
                    12
                )
            )
        )

        years = int(
            data.get(
                "years",
                10
            )
        )

        if monthly <= 0:
            raise ValueError(
                "Monthly investment must be greater than zero"
            )

        if years <= 0:
            raise ValueError(
                "Years must be greater than zero"
            )

        monthly_rate = (
            annual_return / 100
        ) / 12

        months = years * 12

        if monthly_rate == 0:

            future_value = (
                monthly * months
            )

        else:

            future_value = (
                monthly
                *
                (
                    (
                        (1 + monthly_rate)
                        ** months
                    )
                    - 1
                )
                /
                monthly_rate
            )

        total_investment = (
            monthly * months
        )

        estimated_returns = (
            future_value
            - total_investment
        )

        return jsonify({

            "monthlyInvestment":
                round(monthly, 2),

            "annualReturn":
                round(annual_return, 2),

            "years":
                years,

            "months":
                months,

            "totalInvestment":
                round(
                    total_investment,
                    2
                ),

            "estimatedReturns":
                round(
                    estimated_returns,
                    2
                ),

            "futureValue":
                round(
                    future_value,
                    2
                )

        })

    except Exception as e:

        return jsonify({

            "error":
                str(e)

        }), 400


# ============================================================
# MARKET SCREENER
# ============================================================

@app.route("/api/screener")
def screener():

    results = []

    stocks = {}

    for key, item in COMMON_STOCKS.items():

        symbol = item["nse"]

        stocks[symbol] = item

    for ticker, item in stocks.items():

        try:

            stock = yf.Ticker(
                ticker
            )

            info = safe_yf_info(
                stock
            )

            history = safe_history(
                stock,
                period="5d",
                interval="1d"
            )

            price = latest_price(
                stock,
                info,
                history
            )

            results.append({

                "name":
                    item["name"],

                "ticker":
                    ticker,

                "price":
                    safe_float(price),

                "marketCap":
                    safe_int(
                        info.get(
                            "marketCap"
                        )
                    ),

                "pe":
                    safe_float(
                        info.get(
                            "trailingPE"
                        )
                    ),

                "changePercent":
                    safe_float(
                        info.get(
                            "regularMarketChangePercent"
                        )
                    )

            })

        except Exception:
            continue

    return jsonify({

        "count":
            len(results),

        "data":
            results

    })


# ============================================================
# WATCHLIST
# ============================================================

@app.route(
    "/api/watchlist",
    methods=["GET", "POST", "DELETE"]
)
def watchlist():

    if request.method == "POST":

        data = request.get_json(
            silent=True
        ) or {}

        user_id = data.get(
            "user_id"
        )

        ticker = data.get(
            "ticker"
        )

        if not user_id or not ticker:

            return jsonify({

                "error":
                    "user_id and ticker required"

            }), 400

        try:

            connection = (
                get_db_connection()
            )

            cursor = connection.cursor()

            cursor.execute("""
                INSERT IGNORE INTO watchlist
                (user_id, ticker)
                VALUES (%s, %s)
            """, (
                user_id,
                ticker.upper()
            ))

            connection.commit()

            cursor.close()
            connection.close()

            return jsonify({

                "success":
                    True,

                "message":
                    "Stock added to watchlist"

            })

        except Error as e:

            return jsonify({

                "error":
                    str(e)

            }), 500

    if request.method == "DELETE":

        data = request.get_json(
            silent=True
        ) or {}

        user_id = data.get(
            "user_id"
        )

        ticker = data.get(
            "ticker"
        )

        try:

            connection = (
                get_db_connection()
            )

            cursor = connection.cursor()

            cursor.execute("""
                DELETE FROM watchlist
                WHERE user_id=%s
                AND ticker=%s
            """, (
                user_id,
                ticker.upper()
            ))

            connection.commit()

            cursor.close()
            connection.close()

            return jsonify({

                "success":
                    True

            })

        except Error as e:

            return jsonify({

                "error":
                    str(e)

            }), 500

    # GET

    user_id = request.args.get(
        "user_id"
    )

    if not user_id:

        return jsonify({
            "data": []
        })

    try:

        connection = (
            get_db_connection()
        )

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute("""
            SELECT *
            FROM watchlist
            WHERE user_id=%s
            ORDER BY created_at DESC
        """, (
            user_id,
        ))

        rows = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify({

            "data":
                rows

        })

    except Error as e:

        return jsonify({

            "error":
                str(e)

        }), 500


# ============================================================
# REGISTER
# ============================================================

@app.route(
    "/api/register",
    methods=["POST"]
)
def register():

    data = request.get_json(
        silent=True
    ) or {}

    name = str(
        data.get("name", "")
    ).strip()

    email = str(
        data.get("email", "")
    ).strip().lower()

    password = str(
        data.get("password", "")
    )

    if not name or not email or not password:

        return jsonify({

            "error":
                "All fields are required"

        }), 400

    try:

        connection = (
            get_db_connection()
        )

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users
            (name, email, password)
            VALUES (%s, %s, %s)
        """, (
            name,
            email,
            generate_password_hash(
                password
            )
        ))

        connection.commit()

        user_id = cursor.lastrowid

        cursor.close()
        connection.close()

        return jsonify({

            "success":
                True,

            "user": {

                "id":
                    user_id,

                "name":
                    name,

                "email":
                    email

            }

        })

    except Error as e:

        if "Duplicate" in str(e):

            return jsonify({

                "error":
                    "Email already registered"

            }), 409

        return jsonify({

            "error":
                str(e)

        }), 500


# ============================================================
# LOGIN
# ============================================================

@app.route(
    "/api/login",
    methods=["POST"]
)
def login():

    data = request.get_json(
        silent=True
    ) or {}

    email = str(
        data.get("email", "")
    ).strip().lower()

    password = str(
        data.get("password", "")
    )

    if not email or not password:

        return jsonify({

            "error":
                "Email and password required"

        }), 400

    try:

        connection = (
            get_db_connection()
        )

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute("""
            SELECT *
            FROM users
            WHERE email=%s
            LIMIT 1
        """, (
            email,
        ))

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if not user:

            return jsonify({

                "error":
                    "Invalid email or password"

            }), 401

        if not check_password_hash(
            user["password"],
            password
        ):

            return jsonify({

                "error":
                    "Invalid email or password"

            }), 401

        return jsonify({

            "success":
                True,

            "user": {

                "id":
                    user["id"],

                "name":
                    user["name"],

                "email":
                    user["email"]

            }

        })

    except Error as e:

        return jsonify({

            "error":
                str(e)

        }), 500


# ============================================================
# ADMIN LOGIN
# ============================================================

@app.route(
    "/api/admin-login",
    methods=["POST"]
)
def admin_login():

    data = request.get_json(
        silent=True
    ) or {}

    email = str(
        data.get("email", "")
    ).strip().lower()

    password = str(
        data.get("password", "")
    )

    try:

        connection = (
            get_db_connection()
        )

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute("""
            SELECT *
            FROM admins
            WHERE email=%s
            LIMIT 1
        """, (
            email,
        ))

        admin = cursor.fetchone()

        cursor.close()
        connection.close()

        if not admin:

            return jsonify({

                "error":
                    "Invalid admin credentials"

            }), 401

        if not check_password_hash(
            admin["password"],
            password
        ):

            return jsonify({

                "error":
                    "Invalid admin credentials"

            }), 401

        return jsonify({

            "success":
                True,

            "admin": {

                "id":
                    admin["id"],

                "name":
                    admin["name"],

                "email":
                    admin["email"]

            }

        })

    except Error as e:

        return jsonify({

            "error":
                str(e)

        }), 500


# ============================================================
# ADMIN DASHBOARD
# ============================================================

@app.route("/api/admin/dashboard")
def admin_dashboard():

    try:

        connection = (
            get_db_connection()
        )

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute(
            "SELECT COUNT(*) AS total FROM users"
        )

        total_users = cursor.fetchone()[
            "total"
        ]

        cursor.execute(
            "SELECT COUNT(*) AS total FROM watchlist"
        )

        total_watchlist = cursor.fetchone()[
            "total"
        ]

        cursor.close()
        connection.close()

        return jsonify({

            "totalUsers":
                total_users,

            "totalWatchlist":
                total_watchlist

        })

    except Error as e:

        return jsonify({

            "error":
                str(e)

        }), 500

# ============================================================
# FINANCIAL NEWS - RSS FEEDS
# ============================================================

import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

NEWS_FEEDS = [
    {
        "url": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=%5ENSEI&region=IN&lang=en-IN",
        "source": "Yahoo Finance",
        "category": "Markets"
    },
    {
        "url": "https://www.moneycontrol.com/rss/latestnews.xml",
        "source": "Moneycontrol",
        "category": "Economy"
    },
    {
        "url": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "source": "Economic Times",
        "category": "Markets"
    }
]


@app.route("/api/news")
def news():
    cached = cache_get("financial_news", 300)

    if cached is not None:
        return jsonify({
            "data": cached,
            "count": len(cached),
            "dataSource": "Financial news RSS feeds"
        })

    articles = []
    seen = set()
    feed_errors = []

    for feed in NEWS_FEEDS:
        try:
            req = urllib.request.Request(
                feed["url"],
                headers={
                    "User-Agent": "Mozilla/5.0 SmartInvest/1.0",
                    "Accept": "application/rss+xml, application/xml, text/xml"
                }
            )

            with urllib.request.urlopen(req, timeout=10) as response:
                xml_data = response.read(2_000_000)

            root = ET.fromstring(xml_data)

            # Supports RSS and Atom feeds
            items = root.findall(".//item")
            if not items:
                items = root.findall(
                    ".//{http://www.w3.org/2005/Atom}entry"
                )

            for item in items:
                def get_text(*paths):
                    for path in paths:
                        element = item.find(path)
                        if element is not None and element.text:
                            return element.text.strip()
                    return ""

                title = get_text(
                    "title",
                    "{http://www.w3.org/2005/Atom}title"
                )

                link = get_text(
                    "link",
                    "{http://www.w3.org/2005/Atom}link"
                )

                # Atom links are often stored as href attributes.
                if not link:
                    atom_link = item.find(
                        "{http://www.w3.org/2005/Atom}link"
                    )
                    if atom_link is not None:
                        link = atom_link.attrib.get("href", "")

                description = get_text(
                    "description",
                    "{http://www.w3.org/2005/Atom}summary",
                    "{http://www.w3.org/2005/Atom}content"
                )

                published = get_text(
                    "pubDate",
                    "published",
                    "updated",
                    "{http://www.w3.org/2005/Atom}published",
                    "{http://www.w3.org/2005/Atom}updated"
                )

                if not title or not link:
                    continue

                if link in seen:
                    continue

                seen.add(link)

                # Remove HTML tags from RSS descriptions.
                summary = re.sub(
                    r"<[^>]+>", " ", description
                )
                summary = re.sub(
                    r"\s+", " ", summary
                ).strip()

                published_at = None
                if published:
                    try:
                        published_at = (
                            parsedate_to_datetime(published)
                            .isoformat()
                        )
                    except (TypeError, ValueError, OverflowError):
                        published_at = published

                title_lower = title.lower()
                category = feed["category"]

                if any(word in title_lower for word in [
                    "company", "shares", "earnings", "results",
                    "stocks", "ipo", "merger"
                ]):
                    category = "Companies"
                elif any(word in title_lower for word in [
                    "inflation", "economy", "rbi", "gdp",
                    "policy", "budget"
                ]):
                    category = "Economy"

                articles.append({
                    "title": title,
                    "summary": summary or "Open the source to read the full story.",
                    "source": feed["source"],
                    "url": link,
                    "publishedAt": published_at,
                    "category": category
                })

        except Exception as error:
            app.logger.warning(
                "News feed failed (%s): %s",
                feed["source"],
                error
            )
            feed_errors.append(feed["source"])

    articles.sort(
        key=lambda article: article.get("publishedAt") or "",
        reverse=True
    )

    if articles:
        articles = articles[:50]
        cache_set("financial_news", articles)

        return jsonify({
            "data": articles,
            "count": len(articles),
            "dataSource": "Financial news RSS feeds",
            "updatedAt": datetime.now(timezone.utc).isoformat()
        })

    return jsonify({
        "data": [],
        "count": 0,
        "dataSource": "Financial news RSS feeds",
        "message": "News feeds are temporarily unavailable. Please retry.",
        "failedFeeds": feed_errors
    }), 503


# ============================================================
# DASHBOARD SUMMARY
# ============================================================

@app.route("/api/dashboard")
def dashboard():

    try:

        nifty_response = nifty50()

        gold_response = gold()

        nifty_data = (
            nifty_response
            .get_json()
            if hasattr(
                nifty_response,
                "get_json"
            )
            else {}
        )

        gold_data = (
            gold_response
            .get_json()
            if hasattr(
                gold_response,
                "get_json"
            )
            else {}
        )

        return jsonify({

            "nifty50":
                nifty_data,

            "gold":
                gold_data,

            "metadata":
                market_metadata()

        })

    except Exception as e:

        return jsonify({

            "error":
                str(e)

        }), 500


# ============================================================
# ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(error):

    if request.path.startswith("/api/"):

        return jsonify({

            "error":
                "API endpoint not found"

        }), 404

    return send_from_directory(
        FRONTEND_FOLDER,
        "index.html"
    )


@app.errorhandler(500)
def internal_error(error):

    if request.path.startswith("/api/"):

        return jsonify({

            "error":
                "Internal server error",

            "message":
                str(error)

        }), 500

    return "Internal Server Error", 500


# ============================================================
# MUTUAL FUND DETAILS API - HISTORICAL NAV
# ============================================================

from datetime import date, datetime
from calendar import monthrange
import json
import urllib.request
import urllib.error


def fetch_mutual_fund_history(scheme_code):
    """Fetch historical NAV records from MFAPI."""

    cache_key = f"mf_history_{scheme_code}"
    cached = cache_get(cache_key, 3600)

    if cached is not None:
        return cached

    url = f"https://api.mfapi.in/mf/{scheme_code}"

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(req, timeout=20) as response:
        payload = json.loads(
            response.read().decode("utf-8")
        )

    records = payload.get("data", [])
    history = []

    for record in records:
        try:
            nav_date = datetime.strptime(
                record["date"], "%d-%m-%Y"
            ).date()

            nav = float(record["nav"])

            if nav > 0:
                history.append({
                    "date": nav_date,
                    "nav": nav
                })

        except (ValueError, TypeError, KeyError):
            continue

    history.sort(key=lambda item: item["date"])

    if history:
        cache_set(cache_key, history)

    return history


@app.route(
    "/api/mutual-fund/details/<scheme_code>",
    methods=["GET"]
)
def mutual_fund_details(scheme_code):
    try:
        if not scheme_code.isdigit():
            return jsonify({"error": "Invalid scheme code"}), 400

        # Current fund name from AMFI list, if available.
        rows = amfi_nav_rows()
        fund_rows = [
            row for row in rows
            if str(row.get("schemeCode")) == scheme_code
        ]

        # Historical NAV records from MFAPI.
        history = fetch_mutual_fund_history(scheme_code)

        if not history:
            return jsonify({
                "error": "Historical NAV data unavailable",
                "schemeCode": scheme_code,
                "message": "Please retry later or check the scheme code."
            }), 502

        latest = history[-1]
        latest_date = latest["date"]
        latest_nav = latest["nav"]

        def annualized_return(years):
            target_year = latest_date.year - years
            target_month = latest_date.month
            target_day = min(
                latest_date.day,
                monthrange(target_year, target_month)[1]
            )
            target_date = date(
                target_year, target_month, target_day
            )

            eligible = [
                item for item in history
                if item["date"] <= target_date
            ]

            if not eligible:
                return None

            starting = eligible[-1]
            days = (latest_date - starting["date"]).days

            # Avoid showing a shorter period as a full-year return.
            if days < years * 365 - 7:
                return None

            return round(
                ((latest_nav / starting["nav"])
                 ** (365.25 / days) - 1) * 100,
                2
            )

        returns = {
            f"{years}Y": annualized_return(years)
            for years in range(1, 6)
        }

        return jsonify({
            "schemeCode": scheme_code,
            "name": (
                fund_rows[0].get("name")
                if fund_rows
                else scheme_code
            ),
            "currentNAV": round(latest_nav, 4),
            "navDate": latest_date.isoformat(),
            "returns": returns,
           "investorCount": None,
"investorCountMessage":
    "Investor/folio count is not provided by this NAV API.",
"historyRecords": len(history),
"history": [
    {
        "date": item["date"].strftime("%Y-%m-%d"),
        "nav": item["nav"]
    }
    for item in history
],
"dataSource": "AMFI scheme list + MFAPI historical NAV"
        })

    except urllib.error.URLError as error:
        app.logger.exception("Historical NAV provider error")
        return jsonify({
            "error": "Could not connect to historical NAV provider",
            "message": str(error),
            "schemeCode": scheme_code
        }), 502

    except Exception as error:
        app.logger.exception("Mutual fund details error")
        return jsonify({
            "error": "Unable to load mutual fund details",
            "message": str(error),
            "schemeCode": scheme_code
        }), 500


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":
    print()
    print("=" * 60)
    print(" Smart Investment Analysis System")
    print("=" * 60)

    initialize_database()

    print("AMFI NAV file:", NAV_FILE)
    print("Frontend:", FRONTEND_FOLDER)
    print("Server: http://127.0.0.1:5000")
    print("=" * 60)

    app.run(debug=True, use_reloader=False, host="0.0.0.0", port=5000)