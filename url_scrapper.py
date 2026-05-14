import asyncio
import json
import os
import re

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from urllib.parse import urljoin

from cat_scrapper import get_daraz_categories

CATEGORY_URLS = get_daraz_categories()
# [
#     "https://www.daraz.pk/smartphones/",
#     "https://www.daraz.pk/feature-phones/",
#     "https://www.daraz.pk/tablets/",
#     "https://www.daraz.pk/laptops/",
#     "https://www.daraz.pk/smart-watches/",
#     "https://www.daraz.pk/wireless-earbuds/",
#     "https://www.daraz.pk/bluetooth-headphones-headsets/",
#     "https://www.daraz.pk/power-banks/",
#     "https://www.daraz.pk/televisions/",
#     "https://www.daraz.pk/home-audio-speakers/",
#     "https://www.daraz.pk/dslr-hybrid-cameras/",
#     "https://www.daraz.pk/security-cameras/",
#     "https://www.daraz.pk/gaming-consoles/",
#     "https://www.daraz.pk/video-games/",
#     "https://www.daraz.pk/pc-components/",
#     "https://www.daraz.pk/monitors/",
#     "https://www.daraz.pk/printers-scanners/",
#     "https://www.daraz.pk/external-hard-drives/",
#     "https://www.daraz.pk/mouse/",
#     "https://www.daraz.pk/keyboards/",
#     "https://www.daraz.pk/womens-unstitched-fabric/",
#     "https://www.daraz.pk/womens-kurtas-shalwar-kameez/",
#     "https://www.daraz.pk/womens-tops/",
#     "https://www.daraz.pk/womens-dresses/",
#     "https://www.daraz.pk/womens-shoes-sandals/",
#     "https://www.daraz.pk/womens-sneakers/",
#     "https://www.daraz.pk/womens-bags/",
#     "https://www.daraz.pk/womens-wallets/",
#     "https://www.daraz.pk/womens-jewellery-fashion/",
#     "https://www.daraz.pk/womens-watches-fashion/",
#     "https://www.daraz.pk/womens-lingerie-sleepwear/",
#     "https://www.daraz.pk/womens-eyewear/",
#     "https://www.daraz.pk/womens-scarves-stoles-hijabs/",
#     "https://www.daraz.pk/womens-t-shirts/",
#     "https://www.daraz.pk/mens-t-shirts/",
#     "https://www.daraz.pk/mens-shirts/",
#     "https://www.daraz.pk/mens-pants-trousers/",
#     "https://www.daraz.pk/mens-unstitched-fabric/",
#     "https://www.daraz.pk/mens-shoes-casual/",
#     "https://www.daraz.pk/mens-sneakers/",
#     "https://www.daraz.pk/mens-watches-fashion/",
#     "https://www.daraz.pk/mens-bags/",
#     "https://www.daraz.pk/mens-wallets/",
#     "https://www.daraz.pk/mens-eyewear-fashion/",
#     "https://www.daraz.pk/mens-underwear-innerwear/",
#     "https://www.daraz.pk/mens-belts/",
#     "https://www.daraz.pk/mens-hoodies-sweatshirts/",
#     "https://www.daraz.pk/mens-jackets-coats/",
#     "https://www.daraz.pk/medical-supplies/",
#     "https://www.daraz.pk/blood-pressure-monitors/",
#     "https://www.daraz.pk/thermometers/",
#     "https://www.daraz.pk/first-aid-supplies/",
#     "https://www.daraz.pk/pulse-oximeters/",
#     "https://www.daraz.pk/skin-care/",
#     "https://www.daraz.pk/hair-care-treatment/",
#     "https://www.daraz.pk/makeup-face/",
#     "https://www.daraz.pk/fragrances-men-women/",
#     "https://www.daraz.pk/bath-body/",
#     "https://www.daraz.pk/oral-care/",
#     "https://www.daraz.pk/personal-care-tools/",
#     "https://www.daraz.pk/vitamins-supplements/",
#     "https://www.daraz.pk/sexual-wellness/",
#     "https://www.daraz.pk/refrigerators/",
#     "https://www.daraz.pk/air-conditioners/",
#     "https://www.daraz.pk/washing-machines/",
#     "https://www.daraz.pk/microwaves-ovens/",
#     "https://www.daraz.pk/fans-cooling-heating/",
#     "https://www.daraz.pk/irons-garment-steamers/",
#     "https://www.daraz.pk/water-dispensers-purifiers/",
#     "https://www.daraz.pk/coffee-tea-espresso/",
#     "https://www.daraz.pk/bedding/",
#     "https://www.daraz.pk/bath-towels-mats/",
#     "https://www.daraz.pk/furniture-home-living/",
#     "https://www.daraz.pk/home-decor-lifestyle/",
#     "https://www.daraz.pk/lighting-lamps/",
#     "https://www.daraz.pk/kitchen-dining-cookware/",
#     "https://www.daraz.pk/cleaning-tools-supplies/",
#     "https://www.daraz.pk/stationery-craft/",
#     "https://www.daraz.pk/diapers-wipes/",
#     "https://www.daraz.pk/baby-toddler-food/",
#     "https://www.daraz.pk/baby-gear-strollers/", 
#     "https://www.daraz.pk/toys-games-learning/",
#     "https://www.daraz.pk/remote-control-toys/",
#     "https://www.daraz.pk/dolls-accessories/",
#     "https://www.daraz.pk/kids-fashion-girls/",
#     "https://www.daraz.pk/kids-fashion-boys/",
#     "https://www.daraz.pk/beverages/",
#     "https://www.daraz.pk/breakfast-foods-spreads/",
#     "https://www.daraz.pk/snacks-sweets-biscuits/",
#     "https://www.daraz.pk/cooking-ingredients-condiments/",
#     "https://www.daraz.pk/laundry-cleaning-supplies/",
#     "https://www.daraz.pk/cat-food/",
#     "https://www.daraz.pk/dog-food/",
#     "https://www.daraz.pk/fish-aquariums-supplies/",
#     "https://www.daraz.pk/exercise-fitness-gear/",
#     "https://www.daraz.pk/outdoor-recreation/",
#     "https://www.daraz.pk/team-sports-equipment/",
#     "https://www.daraz.pk/automotive-exterior-accessories/",
#     "https://www.daraz.pk/automotive-interior-accessories/",
#     "https://www.daraz.pk/motorcycle-accessories-parts/",
#     "https://www.daraz.pk/helmets-protective-gear/",
#     "https://www.daraz.pk/car-audio-video/",
# ]


