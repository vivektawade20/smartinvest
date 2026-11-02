const API_BASE = "http://127.0.0.1:5000";

let stockChart = null;
let currentTicker = "RELIANCE.NS";


// ============================================================
// FORMAT HELPERS
// ============================================================

function formatNumber(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    const n = Number(value);

    if (Number.isNaN(n)) {
        return value;
    }

    return n.toLocaleString("en-IN", {
        maximumFractionDigits: 2
    });
}


function formatCurrency(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    const n = Number(value);

    if (Number.isNaN(n)) {
        return value;
    }

    return "₹" + n.toLocaleString("en-IN", {
        maximumFractionDigits: 2
    });
}


function formatMarketCap(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    const n = Number(value);

    if (!Number.isFinite(n)) {
        return "—";
    }

    if (Math.abs(n) >= 1e12) {
        return "₹" + (n / 1e12).toFixed(2) + " Lakh Cr";
    }

    if (Math.abs(n) >= 1e7) {
        return "₹" + (n / 1e7).toFixed(2) + " Cr";
    }

    return formatCurrency(n);
}


function formatPercent(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    const n = Number(value);

    if (!Number.isFinite(n)) {
        return "—";
    }

    return n.toFixed(2) + "%";
}


function setText(id, value) {
    const element = document.getElementById(id);

    if (element) {
        element.textContent = value;
    }
}


// ============================================================
// PROFIT / LOSS
// ============================================================

function setPL(value, percent) {
    const element = document.getElementById("todayPL");

    if (!element) {
        return;
    }

    if (
        value === null ||
        value === undefined ||
        !Number.isFinite(Number(value))
    ) {
        element.textContent = "—";
        element.classList.remove("positive", "negative");
        return;
    }

    const number = Number(value);
    const percentage = Number(percent);

    const sign =
        number > 0
            ? "+"
            : number < 0
                ? "-"
                : "";

    element.textContent =
        `${sign}${formatCurrency(Math.abs(number))} ` +
        `(${sign}${Math.abs(percentage || 0).toFixed(2)}%)`;

    element.classList.toggle("positive", number > 0);
    element.classList.toggle("negative", number < 0);
}


// ============================================================
// STOCK SEARCH
// IMPORTANT:
// Do NOT convert company name to "COMPANY NAME.NS"
// Backend resolves the real ticker.
// ============================================================

async function searchStockFromBackend(query) {

    const response = await fetch(
        `${API_BASE}/api/search-stock?query=${encodeURIComponent(query)}`
    );

    let data;

    try {
        data = await response.json();
    } catch (error) {
        throw new Error("Invalid response from server.");
    }

    if (!response.ok || data.error) {
        throw new Error(
            data.error || "Stock search failed."
        );
    }

    const results =
        Array.isArray(data.results)
            ? data.results
            : Array.isArray(data.data)
                ? data.data
                : [];

    if (!results.length) {
        throw new Error(
            `Company "${query}" not found.`
        );
    }

    // Backend already ranks the best result first.
    const result = results[0];

    const resolvedTicker =
        result.nseTicker ||
        result.nse ||
        result.ticker ||
        result.symbol ||
        result.bseTicker ||
        result.bse;

    if (!resolvedTicker) {
        throw new Error(
            "Correct stock ticker could not be resolved."
        );
    }

    let ticker = String(resolvedTicker)
        .trim()
        .toUpperCase();

    // BSE numeric code is not a Yahoo ticker.
    // Convert numeric BSE code to .BO.
    if (/^\d+$/.test(ticker)) {
        ticker = ticker + ".BO";
    }

    return {
        ticker: ticker,
        companyName:
            result.name ||
            result.companyName ||
            result.shortName ||
            result.longName ||
            query
    };
}


// ============================================================
// STOCK FIELDS
// ============================================================

function resetStockFields() {

    [
        "stockTicker",
        "companyName",
        "currentPrice",
        "marketCap",
        "peRatio",
        "sector",
        "openPrice",
        "previousClose",
        "dayHigh",
        "dayLow",
        "stockEPS",
        "stockDividend",
        "weekHigh",
        "weekLow",
        "stockVolume"
    ].forEach(id => {
        setText(id, "—");
    });

    setText(
        "companyName",
        "Loading..."
    );

    setPL(null, null);
}


