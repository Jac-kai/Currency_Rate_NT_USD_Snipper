# Daily NTD/USD Exchange Rate Crawler

## Overview

Daily NTD/USD Exchange Rate Crawler is a Python-based web crawler designed to collect the daily NTD/USD interbank closing exchange rate from the Central Bank of the Republic of China (Taiwan).

The project crawls exchange-rate data from the Central Bank website, parses the HTML exchange-rate table, converts the collected records into a cleaned pandas DataFrame, and saves the result as a CSV file only when the dataset has changed.

This project can be used for exchange-rate tracking, financial data collection, data analysis, and future machine learning workflows.

---

## Data Source

The exchange-rate data is collected from the Central Bank of the Republic of China (Taiwan).

Source URL:

```text
https://www.cbc.gov.tw/tw/lp-645-1-1-60.html
```

The source page provides the daily NTD/USD interbank closing exchange rate. According to the Central Bank page, the daily exchange rate is generally provided on working days between 16:00 and 17:00.

---

## Features

- Crawl daily NTD/USD exchange-rate data from the Central Bank website.
- Support crawling multiple pages.
- Parse HTML tables using BeautifulSoup.
- Convert crawled records into a pandas DataFrame.
- Clean invalid or missing data.
- Remove duplicated dates.
- Sort records by date in descending order.
- Generate an MD5 hash from the cleaned dataset.
- Save a new CSV file only when the dataset has changed.
- Avoid exporting duplicate CSV files when the data is unchanged.
- Use retry handling for temporary HTTP request failures.
- Add a short delay between requests to reduce website pressure.

---

## Project Structure

```text
project/
│
├── main.py
│
├── README.md
│
├── requirements.txt
│
├── Hash/
│   └── currency_hash.txt
│
└── Currency_Price/
    └── Daily_Currency_NT_USD_YYYY-MM-DD.csv
```

### Folder and File Description

| Path | Description |
|---|---|
| `main.py` | Main crawler script |
| `README.md` | Project documentation |
| `requirements.txt` | Required Python packages |
| `Hash/` | Folder used to store the latest dataset hash |
| `Hash/currency_hash.txt` | Text file used to compare whether the dataset has changed |
| `Currency_Price/` | Folder used to store exported CSV files |
| `Daily_Currency_NT_USD_YYYY-MM-DD.csv` | CSV output file generated when data is new or updated |

---

## Requirements

This project requires Python 3.9 or above.

Recommended Python version:

```text
Python 3.11
```

Required packages:

```text
requests
pandas
beautifulsoup4
lxml
urllib3
```

---

## Installation

### 1. Create a virtual environment

#### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

#### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### 2. Install required packages

```bash
pip install requests pandas beautifulsoup4 lxml urllib3
```

Or install from `requirements.txt`:

```bash
pip install -r requirements.txt
```

Example `requirements.txt`:

```text
requests
pandas
beautifulsoup4
lxml
urllib3
```

---

## Configuration

The main configuration values are defined at the top of the script.

```python
BASE_URL = "https://www.cbc.gov.tw/tw/lp-645-1-{page}-60.html"

MAX_PAGES = 3

REQUEST_TIMEOUT = 20
SLEEP_SECONDS = 0.5

HASH_FILE = "Hash/currency_hash.txt"
OUTPUT_DIR = "Currency_Price"
```

### Configuration Description

| Variable | Description |
|---|---|
| `BASE_URL` | URL template for crawling paginated Central Bank exchange-rate pages |
| `MAX_PAGES` | Number of pages to crawl |
| `REQUEST_TIMEOUT` | Maximum waiting time for each HTTP request |
| `SLEEP_SECONDS` | Delay between page requests |
| `HASH_FILE` | Path used to store the latest dataset hash |
| `OUTPUT_DIR` | Folder used to store exported CSV files |

---

## Usage

Run the script directly:

```bash
python main.py
```

After execution, the script will:

1. Create a reusable HTTP session.
2. Crawl the latest exchange-rate pages from the Central Bank website.
3. Parse the exchange-rate table from each page.
4. Extract the date and NTD/USD exchange rate.
5. Convert the collected data into a pandas DataFrame.
6. Clean invalid or missing values.
7. Remove duplicated dates.
8. Sort records by date.
9. Generate a hash from the cleaned dataset.
10. Save a CSV file only when the data has changed.

---

## Output

When the data is new or updated, the crawler saves a CSV file to:

```text
Currency_Price/Daily_Currency_NT_USD_YYYY-MM-DD.csv
```

Example output filename:

```text
Currency_Price/Daily_Currency_NT_USD_2026-05-07.csv
```

The CSV file contains the following columns:

| Column | Description |
|---|---|
| `Date` | Exchange-rate date |
| `NTD/USD` | NTD/USD interbank closing exchange rate |

Example CSV content:

```csv
Date,NTD/USD
2026-05-07,30.123
2026-05-06,30.098
2026-05-05,30.115
```

---

## Main Workflow

```text
Create HTTP session
        ↓
Fetch exchange-rate page
        ↓
Parse exchange-rate table
        ↓
Extract date and exchange-rate records
        ↓
Combine records from multiple pages
        ↓
Convert records into pandas DataFrame
        ↓
Clean invalid or missing values
        ↓
Remove duplicated dates
        ↓
Sort records by date
        ↓
Generate dataset hash
        ↓
Compare with previous hash
        ↓
Save CSV only if data has changed
```

---

## Data Update Detection