# =========================
# SETTINGS
# =========================

OUTPUT_JSON_FILE = "product_links.json"
OUTPUT_PY_FILE = "product_links.py"

# Match:
# https://www.daraz.pk/products/1-i138600553-s2087906615.html
PRODUCT_LINK_PATTERN = re.compile(
    r"^https?://(?:www\.)?daraz\.pk/products/.+-i\d+-s\d+\.html$"
)


# =========================
# LINK NORMALIZER
# =========================

def normalize_link(href, base_url):

    if not href:
        return None

    href = href.strip()

    # Convert protocol-relative URL
    if href.startswith("//"):
        href = "https:" + href

    # Convert relative URL
    elif href.startswith("/"):
        href = urljoin(base_url, href)

    # Remove query params
    href = href.split("?")[0]

    # Match Daraz product URLs
    if PRODUCT_LINK_PATTERN.match(href):
        return href

    return None


# =========================
# EXTRACT LINKS FROM HTML
# =========================

def extract_product_links(html, base_url):

    soup = BeautifulSoup(html, "html.parser")

    urls = set()

    for a_tag in soup.select('a[href*="/products/"]'):

        href = a_tag.get("href")

        normalized = normalize_link(href, base_url)

        if normalized:
            urls.add(normalized)
            print("FOUND:", normalized)

    return urls


