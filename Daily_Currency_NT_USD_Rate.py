"""
Daily NTD/USD Closing Exchange Rate Crawler
==========================================

This script crawls the daily NTD/USD interbank closing exchange rate from
the Central Bank of the Republic of China (Taiwan).

Data source:
    Central Bank of the Republic of China (Taiwan)
    NTD/USD interbank closing exchange rate

Source URL:
    https://www.cbc.gov.tw/tw/lp-645-1-1-60.html

Update note:
    The Central Bank page states that the daily interbank closing exchange
    rate is provided on working days between 16:00 and 17:00.

Main workflow:
    1. Crawl one or more pages from the Central Bank website.
    2. Parse the exchange-rate table with BeautifulSoup.
    3. Convert the result into a pandas DataFrame.
    4. Remove duplicated dates.
    5. Sort records by date.
    6. Generate a hash from the dataset.
    7. Save a new CSV only when the data has changed.

Output:
    Currency_Price/Daily_Currency_NT_USD_YYYY-MM-DD.csv

Notes:
    - MAX_PAGES controls how many pages to crawl.
    - The website may contain more pages than MAX_PAGES.
    - This script does not crawl all historical pages by default.
"""
# ----------------------------------------------------------------------------------------------------
# Standard library imports
import os
import time
import hashlib
from typing import List, Tuple

# Third-party imports
import requests
import pandas as pd
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
# ----------------------------------------------------------------------------------------------------
# Configuration

BASE_URL = "https://www.cbc.gov.tw/tw/lp-645-1-{page}-60.html"

# Crawl the latest 3 pages only.
# This is not the total number of pages on the website.
MAX_PAGES = 3

REQUEST_TIMEOUT = 20
SLEEP_SECONDS = 0.5

HASH_FILE = "Hash/currency_hash.txt"
OUTPUT_DIR = "Currency_Rate_NT_USD_Snipper/Currency_Price"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/147.0.0.0 Safari/537.36"
    )
}


# ----------------------------------------------------------------------------------------------------
def create_session() -> requests.Session:
    """
    Create and configure a reusable HTTP session with retry behavior.

    This function creates a `requests.Session` object and attaches an
    `HTTPAdapter` with a retry strategy. The retry strategy helps the crawler
    automatically retry temporary HTTP failures, such as rate limiting or
    server-side errors.

    Retry conditions include:
        - 429: Too Many Requests
        - 500: Internal Server Error
        - 502: Bad Gateway
        - 503: Service Unavailable
        - 504: Gateway Timeout

    The retry behavior is applied to both HTTP and HTTPS requests.

    Returns
    -------
    requests.Session
        A configured session object that can be reused for multiple requests.
    """
    session = requests.Session()

    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    return session


# ----------------------------------------------------------------------------------------------------
def fetch_page(session: requests.Session, page: int) -> BeautifulSoup:
    """
    Fetch one exchange-rate page from the Central Bank website and parse it.

    This function builds the target URL by inserting the page number into
    `BASE_URL`, sends a GET request using the provided session, checks whether
    the response status is successful, and converts the returned HTML content
    into a BeautifulSoup object.

    Parameters
    ----------
    session : requests.Session
        A configured HTTP session used to send the GET request.

    page : int
        The page number to fetch from the Central Bank website.

    Returns
    -------
    BeautifulSoup
        A parsed HTML document that can be searched using BeautifulSoup methods.

    Raises
    ------
    requests.HTTPError
        Raised when the HTTP response status indicates an error, such as 404,
        500, or another unsuccessful status code.

    requests.RequestException
        May be raised for request-related errors, such as connection failure,
        timeout, or retry exhaustion.
    """
    url = BASE_URL.format(page=page)

    print(f"📡 Fetching Page {page}: {url}")

    response = session.get(
        url,
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT
    )
    response.raise_for_status()

    print(f"✅ Page {page} Connected")

    return BeautifulSoup(response.text, "lxml")


