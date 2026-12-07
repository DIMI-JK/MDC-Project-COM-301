import asyncio
import csv
import re
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import async_playwright

OUTPUT_FILE = Path(__file__).resolve().parent / "flipkart_reviews.csv"
MAX_SCROLLS = 35
SCROLL_DELAY_MS = 650


def Url(product_url):
    """Convert a standard Flipkart product URL into its reviews page URL."""
    product_url = str(product_url or "").strip()
    if "/p/" in product_url and "/product-reviews/" not in product_url:
        product_url = product_url.replace("/p/", "/product-reviews/", 1)
    return product_url


def _clean(value):
    if value is None:
        return ""
    if isinstance(value, dict):
        # Flipkart sometimes represents locations as nested objects.
        return ", ".join(str(v) for v in value.values() if v)
    return re.sub(r"\\s+", " ", str(value)).strip()


async def scrape_reviews(url):
    reviews = {}
    response_tasks = set()

    def add_record(record):
        text = _clean(record.get("text"))
        title = _clean(record.get("title"))
        if not text and not title:
            return

        normalized = {
            "review_id": _clean(record.get("review_id") or record.get("id")),
            "name": _clean(record.get("name") or record.get("author")),
            "date": _clean(record.get("date") or record.get("created")),
            "location": _clean(record.get("location")),
            "rating": _clean(record.get("rating")),
            "title": title,
            "text": text,
        }
        key = normalized["review_id"] or (
            normalized["name"], normalized["date"], normalized["rating"],
            normalized["title"], normalized["text"]
        )
        reviews[key] = normalized

    def find_reviews(obj):
        if isinstance(obj, dict):
            if obj.get("type") == "ProductReviewValue":
                add_record({
                    "review_id": obj.get("id"),
                    "name": obj.get("author"),
                    "date": obj.get("created"),
                    "location": obj.get("location"),
                    "rating": obj.get("rating"),
                    "title": obj.get("title"),
                    "text": obj.get("text"),
                })
            # Some Flipkart response versions use a review-shaped object
            # without ProductReviewValue; support these only when text exists.
            elif any(k in obj for k in ("reviewText", "review_text")):
                add_record({
                    "review_id": obj.get("id") or obj.get("reviewId"),
                    "name": obj.get("author") or obj.get("userName"),
                    "date": obj.get("created") or obj.get("date"),
                    "location": obj.get("location"),
                    "rating": obj.get("rating"),
                    "title": obj.get("title") or obj.get("summary"),
                    "text": obj.get("reviewText") or obj.get("review_text"),
                })
            for value in obj.values():
                find_reviews(value)
        elif isinstance(obj, list):
            for value in obj:
                find_reviews(value)

    async def process_response(response):
        try:
            if "json" not in (response.headers.get("content-type", "").lower()):
                return
            data = await response.json()
            find_reviews(data)
        except Exception:
            # Ignore unrelated or malformed responses; DOM extraction is fallback.
            pass

    async def extract_dom(page):
        # Current and older Flipkart review-card/text selectors.
        text_nodes = page.locator(".ZmyHeo, .t-ZTKy, [class*='reviewText']")
        count = min(await text_nodes.count(), 500)
        for i in range(count):
            try:
                text = _clean(await text_nodes.nth(i).inner_text(timeout=1500))
                if not text:
                    continue
                card = text_nodes.nth(i).locator("xpath=ancestor::div[.//*[contains(@class,'XQDdHH') or contains(@class,'_3LWZlK')]][1]").first
                title = ""
                rating = ""
                name = ""
                date = ""
                try:
                    title = _clean(await card.locator("._2-N8zT, .z9E0IG, [class*='reviewTitle']").first.inner_text(timeout=700))
                except Exception:
                    pass
                try:
                    rating = _clean(await card.locator(".XQDdHH, ._3LWZlK, [class*='rating']").first.inner_text(timeout=700))
                except Exception:
                    pass
                try:
                    name = _clean(await card.locator("._2V5EHH, ._2sc7Z4, [class*='userName']").first.inner_text(timeout=700))
                except Exception:
                    pass
                try:
                    date = _clean(await card.locator("._2sc7Z4, [class*='reviewDate']").last.inner_text(timeout=700))
                except Exception:
                    pass
                add_record({"name": name, "date": date, "rating": rating,
                            "title": title, "text": text})
            except Exception:
                continue

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page(
                viewport={"width": 1365, "height": 900},
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/131.0.0.0 Safari/537.36")
            )

            def on_response(response):
                # Don't depend on one exact query-string format; Flipkart's
                # review API URL varies between releases.
                if any(token in response.url.lower() for token in
                       ("fetch", "review", "productreview")):
                    task = asyncio.create_task(process_response(response))
                    response_tasks.add(task)
                    task.add_done_callback(response_tasks.discard)

            page.on("response", on_response)
            print("Opening Flipkart review page:", url)
            await page.goto(url, wait_until="domcontentloaded", timeout=90000)
            await page.wait_for_timeout(3500)
            print("Page title:", await page.title())

            unchanged = 0
            previous_height = -1
            previous_count = -1

            for step in range(1, MAX_SCROLLS + 1):
                await page.mouse.wheel(0, 700)
                await page.wait_for_timeout(SCROLL_DELAY_MS)
                if response_tasks:
                    await asyncio.gather(*list(response_tasks), return_exceptions=True)
                await extract_dom(page)

                height = await page.evaluate("document.documentElement.scrollHeight")
                if height == previous_height and len(reviews) == previous_count:
                    unchanged += 1
                else:
                    unchanged = 0
                previous_height, previous_count = height, len(reviews)
                print(f"Scroll {step}/{MAX_SCROLLS}: {len(reviews)} reviews")
                if unchanged >= 6:
                    break

            if response_tasks:
                await asyncio.gather(*list(response_tasks), return_exceptions=True)
            await extract_dom(page)
        finally:
            await browser.close()

    review_list = list(reviews.values())
    fields = ["review_id", "name", "date", "location", "rating", "title", "text"]
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(review_list)

    print(f"Extracted {len(review_list)} unique reviews.")
    print(f"Saved to {OUTPUT_FILE}")
    return review_list


if __name__ == "__main__":
    product_url = input("Enter Product URL: ").strip()
    if product_url:
        result = asyncio.run(scrape_reviews(Url(product_url)))
        print("Total reviews:", len(result))
    else:
        print("No URL entered.")
