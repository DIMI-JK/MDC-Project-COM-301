
// ==========================================
// REVORA - SIDE PANEL JAVASCRIPT
// ==========================================


// HTML ELEMENTS

const analyzeBtn = document.getElementById("analyzeBtn");

const buttonText = document.getElementById("buttonText");

const productUrlInput = document.getElementById("productUrl");

const detectedProductBox = document.getElementById("detectedProductBox");

const detectedProductName = document.getElementById("detectedProductName");

const resultContent = document.getElementById("resultContent");

const resultStatus = document.getElementById("resultStatus");

const resultBadge = document.getElementById("resultBadge");


// VARIABLES

let detectedProductURL = "";

let isAnalyzing = false;


// ==========================================
// STATUS HANDLING
// ==========================================

function showStatus(message, type = "") {

    resultStatus.textContent = message;

    resultStatus.className = "status-message";

    if (type) {
        resultStatus.classList.add(type);
    }
}


function showBadge(message, type = "") {

    resultBadge.textContent = message;

    resultBadge.className = "status-badge";

    if (type) {
        resultBadge.classList.add(type);
    }
}


// ==========================================
// FLIPKART URL VALIDATION
// ==========================================


function isValidFlipkartURL(url) {
    try {
        const parsed = new URL(url.trim());

        const hostname = parsed.hostname.toLowerCase();

        const isFlipkart =
            hostname === "flipkart.com" ||
            hostname.endsWith(".flipkart.com");

        const isValidPath =
            parsed.pathname.includes("/p/") ||
            parsed.pathname.includes("/product-reviews/");

        return (
            parsed.protocol === "https:" &&
            isFlipkart &&
            isValidPath
        );
    } catch (error) {
        return false;
    }
}



// ==========================================
// DETECT ACTIVE PRODUCT TAB
// ==========================================


async function detectProductLink() {

    try {

        const tabs = await chrome.tabs.query({

            active: true,
            lastFocusedWindow: true

        });

        const tab = tabs[0];

        if (!tab || !tab.url) {

            detectedProductURL = "";
            productUrlInput.value = "";

            showStatus("No active tab found", true);

            return;

        }

        const url = tab.url;

        if (isValidFlipkartURL(url)) {

            detectedProductURL = url;
            productUrlInput.value = url;

            const parsed = new URL(url);

            if (parsed.pathname.includes("/product-reviews/")) {

                showStatus("Flipkart review page detected");

            } else {

                showStatus("Flipkart product page detected");

            }

            console.log("REVORA detected URL:", url);

        } else {

            detectedProductURL = "";
            productUrlInput.value = "";

            showStatus("Open a Flipkart product or review page");

        }

    } catch (error) {

        console.error("REVORA URL detection:", error);

        showStatus("Unable to detect product URL", true);

    }

}


// ==========================================
// MANUAL URL INPUT
// ==========================================

productUrlInput.addEventListener("input", () => {

    detectedProductURL = productUrlInput.value.trim();

    // Manual URL entry does not have a verified tab title.
    detectedProductBox.hidden = true;

});


// ==========================================
// BACKEND CONNECTION CHECK
// ==========================================

async function checkBackend() {

    try {

        const response = await chrome.runtime.sendMessage({
            action: "REVORA_PING"
        });

        if (!response || !response.success) {

            throw new Error(
                response?.error || "Backend unavailable."
            );

        }

        console.log("REVORA backend connected.");

    } catch (error) {

        console.error(
            "REVORA Backend Connection Error:",
            error
        );

        showStatus(
            "Flask backend is unavailable. Please start app.py.",
            "error"
        );

    }
}


// ==========================================
// CREATE RESULT ITEM
// ==========================================

function createResultItem(label, value) {

    const item = document.createElement("div");

    item.className = "result-item";

    const resultLabel = document.createElement("span");

    resultLabel.className = "result-label";

    resultLabel.textContent = label;


    const resultValue = document.createElement("span");

    resultValue.className = "result-value";

    resultValue.textContent = value;


    item.append(resultLabel, resultValue);

    return item;
}


// ==========================================
// DISPLAY ANALYSIS RESULTS
// ==========================================

