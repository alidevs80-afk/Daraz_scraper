import asyncio
import json
import os
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import re
from product_links import PRODUCT_URLS

# url = "https://www.daraz.pk/products/1-i138600553-s2087906615.html"

# PRODUCT_URLS = PRODUCT_URLS[:10]  # Limit to first 10 for testing

PRODUCT_URLS = PRODUCT_URLS

OUTPUT_FILE = "reviews.jsonl"
STATE_FILE = "scrape_state.json"

# ====== Helper functions ======


def is_english(text):
    return text.isascii()


# ===== Save JSON line by line (FAST) =====
def save_json_line(file, data):
    file.write(json.dumps(data, ensure_ascii=False) + "\n")


def load_existing_reviews(output_file):
    existing = set()
    if not os.path.exists(output_file):
        return existing

    with open(output_file, "r", encoding="utf-8") as f:
        for line in f:
            try:
                item = json.loads(line)
                key = (
                    item.get("product_name", ""),
                    item.get("reviewer", ""),
                    item.get("review_date", ""),
                    item.get("review_text", ""),
                )
                existing.add(key)
            except json.JSONDecodeError:
                continue
    return existing


def load_state(state_file):
    if not os.path.exists(state_file):
        return {"completed_urls": []}

    try:
        with open(state_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"completed_urls": []}


def save_state(state_file, state_data):
    with open(state_file, "w", encoding="utf-8") as f:
        json.dump(state_data, f, ensure_ascii=False, indent=2)