# =========================
# AUTO SCROLL
# =========================

async def auto_scroll(page, max_scrolls=10):

    previous_height = 0

    for _ in range(max_scrolls):

        current_height = await page.evaluate(
            "document.body.scrollHeight"
        )

        if current_height == previous_height:
            break

        previous_height = current_height

        await page.evaluate(
            "window.scrollTo(0, document.body.scrollHeight)"
        )

        await page.wait_for_timeout(2000)


# =========================
# SCRAPE CURRENT PAGE
# =========================

async def scrape_current_page(page):

    await auto_scroll(page)

    html = await page.content()

    return extract_product_links(
        html,
        page.url
    )


# =========================
# COLLECT LINKS
# =========================

async def collect_links_from_category(page, category_url):

    all_links = set()

    print(f"\nOpening: {category_url}")

    try:

        await page.goto(
            category_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_selector(
            'a[href*="/products/"]',
            timeout=30000
        )

        # Scrape first page
        links = await scrape_current_page(page)

        all_links.update(links)

        print(f"Page 1 -> {len(links)} links")

        # Pagination
        for page_num in range(2, 11):

            try:

                next_btn = page.locator(
                    "button.ant-pagination-next, a.ant-pagination-next"
                ).first

                if not await next_btn.is_visible():
                    print("No next button.")
                    break

                if not await next_btn.is_enabled():
                    print("Next button disabled.")
                    break

                previous_url = page.url

                await next_btn.scroll_into_view_if_needed()

                await next_btn.click()

                try:
                    await page.wait_for_url(
                        lambda url: url != previous_url,
                        timeout=15000
                    )
                except:
                    await page.wait_for_timeout(4000)

                await page.wait_for_selector(
                    'a[href*="/products/"]',
                    timeout=30000
                )

                links = await scrape_current_page(page)

                before = len(all_links)

                all_links.update(links)

                added = len(all_links) - before

                print(
                    f"Page {page_num} -> "
                    f"{added} new links"
                )

            except Exception as exc:
                print("Pagination ended:", exc)
                break

    except Exception as exc:
        print("Category failed:", exc)

    print(
        f"\nCollected {len(all_links)} "
        f"links from category."
    )

    return all_links


# =========================
# SAVE FILES
# =========================

def save_links(all_links):

    script_dir = os.path.dirname(
        os.path.abspath(__file__)
    )

    json_path = os.path.join(
        script_dir,
        OUTPUT_JSON_FILE
    )

    py_path = os.path.join(
        script_dir,
        OUTPUT_PY_FILE
    )

    sorted_links = sorted(all_links)

    # Save JSON
    with open(json_path, "w", encoding="utf-8") as f:

        json.dump(
            sorted_links,
            f,
            indent=2,
            ensure_ascii=False
        )

    # Save Python file
    with open(py_path, "w", encoding="utf-8") as f:

        f.write(
            "# Auto-generated Daraz product URLs\n\n"
        )

        f.write("PRODUCT_URLS = [\n")

        for link in sorted_links:
            f.write(f"    {json.dumps(link)},\n")

        f.write("]\n")

    print("\nSaved files:")
    print(json_path)
    print(py_path)


# =========================
# MAIN
# =========================

async def main():

    all_product_links = set()

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled"
            ]
        )

        context = await browser.new_context(
            viewport={
                "width": 1280,
                "height": 900
            },
            user_agent=(
                "Mozilla/5.0 "
                "(Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 "
                "(KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        )

        page = await context.new_page()

        page.set_default_timeout(60000)

        for category_url in CATEGORY_URLS:

            links = await collect_links_from_category(
                page,
                category_url
            )

            all_product_links.update(links)

        await browser.close()

    print(
        f"\nTOTAL UNIQUE LINKS: "
        f"{len(all_product_links)}"
    )

    if not all_product_links:
        print("No product links found.")
        return

    save_links(all_product_links)


# =========================
# RUN
# =========================

if __name__ == "__main__":
    asyncio.run(main())