# ----------------------------------------------------------------------------------------------------
def parse_rate_table(soup: BeautifulSoup) -> List[Tuple[str, str]]:
    """
    Parse the NTD/USD exchange-rate table from a BeautifulSoup HTML document.

    This function searches for the exchange-rate table with class
    `rwd-table`, extracts each data row, and collects the date and exchange
    rate from the first two table columns.

    The first table row is skipped because it is usually the table header.
    Each remaining row is checked before extraction. If a row does not contain
    at least two `<td>` columns, it is skipped to avoid an index error when
    accessing `cols[0]` and `cols[1]`.

    Parameters
    ----------
    soup : BeautifulSoup
        The parsed HTML document returned from `fetch_page()`.

    Returns
    -------
    List[Tuple[str, str]]
        A list of tuples containing the extracted date and exchange rate.

        Example
        -------
        [
            ("2026-05-07", "30.123"),
            ("2026-05-06", "30.098")
        ]

    Notes
    -----
    If the expected table is not found, this function returns an empty list
    instead of raising an error. This allows the crawler to continue processing
    other pages.
    """
    table = soup.find("table", class_="rwd-table")

    if table is None:
        print("⚠️ Table not found on this page.")
        return []

    rows = table.find_all("tr")[1:]

    page_data = []

    for row in rows:
        cols = row.find_all("td")

        if len(cols) < 2:
            continue

        date_span = cols[0].find("span")
        rate_span = cols[1].find("span")

        if date_span is None or rate_span is None:
            continue

        date = date_span.get_text(strip=True)
        rate = rate_span.get_text(strip=True)

        page_data.append((date, rate))

    return page_data


# ----------------------------------------------------------------------------------------------------
def crawl_exchange_rates(max_pages: int = MAX_PAGES) -> pd.DataFrame:
    """
    Crawl NTD/USD exchange-rate data from multiple Central Bank pages.

    This function controls the main crawling process. It creates a reusable
    HTTP session, fetches each target page, parses the exchange-rate table,
    collects all page-level results, and converts the collected data into a
    cleaned pandas DataFrame.

    The cleaning process includes:
        1. Converting the Date column to pandas datetime format.
        2. Converting the NTD/USD column to numeric values.
        3. Removing rows with invalid or missing Date or NTD/USD values.
        4. Removing duplicated dates.
        5. Sorting records by Date in descending order.
        6. Resetting the DataFrame index.

    Parameters
    ----------
    max_pages : int, optional
        The number of pages to crawl. By default, it uses the global
        `MAX_PAGES` setting.

    Returns
    -------
    pd.DataFrame
        A cleaned DataFrame containing two columns:
            - Date
            - NTD/USD

    Raises
    ------
    ValueError
        Raised when no exchange-rate data is collected from all requested pages.

    Notes
    -----
    If a specific page request fails, the error is printed and the crawler
    continues to the next page instead of stopping the entire program.
    """
    print(f"🕸️ Crawling Data Section\n{'*' * 50}")

    session = create_session()
    all_data = []

    for page in range(1, max_pages + 1):
        try:
            soup = fetch_page(session, page)

            if page == 1:
                title_tag = soup.find("h2", class_="title")
                if title_tag:
                    title = title_tag.get_text(strip=True)
                    print(f"Target Title: {title}\n{'=' * 50}")

            page_data = parse_rate_table(soup)
            all_data.extend(page_data)

            print(f"📦 Page {page} records: {len(page_data)}\n{'=' * 50}")

            time.sleep(SLEEP_SECONDS)

        except requests.RequestException as error:
            print(f"⚠️ Page {page} request failed: {error}")
            continue

    if not all_data:
        raise ValueError("No exchange-rate data was collected.")

    df = pd.DataFrame(all_data, columns=["Date", "NTD/USD"])

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["NTD/USD"] = pd.to_numeric(df["NTD/USD"], errors="coerce")

    df = df.dropna(subset=["Date", "NTD/USD"])
    df = df.drop_duplicates(subset=["Date"], keep="first")
    df = df.sort_values("Date", ascending=False).reset_index(drop=True)

    return df


# ----------------------------------------------------------------------------------------------------
def generate_dataframe_hash(df: pd.DataFrame) -> str:
    """
    Generate a stable MD5 hash from the exchange-rate DataFrame.

    This function creates a copy of the input DataFrame, converts the Date
    column to a fixed string format, formats the NTD/USD values to six decimal
    places, converts the result to a CSV string, and generates an MD5 hash
    from that string.

    The hash is used as a data fingerprint. If the DataFrame content changes,
    the generated hash will also change. This allows the program to determine
    whether the latest crawled data is different from the previously saved data.

    Parameters
    ----------
    df : pd.DataFrame
        The cleaned exchange-rate DataFrame.

    Returns
    -------
    str
        A 32-character MD5 hash string representing the DataFrame content.

    Notes
    -----
    The original DataFrame is not modified because this function works on
    a copied DataFrame.
    """
    hash_df = df.copy()
    hash_df["Date"] = hash_df["Date"].dt.strftime("%Y-%m-%d")
    hash_df["NTD/USD"] = hash_df["NTD/USD"].map(lambda x: f"{x:.6f}")

    hash_input = hash_df.to_csv(index=False)
    return hashlib.md5(hash_input.encode("utf-8")).hexdigest()