async def scrape_reviews(page, product_url, existing_reviews):
    print(f"Scraping {product_url}...\n")

    reviews = []
    try:
        # it waits until page fully loaded
        await page.goto(product_url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_load_state("networkidle")  # wait until page fully loads

        # Get the rendered HTML
        html = await page.content()
        soup = BeautifulSoup(html, "html.parser")

        # Select product title
        try:
            title_el = soup.find("h1", class_="pdp-mod-product-badge-title")
            product_name = title_el.get_text(strip=True) if title_el else "Not found"
        except:
            product_name = "Not found"

        # Select product price
        try:
            price_el = soup.find("span", class_="pdp-price_type_normal")
            price = price_el.get_text(strip=True) if price_el else "Not found"
        except:
            price = "Not found"

        # Select product deleted price
        try:
            deleted_price_el = soup.find("span", class_="pdp-price_type_deleted")
            deleted_price = (
                deleted_price_el.get_text(strip=True)
                if deleted_price_el
                else "Not deleted"
            )
        except:
            deleted_price = "Not deleted"

        # Select product discount %
        try:
            discount_el = soup.find("span", class_="pdp-product-price__discount")
            discount = (
                discount_el.get_text(strip=True) if discount_el else "No discount"
            )
        except:
            discount = "No discount"

        # === find cat and sub-cat
        try:
            categories_blocks = await page.query_selector_all("div.breadcrumb_list")
            for block in categories_blocks:
                spans = await block.query_selector_all("span")
                categories = [await s.text_content() for s in spans]
                main_category = categories[2] if len(categories) > 2 else ""
                sub_categories = categories[3:-1]  # everything between main and product
        except:
            main_category = "Not found"
            sub_categories = []

        # Select product color
        try:
            product_color_el = soup.find("span", class_="sku-name")
            product_color = (
                product_color_el.get_text(strip=True)
                if product_color_el
                else "Not found"
            )
        except:
            product_color = "Not found"

        # Brand
        try:
            brand_el = soup.find("a", class_="pdp-product-brand__brand-link")
            brand = brand_el.get_text(strip=True) if brand_el else "Not found"
        except:
            brand = "Not found"

        # Sold by
        try:
            sold_by_el = soup.find("a", class_="seller-name__detail-name")
            sold_by = sold_by_el.get_text(strip=True) if sold_by_el else "Not found"
        except:
            sold_by = "Not found"

        # Scroll to rating section
        while not await page.query_selector("span.score-average"):
            await page.evaluate("window.scrollBy(0, 500)")
            await asyncio.sleep(1)

        avg_rating_el = await page.text_content("span.score-average")
        avg_rating = avg_rating_el.strip() if avg_rating_el else "Not found"

        # Rating count
        rating_count_el = await page.text_content("div.count")
        rating_count_el = re.sub(
            r"\D", "", rating_count_el or ""
        )  # separate text Rating from count
        rating_count = rating_count_el.strip() if rating_count_el else "Not found"

        # Collect all rating percentages
        rating_percents = await page.query_selector_all("span.percent")
        stars = [5, 4, 3, 2, 1]
        ratings_breakdown = {}
        for star, rp in zip(stars, rating_percents):
            text = await rp.text_content()
            ratings_breakdown[f"{star}_star"] = text.strip() if text else None

        # ======== Customer Reviews ========
        seen_reviews = set()

        # ---------- Scroll to reviews section ----------
        for _ in range(20):
            reviews_section = await page.query_selector("div.mod-reviews")
            if reviews_section:
                break
            await page.evaluate("window.scrollBy(0, 700)")
            await asyncio.sleep(1)

        if not reviews_section:
            print("Reviews section not found.")
            return False, [], product_url

        page_no = 1

        # ---------- Pagination loop ----------
        while True:
            print(f"Scraping review page {page_no} for {product_url}")

            # Re-fetch review section every page
            reviews_section = await page.query_selector("div.mod-reviews")
            review_blocks = await reviews_section.query_selector_all("div.item")

            # ---------- Extract Reviews ----------
            for block in review_blocks:
                try:
                    # ===== Rating =====
                    rating_value = 0
                    stars = await block.query_selector_all("svg path")
                    for star in stars:
                        style = await star.get_attribute("style") or ""
                        if "rgb(255, 200, 60)" in style or "rgb(255, 193, 7)" in style:
                            rating_value += 1

                    # ===== Reviewer =====
                    reviewer_name = ""
                    spans = await block.query_selector_all("span")
                    if len(spans) >= 2:
                        reviewer_name = (await spans[1].text_content() or "").strip()

                    # ===== Verified =====
                    verified = False
                    if len(spans) >= 3:
                        verified_text = await spans[2].text_content() or ""
                        verified = "verified" in verified_text.lower()

                    # ===== Date =====
                    review_date = ""
                    date_el = await block.query_selector("span.title.right")
                    if date_el:
                        review_date = (await date_el.text_content() or "").strip()

                    # ===== Review Text =====
                    review_text = ""
                    text_el = await block.query_selector("div.content")
                    if text_el:
                        review_text = (await text_el.text_content() or "").strip()

                    # Skip empty reviews
                    if not review_text:
                        continue

                    if not is_english(review_text):
                        continue

                    # Deduplicate
                    review_key = (reviewer_name, review_date, review_text)
                    if review_key in seen_reviews:
                        continue
                    seen_reviews.add(review_key)

                    # Check against existing
                    full_key = (product_name, reviewer_name, review_date, review_text)
                    if full_key in existing_reviews:
                        continue

                    review_data = {
                        "product_name": product_name,
                        "price": price,
                        "deleted_price": deleted_price,
                        "discount": discount,
                        "color": product_color,
                        "brand": brand,
                        "sold_by": sold_by,
                        "average_rating": avg_rating,
                        "rating_count": rating_count,
                        "category": main_category,
                        "sub_categories": list(
                            dict.fromkeys([s.strip() for s in sub_categories])
                        ),
                        "reviewer": reviewer_name,
                        "review_rating": rating_value,
                        "verified": verified,
                        "review_date": review_date,
                        "review_text": review_text,
                    }

                    reviews.append(review_data)

                except Exception as e:
                    print(f"Review extraction error: {e}")

            # ---------- Next Page ----------
            next_btn = await page.query_selector("button.next-pagination-item.next")
            if not next_btn:
                break

            # Store old review for page change detection
            old_review = ""
            old_review_el = await page.query_selector(
                "div.mod-reviews div.item div.content"
            )
            if old_review_el:
                old_review = (await old_review_el.text_content() or "").strip()

            await next_btn.scroll_into_view_if_needed()
            await asyncio.sleep(1)
            await next_btn.click(force=True)

            # Wait until review content changes
            changed = False
            for _ in range(15):
                await asyncio.sleep(1)
                new_review_el = await page.query_selector(
                    "div.mod-reviews div.item div.content"
                )
                if new_review_el:
                    new_review = (await new_review_el.text_content() or "").strip()
                    if new_review != old_review:
                        changed = True
                        break

            if not changed:
                break

            page_no += 1

        print(f"Finished scraping {product_url}")
        return True, reviews, product_url

    except Exception as e:
        print(f"Error scraping {product_url}: {e}")
        return False, [], product_url


# ===== Scrape multiple products =====


async def main():
    existing_reviews = load_existing_reviews(OUTPUT_FILE)
    state = load_state(STATE_FILE)
    completed_urls = set(state.get("completed_urls", []))
    print("Running...\n")

    """ ⇓ chage number of tab if load on machine """
    semaphore = asyncio.Semaphore(6)  # Limit to 3 concurrent scrapes

    async def scrape_with_semaphore(page, url):
        async with semaphore:
            return await scrape_reviews(page, url, existing_reviews)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)  # Set to True to run headless
        context = await browser.new_context(viewport={"width": 1400, "height": 900})

        # Create multiple pages
        pages = [
            await context.new_page() for _ in range(6)
        ]  # Change number of pages if load on machine
        for page in pages:
            page.set_default_timeout(90000)

        pending_urls = [url for url in PRODUCT_URLS if url not in completed_urls]

        if not pending_urls:
            print("All products already scraped.")
            await browser.close()
            return

        print(f"Starting concurrent scrape for {len(pending_urls)} products...")

        # Create tasks for each pending URL, cycling through pages
        tasks = []
        for i, url in enumerate(pending_urls):
            page = pages[i % len(pages)]
            tasks.append(scrape_with_semaphore(page, url))

        # Run all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        successful_urls = []
        all_reviews = []
        for result in results:
            if isinstance(result, Exception):
                print(f"Task failed with exception: {result}")
                continue
            success, reviews, url = result
            if success:
                successful_urls.append(url)
                all_reviews.extend(reviews)
            else:
                print(f"Failed to scrape {url}")

        # Write all reviews to file
        with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
            for review in all_reviews:
                save_json_line(f, review)
            f.flush()

        # Update state
        completed_urls.update(successful_urls)
        save_state(STATE_FILE, {"completed_urls": list(completed_urls)})

        print(
            f"Successfully scraped {len(successful_urls)} products, added {len(all_reviews)} reviews."
        )

        # Cleanup
        for page in pages:
            await page.close()
        await context.close()
        await browser.close()

    print("\nScraping completed ^_^")


# ===== RUN =====

if __name__ == "__main__":

    asyncio.run(main())