// ============================================================
// LOAD STOCK
// ============================================================

async function loadStock(ticker) {

    currentTicker = ticker;

    resetStockFields();

    setText(
        "stockTicker",
        ticker
    );

    try {

        const response = await fetch(
            `${API_BASE}/api/stock-info/${encodeURIComponent(ticker)}`
        );

        const data = await response.json();

        if (!response.ok || data.error) {
            throw new Error(
                data.error || "Stock data not found."
            );
        }


        // ----------------------------------------------------
        // BASIC INFORMATION
        // ----------------------------------------------------

        setText(
            "stockTicker",
            data.ticker || ticker
        );

        setText(
            "companyName",
            data.companyName ||
            data.shortName ||
            data.longName ||
            "Company"
        );


        // ----------------------------------------------------
        // PRICE
        // ----------------------------------------------------

        setText(
            "currentPrice",
            formatCurrency(data.currentPrice)
        );


        // ----------------------------------------------------
        // MARKET INFORMATION
        // ----------------------------------------------------

        setText(
            "marketCap",
            formatMarketCap(data.marketCap)
        );

        setText(
            "peRatio",
            formatNumber(data.peRatio)
        );

        setText(
            "sector",
            data.sector || "—"
        );


        // ----------------------------------------------------
        // DAY PRICE DATA
        // ----------------------------------------------------

        setText(
            "openPrice",
            formatCurrency(data.open)
        );

        setText(
            "previousClose",
            formatCurrency(data.previousClose)
        );

        setText(
            "dayHigh",
            formatCurrency(data.dayHigh)
        );

        setText(
            "dayLow",
            formatCurrency(data.dayLow)
        );


        // ----------------------------------------------------
        // FUNDAMENTAL VALUES
        // ----------------------------------------------------

        setText(
            "stockEPS",
            formatCurrency(data.eps)
        );

        setText(
            "stockDividend",
            formatPercent(data.dividendYield)
        );


        // ----------------------------------------------------
        // 52 WEEK
        // ----------------------------------------------------

        setText(
            "weekHigh",
            formatCurrency(data["52WeekHigh"])
        );

        setText(
            "weekLow",
            formatCurrency(data["52WeekLow"])
        );


        // ----------------------------------------------------
        // VOLUME
        // ----------------------------------------------------

        setText(
            "stockVolume",
            formatNumber(data.volume)
        );


        // ----------------------------------------------------
        // TODAY P/L
        // ----------------------------------------------------

        setPL(
            data.todayProfitLoss ??
            data.change,

            data.todayProfitLossPercent ??
            data.changePercent
        );


        // ----------------------------------------------------
        // LOAD OTHER MODULE DATA
        // ----------------------------------------------------

        await Promise.allSettled([
            loadTechnical(ticker),
            loadFundamentals(ticker),
            loadChart(ticker),
            loadNews(ticker)
        ]);

    } catch (error) {

        console.error(
            "Stock Error:",
            error
        );

        setText(
            "companyName",
            "Stock not found"
        );

        alert(
            error.message ||
            "Stock data nahi mila."
        );
    }
}


// ============================================================
// TECHNICAL ANALYSIS
// ============================================================

async function loadTechnical(ticker) {

    try {

        const response = await fetch(
            `${API_BASE}/api/technical/${encodeURIComponent(ticker)}`
        );

        const data = await response.json();

        if (!response.ok || data.error) {
            throw new Error(
                data.error ||
                "Technical data not found."
            );
        }


        setText(
            "sma20",
            formatCurrency(data.SMA20)
        );

        setText(
            "sma50",
            formatCurrency(data.SMA50)
        );

        setText(
            "sma200",
            formatCurrency(data.SMA200)
        );

        setText(
            "rsi",
            formatNumber(data.RSI14)
        );

        setText(
            "macd",
            formatNumber(data.MACD)
        );

    } catch (error) {

        console.error(
            "Technical Error:",
            error
        );

        [
            "sma20",
            "sma50",
            "sma200",
            "rsi",
            "macd"
        ].forEach(id => {
            setText(id, "—");
        });
    }
}


