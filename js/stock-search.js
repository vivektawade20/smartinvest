document.addEventListener("DOMContentLoaded", () => {

    const API_BASE =
        "http://127.0.0.1:5000";


    const inputs =
        document.querySelectorAll(
            ".global-stock-search"
        );


    inputs.forEach(input => {


        const wrapper =
            input.closest(
                ".global-search-wrapper"
            );


        if (!wrapper) {
            return;
        }


        const resultsBox =
            wrapper.querySelector(
                ".stock-search-results"
            );


        const searchButton =
            wrapper.querySelector(
                ".global-search-btn"
            );


        /* =============================================
           SEARCH
        ============================================= */


        async function performSearch() {

            const query =
                input.value.trim();


            if (!query) {

                input.focus();

                return;

            }


            resultsBox.innerHTML = `
                <div class="search-loading">
                    Searching...
                </div>
            `;


            resultsBox.classList.add(
                "show"
            );


            try {

                const response =
                    await fetch(
                        `${API_BASE}/api/search-stock?query=${encodeURIComponent(query)}`
                    );


                const data =
                    await response.json();


                if (
                    !response.ok ||
                    !data.results ||
                    data.results.length === 0
                ) {

                    resultsBox.innerHTML = `

                        <div class="search-empty">

                            <span>🔍</span>

                            <p>
                                Company not found
                            </p>

                            <small>
                                Try company name,
                                NSE symbol or BSE code
                            </small>

                        </div>

                    `;

                    return;

                }


                resultsBox.innerHTML = "";


                data.results.forEach(
                    stock => {


                        const item =
                            document.createElement(
                                "div"
                            );


                        item.className =
                            "stock-search-result";


                        const ticker =
                            stock.nseTicker ||
                            stock.bseCode ||
                            stock.symbol;


                        item.innerHTML = `

                            <div class="search-stock-icon">

                                ${
                                    stock.symbol
                                        ? stock.symbol
                                            .substring(0, 2)
                                        : "ST"
                                }

                            </div>


                            <div class="search-stock-info">

                                <strong>
                                    ${
                                        stock.name ||
                                        "Unknown Company"
                                    }
                                </strong>


                                <div>

                                    <span>
                                        ${
                                            stock.symbol ||
                                            ""
                                        }
                                    </span>


                                    <span
                                        class="search-exchange">

                                        ${
                                            stock.exchange ||
                                            "NSE"
                                        }

                                    </span>

                                </div>

                            </div>


                            <span class="search-arrow">
                                →
                            </span>

                        `;


                        /*
                         * =================================
                         * DIRECT STOCK ANALYSIS
                         * =================================
                         */

                        item.addEventListener(
                            "click",
                            () => {

                                window.location.href =
                                    `stock-analysis.html?ticker=${encodeURIComponent(ticker)}`;

                            }
                        );


                        resultsBox.appendChild(
                            item
                        );

                    }
                );


            } catch (error) {

                console.error(
                    "Stock Search Error:",
                    error
                );


                resultsBox.innerHTML = `

                    <div class="search-empty">

                        <span>⚠️</span>

                        <p>
                            Search failed
                        </p>

                        <small>
                            Make sure Flask server
                            is running
                        </small>

                    </div>

                `;

            }

        }


        /* =============================================
           INPUT
        ============================================= */


        input.addEventListener(
            "input",
            () => {

                const value =
                    input.value.trim();


                if (
                    value.length < 2
                ) {

                    resultsBox.innerHTML = "";

                    resultsBox.classList.remove(
                        "show"
                    );

                    return;

                }


                performSearch();

            }
        );


        /* =============================================
           ENTER
        ============================================= */


        input.addEventListener(
            "keydown",
            event => {

                if (
                    event.key === "Enter"
                ) {

                    event.preventDefault();

                    const firstResult =
                        resultsBox.querySelector(
                            ".stock-search-result"
                        );


                    if (firstResult) {

                        firstResult.click();

                    } else {

                        performSearch();

                    }

                }

            }
        );


        /* =============================================
           BUTTON
        ============================================= */


        if (searchButton) {

            searchButton.addEventListener(
                "click",
                event => {

                    event.preventDefault();

                    const firstResult =
                        resultsBox.querySelector(
                            ".stock-search-result"
                        );


                    if (firstResult) {

                        firstResult.click();

                    } else {

                        performSearch();

                    }

                }
            );

        }

    });


    /* =============================================
       CLOSE SEARCH
    ============================================= */


    document.addEventListener(
        "click",
        event => {

            if (
                !event.target.closest(
                    ".global-search-wrapper"
                )
            ) {

                document
                    .querySelectorAll(
                        ".stock-search-results"
                    )
                    .forEach(
                        box => {

                            box.classList.remove(
                                "show"
                            );

                        }
                    );

            }

        }
    );

});