# ----------------------------------------------------------------------------------------------------
def save_if_updated(df: pd.DataFrame, hash_file: str = HASH_FILE) -> None:
    """
    Save the exchange-rate DataFrame as a CSV file only when the data changes.

    This function generates a new hash from the current DataFrame and compares
    it with the previously saved hash. If no previous hash file exists, the
    function treats the current run as the first run and saves both the CSV file
    and the hash file.

    If a previous hash exists:
        - When the new hash is the same as the old hash, no CSV file is saved.
        - When the new hash is different from the old hash, a new CSV file is
          saved and the hash file is updated.

    Parameters
    ----------
    df : pd.DataFrame
        The cleaned exchange-rate DataFrame to save.

    hash_file : str, optional
        The path of the text file used to store the previous dataset hash.
        By default, it uses the global `HASH_FILE` setting.

    Returns
    -------
    None

    Output
    ------
    When data is new or updated, the function writes:
        - A CSV file to `OUTPUT_DIR`
        - A hash text file to `hash_file`

    Notes
    -----
    The CSV filename includes today's date, using the format:

        Daily_Currency_NT_USD_YYYY-MM-DD.csv

    The CSV is saved with `utf-8-sig` encoding to improve compatibility with
    Microsoft Excel on Windows.
    """
    print(f"🔐 Hash Checking...\n{'*' * 50}")

    os.makedirs(os.path.dirname(hash_file), exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    new_hash = generate_dataframe_hash(df)

    today_str = pd.Timestamp.today().strftime("%Y-%m-%d")
    csv_file = os.path.join(
        OUTPUT_DIR,
        f"Daily_Currency_NT_USD_{today_str}.csv"
    )

    if not os.path.exists(hash_file):
        print("🆕 First run — saving data and hash.")

        df.to_csv(csv_file, index=False, encoding="utf-8-sig")

        with open(hash_file, "w", encoding="utf-8") as file:
            file.write(new_hash)

        print(f"💾 CSV Saved: {csv_file}")
        print(f"🔑 Hash Saved: {hash_file}")
        return

    with open(hash_file, "r", encoding="utf-8") as file:
        old_hash = file.read().strip()

    if new_hash == old_hash:
        print("✔️ Data NOT updated — no need to save CSV.")
    else:
        print("🔄 Data UPDATED — saving new CSV and hash.")

        df.to_csv(csv_file, index=False, encoding="utf-8-sig")

        with open(hash_file, "w", encoding="utf-8") as file:
            file.write(new_hash)

        print(f"👣 Updated CSV path: {csv_file}")
        print(f"🔑 Hash Updated: {hash_file}")


# ----------------------------------------------------------------------------------------------------
def main() -> None:
    """
    Execute the full NTD/USD exchange-rate crawling workflow.

    This function acts as the main entry point of the script. It crawls the
    exchange-rate data, displays a short preview of the cleaned DataFrame,
    prints the covered date range, and saves the result only when the data
    has changed.

    Workflow
    --------
    1. Crawl exchange-rate data from the Central Bank website.
    2. Convert and clean the collected data into a pandas DataFrame.
    3. Display the earliest and latest date range in the crawled data.
    4. Print the first ten rows of the DataFrame.
    5. Save the DataFrame as a CSV file only if the data has changed.

    Returns
    -------
    None
    """
    df = crawl_exchange_rates(max_pages=MAX_PAGES)

    print(f"📦 Integrate In DataFrame & CSV Formats\n{'*' * 50}")

    start_date = df["Date"].min().strftime("%Y/%m")
    end_date = df["Date"].max().strftime("%Y/%m")

    print(f"Crawling data ({start_date} ~ {end_date}):")
    print(df.head(10))
    print("=" * 50)

    save_if_updated(df)


# ----------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    main()

# ----------------------------------------------------------------------------------------------------