// ============================================================
// FUNDAMENTALS
// ============================================================

async function loadFundamentals(ticker) {

    try {

        const response = await fetch(
            `${API_BASE}/api/fundamentals/${encodeURIComponent(ticker)}`
        );

        const data = await response.json();

        if (!response.ok || data.error) {
            throw new Error(
                data.error ||
                "Fundamental data not found."
            );
        }


        setText(
            "revenue",
            formatMarketCap(data.revenue)
        );

        setText(
            "profit",
            formatMarketCap(data.profit)
        );

        setText(
            "eps",
            formatCurrency(data.eps)
        );


        const roe =
            data.returnOnEquity !== null &&
            data.returnOnEquity !== undefined
                ? Number(data.returnOnEquity) * 100
                : null;


        setText(
            "roe",
            formatPercent(roe)
        );

        setText(
            "debtEquity",
            formatNumber(data.debtToEquity)
        );

        setText(
            "dividend",
            formatPercent(data.dividendYield)
        );

    } catch (error) {

        console.error(
            "Fundamental Error:",
            error
        );

        [
            "revenue",
            "profit",
            "eps",
            "roe",
            "debtEquity",
            "dividend"
        ].forEach(id => {
            setText(id, "—");
        });
    }
}


// ============================================================
// HISTORICAL CHART
// ============================================================

async function loadChart(ticker) {

    const periodElement =
        document.getElementById("chartPeriod");

    const period =
        periodElement
            ? periodElement.value
            : "1y";


    try {

        const response = await fetch(
            `${API_BASE}/api/stock-history/` +
            `${encodeURIComponent(ticker)}` +
            `?period=${encodeURIComponent(period)}`
        );

        const data = await response.json();

        if (!response.ok || data.error) {
            throw new Error(
                data.error ||
                "Chart data not found."
            );
        }


        const labels = [];
        const prices = [];


        (data.data || []).forEach(item => {

            if (!item.date) {
                return;
            }

            const price =
                Number(item.close);

            if (!Number.isFinite(price)) {
                return;
            }

            labels.push(item.date);
            prices.push(price);
        });


        if (
            labels.length &&
            prices.length
        ) {

            drawChart(
                labels,
                prices,
                period
            );

        } else {

            throw new Error(
                "No chart data available."
            );
        }

    } catch (error) {

        console.error(
            "Chart Error:",
            error
        );

        if (stockChart) {
            stockChart.destroy();
            stockChart = null;
        }
    }
}


// ============================================================
// DRAW CHART
// ============================================================

function drawChart(
    labels,
    prices,
    period
) {

    const canvas =
        document.getElementById(
            "stockChart"
        );

    if (
        !canvas ||
        typeof Chart === "undefined"
    ) {
        return;
    }


    if (stockChart) {
        stockChart.destroy();
    }


    stockChart =
        new Chart(
            canvas.getContext("2d"),
            {
                type: "line",

                data: {

                    labels: labels,

                    datasets: [

                        {
                            label: "Stock Price",

                            data: prices,

                            borderWidth: 2,

                            pointRadius:
                                period === "1d"
                                    ? 0
                                    : 1,

                            tension: 0.25,

                            fill: true
                        }

                    ]
                },


                options: {

                    responsive: true,

                    maintainAspectRatio: false,


                    interaction: {

                        intersect: false,

                        mode: "index"
                    },


                    plugins: {

                        legend: {
                            display: false
                        },


                        tooltip: {

                            callbacks: {

                                label: function(ctx) {

                                    return (
                                        "₹" +
                                        Number(
                                            ctx.parsed.y
                                        ).toLocaleString(
                                            "en-IN",
                                            {
                                                maximumFractionDigits: 2
                                            }
                                        )
                                    );
                                }
                            }
                        }
                    },


                    scales: {

                        x: {

                            grid: {
                                display: false
                            },

                            ticks: {

                                maxTicksLimit:
                                    period === "1d"
                                        ? 8
                                        : 7,

                                autoSkip: true
                            }
                        },


                        y: {

                            ticks: {

                                callback:
                                    function(value) {

                                        return (
                                            "₹" +
                                            Number(
                                                value
                                            ).toLocaleString(
                                                "en-IN"
                                            )
                                        );
                                    }
                            }
                        }
                    }
                }
            }
        );
}