This project uses an MD5 hash to determine whether the crawled dataset has changed.

The update-checking process is:

1. Copy the cleaned DataFrame.
2. Convert the `Date` column into a fixed `YYYY-MM-DD` string format.
3. Format the `NTD/USD` column to six decimal places.
4. Convert the DataFrame into a CSV string.
5. Generate an MD5 hash from the CSV string.
6. Compare the new hash with the previously saved hash.
7. Save a new CSV file only when the hash is different.

This mechanism prevents repeated saving of identical datasets.

---

## Function Description

### `create_session()`

Creates and configures a reusable `requests.Session` object with retry behavior.

This function attaches an `HTTPAdapter` with a retry strategy to the session. The retry strategy helps the crawler automatically retry temporary HTTP failures.

Retry conditions include:

| Status Code | Meaning |
|---|---|
| `429` | Too Many Requests |
| `500` | Internal Server Error |
| `502` | Bad Gateway |
| `503` | Service Unavailable |
| `504` | Gateway Timeout |

The retry behavior is applied to both `http://` and `https://` requests.

---

### `fetch_page(session, page)`

Fetches one exchange-rate page from the Central Bank website.

This function:

1. Builds the target URL by inserting the page number into `BASE_URL`.
2. Sends a GET request using the configured session.
3. Applies request headers and timeout settings.
4. Checks whether the HTTP response status is successful.
5. Converts the returned HTML into a BeautifulSoup object.

If the HTTP response indicates an error, `response.raise_for_status()` raises an exception.

---

### `parse_rate_table(soup)`

Parses the NTD/USD exchange-rate table from a BeautifulSoup HTML document.

This function:

1. Searches for the table with class `rwd-table`.
2. Skips the first table row because it is usually the header row.
3. Extracts table data cells from each row.
4. Checks whether the row contains at least two columns.
5. Extracts the date from the first column.
6. Extracts the exchange rate from the second column.
7. Returns a list of `(date, rate)` tuples.

Rows with fewer than two columns are skipped to avoid index errors when accessing `cols[0]` and `cols[1]`.

Example returned data:

```python
[
    ("2026-05-07", "30.123"),
    ("2026-05-06", "30.098")
]
```

---

### `crawl_exchange_rates(max_pages)`

Controls the main crawling and cleaning process.

This function:

1. Creates a reusable HTTP session.
2. Crawls multiple exchange-rate pages.
3. Parses table data from each page.
4. Combines all page-level records.
5. Converts the collected records into a pandas DataFrame.
6. Converts the `Date` column into datetime format.
7. Converts the `NTD/USD` column into numeric values.
8. Removes invalid or missing data.
9. Removes duplicated dates.
10. Sorts the data by date in descending order.
11. Resets the DataFrame index.

If no exchange-rate data is collected, the function raises a `ValueError`.

---

### `generate_dataframe_hash(df)`

Generates a stable MD5 hash from the cleaned exchange-rate DataFrame.

This function is used to create a fingerprint of the dataset.

Before generating the hash, it:

1. Copies the original DataFrame.
2. Converts the `Date` column to `YYYY-MM-DD` format.
3. Formats the `NTD/USD` values to six decimal places.
4. Converts the DataFrame into a CSV string.
5. Generates an MD5 hash from the CSV string.

The original DataFrame is not modified.

---

### `save_if_updated(df, hash_file)`

Saves the exchange-rate DataFrame as a CSV file only when the data has changed.

This function:

1. Creates the hash folder if it does not exist.
2. Creates the output folder if it does not exist.
3. Generates a new hash from the current DataFrame.
4. Checks whether the previous hash file exists.
5. Saves the CSV and hash if this is the first run.
6. Compares the new hash with the old hash.
7. Skips saving if the data is unchanged.
8. Saves a new CSV file and updates the hash if the data has changed.

The CSV file is saved with `utf-8-sig` encoding for better compatibility with Microsoft Excel on Windows.

---

### `main()`

Executes the full crawler workflow.

This function:

1. Calls `crawl_exchange_rates()` to collect and clean the exchange-rate data.
2. Displays the covered date range.
3. Prints the latest ten records.
4. Calls `save_if_updated()` to save the CSV file only when needed.

---

## Error Handling

The crawler includes basic error handling for HTTP request failures.

If a page request fails, the script prints the error message and continues crawling the next page.

If all requested pages fail or no valid data is collected, the script raises a `ValueError`.

This design prevents a single failed page from stopping the entire crawling process.

---

## Important Notes

- `MAX_PAGES` controls how many pages are crawled.
- The script does not crawl all historical pages by default.
- If the website structure changes, the parsing logic may need to be updated.
- The output CSV is encoded with `utf-8-sig` for better Excel compatibility on Windows.
- The crawler includes a delay between requests to reduce unnecessary pressure on the source website.
- The hash file is used only for update detection and does not store the actual dataset.

---

## Possible Future Improvements

- Add command-line arguments for custom page count.
- Add logging instead of using `print()`.
- Save data into SQLite or MySQL.
- Add scheduled execution using Windows Task Scheduler or cron.
- Add automatic full historical crawling.
- Add exchange-rate trend visualization.
- Add unit tests for parsing and hashing functions.
- Add support for other currency pairs.
- Add automatic data validation.
- Add export formats such as JSON or Excel.

---

## License

This project is for educational and research purposes.

Please follow the data source website's terms of use and avoid sending excessive requests to the website.

---

## Author

Developed as a Python web crawling and financial data collection project.