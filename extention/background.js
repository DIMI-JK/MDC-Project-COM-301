
const API_URL = "https://revora-api-lqr5.onrender.com";

const REQUEST_TIMEOUT = 360000; // Render cold start + Playwright scrape + inference


// Configure side panel

async function configureSidePanel() {

    try {

        await chrome.sidePanel.setPanelBehavior({
            openPanelOnActionClick: true
        });

    } catch (error) {

        console.error("REVORA Side Panel Error:", error);

    }

}


chrome.runtime.onInstalled.addListener(configureSidePanel);

chrome.runtime.onStartup.addListener(configureSidePanel);


// ==========================================
// FLIPKART URL VALIDATION
// ==========================================


function isValidFlipkartURL(url) {

    try {

        const parsed = new URL(url);

        const validHost =
            parsed.hostname === "flipkart.com" ||
            parsed.hostname.endsWith(".flipkart.com");

        const isProductPage =
            parsed.pathname.includes("/p/");

        const isReviewPage =
            parsed.pathname.includes("/product-reviews/");

        return (
            parsed.protocol === "https:" &&
            validHost &&
            (isProductPage || isReviewPage)
        );

    } catch {

        return false;

    }

}



// ==========================================
// BACKEND REQUEST
// ==========================================

async function backendRequest(endpoint, options = {}) {

    const controller = new AbortController();

    const timeout = setTimeout(() => {
        controller.abort();
    }, REQUEST_TIMEOUT);

    try {

        const response = await fetch(
            `${API_URL}${endpoint}`,
            {
                ...options,
                signal: controller.signal
            }
        );

        const responseText = await response.text();

        let data;

        try {

            data = responseText
                ? JSON.parse(responseText)
                : {};

        } catch {

            const preview = responseText.slice(0, 180).replace(/\\s+/g, " ");
            throw new Error(
                `Backend returned non-JSON (HTTP ${response.status}). ` +
                (preview || "Check Render deployment and logs.")
            );

        }

        if (!response.ok) {

            throw new Error(
                data.error ||
                data.message ||
                `Backend error: HTTP ${response.status}`
            );

        }

        return data;

    } catch (error) {

        if (error.name === "AbortError") {

            throw new Error(
                "Analysis timed out. Please try again."
            );

        }

        throw error;

    } finally {

        clearTimeout(timeout);

    }

}


// ==========================================
// MESSAGE HANDLING
// ==========================================

chrome.runtime.onMessage.addListener(
    (message, sender, sendResponse) => {

        // Backend health check

        if (message.action === "REVORA_PING") {

            backendRequest("/health")

                .then(data => {

                    sendResponse({
                    success: data.status === "success" && data.model_available === true,
                    data,
                    error: data.model_available
                        ? null
                        : "REVORA model is not available on the server."
                    });

                })

                .catch(error => {

                    sendResponse({
                        success: false,
                        error: error.message
                    });

                });

            return true;

        }


        // Analyze Flipkart product

        if (message.action === "REVORA_ANALYZE") {

            const productURL = message.product_url;

            if (!productURL || !isValidFlipkartURL(productURL)) {

                sendResponse({

                    success: false,

                    error: "Invalid Flipkart product URL."

                });

                return false;

            }


            backendRequest("/analyze", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    product_url: productURL

                })

            })

            .then(data => {

                sendResponse({

                    success: true,

                    data

                });

            })

            .catch(error => {

                console.error(
                    "REVORA Backend Error:",
                    error
                );

                sendResponse({

                    success: false,

                    error: error.message

                });

            });

            return true;

        }


        return false;

    }
);