// ============================================================
// GOLD
// ============================================================

async function loadGold() {

    try {

        const response =
            await fetch(
                `${API_BASE}/api/gold`
            );

        const data =
            await response.json();

        if (
            !response.ok ||
            data.error
        ) {
            throw new Error(
                data.error ||
                "Gold data not found."
            );
        }


        setText(
            "goldPrice",
            formatCurrency(
                data.currentPrice
            )
        );

        setText(
            "goldLargePrice",
            formatCurrency(
                data.currentPrice
            )
        );

        setText(
            "goldHigh",
            formatCurrency(
                data.dayHigh
            )
        );

        setText(
            "goldLow",
            formatCurrency(
                data.dayLow
            )
        );

        setText(
            "gold52High",
            formatCurrency(
                data["52WeekHigh"]
            )
        );

        setText(
            "gold52Low",
            formatCurrency(
                data["52WeekLow"]
            )
        );

    } catch (error) {

        console.error(
            "Gold Error:",
            error
        );

        setText(
            "goldPrice",
            "Unavailable"
        );

        setText(
            "goldLargePrice",
            "Unavailable"
        );
    }
}


// ============================================================
// SIP CALCULATOR
// ============================================================

async function calculateSIP() {

    const amount =
        Number(
            document.getElementById(
                "sipAmount"
            )?.value
        );

    const annualReturn =
        Number(
            document.getElementById(
                "sipReturn"
            )?.value
        );

    const years =
        Number(
            document.getElementById(
                "sipYears"
            )?.value
        );


    if (
        amount <= 0 ||
        annualReturn < 0 ||
        years <= 0
    ) {

        alert(
            "Please enter valid SIP details."
        );

        return;
    }


    try {

        const response =
            await fetch(
                `${API_BASE}/api/sip-calculator` +
                `?monthlyInvestment=${amount}` +
                `&annualReturn=${annualReturn}` +
                `&years=${years}`
            );


        const data =
            await response.json();


        if (
            !response.ok ||
            data.error
        ) {

            throw new Error(
                data.error ||
                "SIP calculation error."
            );
        }


        setText(
            "sipInvested",
            formatCurrency(
                data.totalInvestment
            )
        );

        setText(
            "sipReturns",
            formatCurrency(
                data.estimatedReturns
            )
        );

        setText(
            "sipFuture",
            formatCurrency(
                data.futureValue
            )
        );

    } catch (error) {

        console.error(
            "SIP Error:",
            error
        );

        alert(
            "SIP calculation failed."
        );
    }
}


// ============================================================
// NEWS
// ============================================================

async function loadNews(ticker) {

    const container =
        document.getElementById(
            "newsContainer"
        );

    if (!container) {
        return;
    }


    container.innerHTML =
        '<div class="loading-card">' +
        'Loading market news...' +
        '</div>';


    try {

        const response =
            await fetch(
                `${API_BASE}/api/news/` +
                `${encodeURIComponent(ticker)}`
            );


        const data =
            await response.json();


        if (
            !response.ok ||
            data.error
        ) {

            throw new Error(
                data.error ||
                "News unavailable."
            );
        }


        const items =
            Array.isArray(data.news)
                ? data.news
                : Array.isArray(data.data)
                    ? data.data
                    : [];


        if (!items.length) {

            container.innerHTML =
                '<div class="loading-card">' +
                'No recent financial news available.' +
                '</div>';

            return;
        }


        container.innerHTML =
            items
                .slice(0, 8)
                .map(item => {

                    const title =
                        item.title ||
                        item.headline ||
                        "Financial News";

                    const link =
                        item.link ||
                        item.url ||
                        "#";

                    const publisher =
                        item.publisher ||
                        item.source ||
                        "Financial News";


                    return `
                        <article class="news-card">

                            <span>
                                ${escapeHtml(publisher)}
                            </span>

                            <h3>
                                ${escapeHtml(title)}
                            </h3>

                            <a
                                href="${escapeAttr(link)}"
                                target="_blank"
                                rel="noopener noreferrer"
                            >
                                Read News →
                            </a>

                        </article>
                    `;
                })
                .join("");

    } catch (error) {

        console.error(
            "News Error:",
            error
        );

        container.innerHTML =
            '<div class="loading-card">' +
            'Financial news unavailable right now.' +
            '</div>';
    }
}


