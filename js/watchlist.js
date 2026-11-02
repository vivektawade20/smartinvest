document.addEventListener(
    "DOMContentLoaded",
    loadWatchlist
);


async function loadWatchlist(){

    const container =
        document.getElementById(
            "watchlistContainer"
        );

    if(!container) return;


    const user =
        JSON.parse(
            localStorage.getItem("user") || "{}"
        );


    const userId =
        user.id ||
        user.userId ||
        1;


    try{

        const response =
            await fetch(
                `${API.watchlist}?userId=${userId}`
            );

        const data =
            await response.json();


        const stocks =
            Array.isArray(data)
            ? data
            : data.watchlist ||
              data.data ||
              [];


        if(!stocks.length){

            container.innerHTML = `

                <div class="empty-state">

                    <div class="empty-icon">
                        ⭐
                    </div>

                    <h3>
                        Your Watchlist is Empty
                    </h3>

                    <p>
                        Add stocks from Stock Analysis.
                    </p>

                    <a
                        href="stock-analysis.html"
                        class="btn btn-primary"
                    >
                        Analyze Stocks
                    </a>

                </div>

            `;

            return;

        }


        container.innerHTML = `

            <div class="watchlist-grid">

                ${stocks.map(stock => `

                    <div class="watchlist-card">

                        <div>

                            <span class="watch-symbol">
                                ${stock.ticker ||
                                  stock.symbol ||
                                  "--"}
                            </span>

                            <strong>
                                ${stock.name || ""}
                            </strong>

                        </div>

                        <button
                            class="delete-btn"
                            onclick="removeStock('${stock.ticker || stock.symbol}')"
                        >
                            ✕
                        </button>

                    </div>

                `).join("")}

            </div>

        `;


    }catch(error){

        container.innerHTML = `
            <div class="empty-state">
                Unable to load watchlist.
            </div>
        `;

    }

}


async function removeStock(ticker){

    if(!confirm(
        `Remove ${ticker} from watchlist?`
    )){
        return;
    }


    const user =
        JSON.parse(
            localStorage.getItem("user") || "{}"
        );


    const userId =
        user.id ||
        user.userId ||
        1;


    try{

        await fetch(
            `${API.watchlist}?userId=${userId}&ticker=${encodeURIComponent(ticker)}`,
            {
                method:"DELETE"
            }
        );

        loadWatchlist();

    }catch(error){

        alert(
            "Unable to remove stock."
        );

    }

}