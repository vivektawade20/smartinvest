let currentTicker = "";
let stockChart = null;


const searchInput =
    document.getElementById("stockSearch");

const searchButton =
    document.getElementById("searchStockBtn");


if(searchButton){

    searchButton.addEventListener(
        "click",
        searchStock
    );

}


if(searchInput){

    searchInput.addEventListener(
        "keydown",
        function(event){

            if(event.key === "Enter"){
                searchStock();
            }

        }
    );

}


async function searchStock(){

    const query =
        searchInput.value.trim();

    if(!query){

        alert("Enter company name or symbol.");

        return;
    }


    const results =
        document.getElementById("searchResults");

    results.innerHTML =
        "Searching...";


    try{

        const response =
            await fetch(
                `${API.searchStock}?q=${encodeURIComponent(query)}`
            );

        const data =
            await response.json();

        const stocks =
            Array.isArray(data)
            ? data
            : data.results || data.data || [];


        if(!stocks.length){

            results.innerHTML =
                "<div class='result-panel'>No company found.</div>";

            return;

        }


        results.innerHTML = stocks.map(stock => `

            <button
                class="search-result-item"
                onclick="selectStock('${stock.symbol || stock.ticker}')"
            >

                <strong>
                    ${stock.name || stock.shortname || "Company"}
                </strong>

                <span>
                    ${stock.symbol || stock.ticker || ""}
                </span>

            </button>

        `).join("");


    }catch(error){

        results.innerHTML =
            "<div class='result-panel'>Search failed.</div>";

    }

}


async function selectStock(ticker){

    currentTicker = ticker;

    document.getElementById("searchResults")
        .innerHTML = "";

    await loadStockInfo(ticker);

    await loadStockHistory(ticker);

}


async function loadStockInfo(ticker){

    try{

        const response =
            await fetch(
                `${API.stockInfo}/${encodeURIComponent(ticker)}`
            );

        const data =
            await response.json();


        setText(
            "companyName",
            data.name ||
            data.companyName ||
            "Company"
        );

        setText(
            "stockSymbol",
            data.symbol ||
            data.ticker ||
            ticker
        );

        setText(
            "stockPrice",
            formatValue(
                data.currentPrice ??
                data.price
            )
        );

        setText(
            "stockChange",
            formatValue(
                data.changePercent ??
                data.change
            )
        );

        setText(
            "stockSector",
            data.sector
        );


        setText(
            "marketCap",
            formatValue(data.marketCap)
        );

        setText(
            "peRatio",
            formatValue(
                data.pe ??
                data.peRatio
            )
        );

        setText(
            "eps",
            formatValue(data.eps)
        );

        setText(
            "bookValue",
            formatValue(data.bookValue)
        );

        setText(
            "pbRatio",
            formatValue(
                data.pb ??
                data.pbRatio
            )
        );

        setText(
            "dividendYield",
            formatValue(
                data.dividendYield
            )
        );

        setText(
            "weekHigh",
            formatValue(
                data.fiftyTwoWeekHigh ??
                data.week52High
            )
        );

        setText(
            "weekLow",
            formatValue(
                data.fiftyTwoWeekLow ??
                data.week52Low
            )
        );


    }catch(error){

        console.error(error);

    }

}


async function loadStockHistory(ticker){

    const period =
        document.getElementById("historyPeriod")
        ?.value || "1y";

    try{

        const response =
            await fetch(
                `${API.stockHistory}/${encodeURIComponent(ticker)}?period=${period}`
            );

        const data =
            await response.json();

        const history =
            Array.isArray(data)
            ? data
            : data.history || data.data || [];


        const labels =
            history.map(x =>
                x.date ||
                x.datetime ||
                x.time
            );

        const prices =
            history.map(x =>
                Number(
                    x.close ??
                    x.price ??
                    x.Close
                )
            );


        const canvas =
            document.getElementById("stockChart");

        if(!canvas) return;


        if(stockChart){
            stockChart.destroy();
        }


        stockChart =
            new Chart(canvas, {

                type:"line",

                data:{

                    labels,

                    datasets:[{

                        label:"Price",

                        data:prices,

                        tension:0.35,

                        fill:true

                    }]

                },

                options:{

                    responsive:true,

                    maintainAspectRatio:false,

                    plugins:{

                        legend:{
                            display:false
                        }

                    },

                    scales:{

                        x:{
                            grid:{
                                display:false
                            }
                        },

                        y:{
                            beginAtZero:false
                        }

                    }

                }

            });


    }catch(error){

        console.error(error);

    }

}


const historyPeriod =
    document.getElementById("historyPeriod");

if(historyPeriod){

    historyPeriod.addEventListener(
        "change",
        () => {

            if(currentTicker){
                loadStockHistory(currentTicker);
            }

        }
    );

}


const watchlistButton =
    document.getElementById("watchlistBtn");

if(watchlistButton){

    watchlistButton.addEventListener(
        "click",
        addToWatchlist
    );

}


async function addToWatchlist(){

    if(!currentTicker){

        alert("Search a stock first.");

        return;

    }


    try{

        const user =
            JSON.parse(
                localStorage.getItem("user") || "{}"
            );


        const response =
            await fetch(
                API.watchlist,
                {
                    method:"POST",

                    headers:{
                        "Content-Type":
                            "application/json"
                    },

                    body:JSON.stringify({

                        userId:
                            user.id ||
                            user.userId ||
                            1,

                        ticker:
                            currentTicker

                    })

                }
            );


        const data =
            await response.json();


        alert(
            data.message ||
            "Stock added to watchlist."
        );


    }catch(error){

        alert(
            "Unable to update watchlist."
        );

    }

}


function setText(id,value){

    const element =
        document.getElementById(id);

    if(element){

        element.textContent =
            value == null || value === ""
            ? "--"
            : value;

    }

}


function formatValue(value){

    if(value == null){
        return "--";
    }

    if(typeof value === "number"){

        return value.toLocaleString(
            "en-IN",
            {
                maximumFractionDigits:2
            }
        );

    }

    return value;

}