function displayResults(data) {

    const summary = data.summary || {};

    const reviews = Array.isArray(data.reviews)
        ? data.reviews
        : [];


    resultContent.replaceChildren();


    // SUMMARY

    const summaryBox = document.createElement("div");

    summaryBox.className = "summary-box";


    const heading = document.createElement("h4");

    heading.textContent = "Analysis Summary";

    summaryBox.appendChild(heading);


    const total = Number(
        summary.evaluated ?? reviews.length
    );

    const genuine = Number(summary.genuine ?? 0);

    const fake = Number(summary.fake ?? 0);


    summaryBox.appendChild(
        createResultItem("Total Reviews", String(total))
    );

    summaryBox.appendChild(
        createResultItem("Genuine Reviews", String(genuine))
    );

    summaryBox.appendChild(
        createResultItem("Fake Reviews", String(fake))
    );


    resultContent.appendChild(summaryBox);


    // REVIEW DETAILS

    if (reviews.length === 0) {

        const empty = document.createElement("p");

        empty.className = "empty-message";

        empty.textContent =
            "No individual review details were returned by the backend.";

        resultContent.appendChild(empty);

        return;
    }


    const reviewsHeading = document.createElement("h4");

    reviewsHeading.textContent = "Review Predictions";

    resultContent.appendChild(reviewsHeading);


    reviews.slice(0,5).forEach((review, index) => {

        const card = document.createElement("div");

        card.className = "review-card";


        const title = document.createElement("h4");

        title.textContent =
            review.title || `Review ${index + 1}`;


        const text = document.createElement("p");

        text.textContent =
            review.text ||
            review.review_text ||
            "No review text available";


        const prediction = document.createElement("p");

        prediction.textContent =
            `Prediction: ${review.prediction || "Unknown"}`;


        card.append(title, text, prediction);


        if (
            review.rating !== undefined &&
            review.rating !== null
        ) {

            const rating = document.createElement("p");

            rating.textContent =
                `Rating: ${review.rating}/5`;

            card.appendChild(rating);

        }


        resultContent.appendChild(card);

    });

}


// ==========================================
// ANALYZE PRODUCT
// ==========================================

analyzeBtn.addEventListener("click", async () => {

    if (isAnalyzing) {
        return;
    }

    try {

        const productURL = productUrlInput.value.trim();

        // VALIDATE URL

        if (!productURL) {

            throw new Error(
                "Please open a Flipkart product page or enter a product URL."
            );

        }

        const productUrl = document.getElementById("productUrl").value.trim();

        if (!isValidFlipkartURL(productURL)) {

            throw new Error(
                "Invalid Flipkart product URL. Please enter a valid product link containing /p/."
            );

        }


        // START ANALYSIS

        isAnalyzing = true;

        analyzeBtn.disabled = true;

        buttonText.textContent = "Analyzing...";

        showBadge("Processing");

        showStatus(
            "Scraping reviews and analyzing authenticity. Please wait."
        );

        resultContent.replaceChildren();


        // SEND URL TO BACKGROUND.JS

        const response = await chrome.runtime.sendMessage({

            action: "REVORA_ANALYZE",

            product_url: productURL

        });


        if (!response || !response.success) {

            throw new Error(
                response?.error || "Backend analysis failed."
            );

        }


        const data = response.data;


        // VALIDATE BACKEND RESPONSE

        if (
            !data ||
            typeof data.summary !== "object" ||
            data.summary === null ||
            !Array.isArray(data.reviews)
        ) {

            throw new Error(
                "Invalid response received from Flask backend."
            );

        }


        // DISPLAY RESULTS

        displayResults(data);

        showBadge("Completed", "success");

        showStatus(
            `Analysis completed: ${data.summary.evaluated ?? data.reviews.length} reviews evaluated.`,
            "success"
        );


        console.log(
            "REVORA Analysis Results:",
            data
        );


    } catch (error) {

        console.error(
            "REVORA Analysis Error:",
            error
        );

        showBadge("Failed", "error");

        showStatus(
            error.message || "Something went wrong.",
            "error"
        );


        resultContent.replaceChildren();

        const errorMessage = document.createElement("p");

        errorMessage.className = "error-message";

        errorMessage.textContent = error.message;

        resultContent.appendChild(errorMessage);


    } finally {

        isAnalyzing = false;

        analyzeBtn.disabled = false;

        buttonText.textContent = "Analyze reviews";

    }

});


// ==========================================
// TAB CHANGE DETECTION
// ==========================================

// Detect when the user switches browser tabs

chrome.tabs.onActivated.addListener(() => {

    detectProductLink();

});


// Detect when the active tab finishes loading

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {

    if (
        changeInfo.status === "complete" &&
        tab.active
    ) {

        detectProductLink();

    }

});


// Detect when Chrome window regains focus

chrome.windows.onFocusChanged.addListener((windowId) => {

    if (windowId !== chrome.windows.WINDOW_ID_NONE) {

        detectProductLink();

    }

});


// ==========================================
// INITIALIZATION
// ==========================================

async function initializeRevora() {

    await detectProductLink();

    await checkBackend();

    console.log("REVORA Side Panel Initialized.");

}

initializeRevora();