// ============================================================
// SECURITY HELPERS
// ============================================================

function escapeHtml(value) {

    return String(value).replace(
        /[&<>'"]/g,

        character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            "'": "&#39;",
            "\"": "&quot;"
        })[character]
    );
}


function escapeAttr(value) {
    return escapeHtml(value);
}


// ============================================================
// SEARCH SETUP
// ============================================================

function setupSearch() {

    const input =
        document.getElementById(
            "stockSearch"
        );

    const button =
        document.getElementById(
            "searchBtn"
        );


    if (!input || !button) {
        return;
    }


    async function searchStock() {

        const value =
            input.value.trim();


        if (!value) {

            alert(
                "Please enter a company name or stock symbol."
            );

            return;
        }


        button.disabled = true;

        button.textContent =
            "Searching...";


        try {

            // IMPORTANT:
            // Search backend first.
            // Do NOT create "COMPANY NAME.NS".

            const result =
                await searchStockFromBackend(
                    value
                );


            console.log(
                "Resolved Stock:",
                result
            );


            // Now load the correct Yahoo ticker.

            await loadStock(
                result.ticker
            );


            // Scroll to stock analysis.

            document
                .getElementById("stocks")
                ?.scrollIntoView({
                    behavior: "smooth"
                });


        } catch (error) {

            console.error(
                "Search Error:",
                error
            );

            alert(
                error.message ||
                "Company not found."
            );

        } finally {

            button.disabled = false;

            button.textContent =
                "Analyze";
        }
    }


    button.addEventListener(
        "click",
        searchStock
    );


    input.addEventListener(
        "keydown",
        function(event) {

            if (event.key === "Enter") {
                searchStock();
            }
        }
    );
}


// ============================================================
// CHART PERIOD
// ============================================================

function setupChartPeriod() {

    const element =
        document.getElementById(
            "chartPeriod"
        );


    if (!element) {
        return;
    }


    element.addEventListener(
        "change",
        function() {

            if (currentTicker) {
                loadChart(
                    currentTicker
                );
            }
        }
    );
}

// ============================================================
// THEME
// Theme toggle disabled
// ============================================================

function setupTheme() {
    return;
}


// ============================================================
// SCROLL
// ============================================================

function scrollToSection(id) {

    document
        .getElementById(id)
        ?.scrollIntoView({
            behavior: "smooth"
        });
}


// ============================================================
// MARKET OVERVIEW
// ============================================================

function loadMarketOverview() {

    loadIndex(
        "^NSEI",
        "niftyPrice"
    );

    loadIndex(
        "^BSESN",
        "sensexPrice"
    );
}


async function loadIndex(
    symbol,
    elementId
) {

    try {

        const response =
            await fetch(
                `${API_BASE}/api/stock-info/` +
                `${encodeURIComponent(symbol)}`
            );


        const data =
            await response.json();


        if (
            response.ok &&
            !data.error
        ) {

            setText(
                elementId,
                formatNumber(
                    data.currentPrice
                )
            );
        }

    } catch (error) {

        console.warn(
            "Index data unavailable:",
            symbol
        );
    }
}


// ============================================================
// START APPLICATION
// ============================================================

document.addEventListener(
    "DOMContentLoaded",
    function() {

        console.log(
            "SmartInvest Dashboard Started"
        );


        setupSearch();

        setupChartPeriod();

        setupTheme();


        // Default stock

        loadStock(
            "RELIANCE.NS"
        );


        // Gold

        loadGold();


        // Market overview

        loadMarketOverview();


        // SIP

        document
            .getElementById("sipBtn")
            ?.addEventListener(
                "click",
                calculateSIP
            );
    }
);                                      