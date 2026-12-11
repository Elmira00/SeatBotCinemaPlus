import logging
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

URL = "https://cinemastercard.az/az/films/dune-ucuncu-hiss/"
TARGET_DATE = "17.12.2026"
SESSION_ID = "141550"  #Deniz Mall, Zal 1, 20:10
SEATS = [(5, 10), (5, 11)]  #(row, place)

# Test order details
TEST_EMAIL = "test@example.com"
TEST_MOB_CODE = "50"     
TEST_MOB_NUM = "1234567" 
TEST_CARD_BIN = "416973" 

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        page = context.new_page()

        try:
            logging.info("Opening %s", URL)
            page.goto(URL, wait_until="domcontentloaded", timeout=30000)

            session_btn = page.locator(f'div.zone_input[data-session="{SESSION_ID}"]')
            if not session_btn.is_visible():
                page.locator("select.home_date_sessions").select_option(TARGET_DATE)
                session_btn.wait_for(state="visible", timeout=10000)

            session_btn.click()
            page.locator("ul.hall span.newpremplace").first.wait_for(
                state="visible", timeout=15000
            )

            selected_count = 0
            for row, place in SEATS:
                seat = page.locator(
                    f'ul.hall span.newpremplace[data-row="{row}"][data-place="{place}"]'
                )
                seat.wait_for(state="visible", timeout=5000)

                if seat.get_attribute("data-busy") == "true":
                    logging.warning("Row %d Seat %d is already busy, skipping.", row, place)
                    continue

                seat.click()
                logging.info("Clicked Row %d Seat %d.", row, place)
                selected_count += 1

            if selected_count == 0:
                logging.info("No target seats available. Exiting.")
                return

            confirm_btn = page.locator(".submit_ticket.active a")
            confirm_btn.wait_for(state="visible", timeout=5000)
            confirm_btn.click()

            order_popup = page.locator(".order_pop_up")
            order_popup.locator("#order_email").wait_for(state="visible", timeout=10000)

            order_popup.locator("#order_email").fill(TEST_EMAIL)
            order_popup.locator("#mob_code").select_option(TEST_MOB_CODE)
            order_popup.locator("#mob_num").fill(TEST_MOB_NUM)
            order_popup.locator('select[name="payment_method"]').select_option("card")

            card_bin_input = order_popup.locator("#op_card_pan_mc")
            if card_bin_input.is_visible():
                card_bin_input.fill(TEST_CARD_BIN)

            order_popup.locator('.rules input[type="checkbox"]').check()

            logging.info("Submitting order form...")
            order_popup.locator('input[type="submit"]').click()

            page.wait_for_load_state("networkidle", timeout=15000)
            logging.info("Done. Final URL: %s", page.url)

        except PlaywrightTimeout as e:
            logging.error("Timeout during execution: %s", e)
        finally:
            browser.close()


if __name__ == "__main__":
    run()