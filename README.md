# JC Facets Staff Enrollment Survey

A native Streamlit application for collecting JC staff and family facet-enrollment information. Responses are sent to the approved Google Sheet through a Google Apps Script receiver. The spreadsheet URL and receiver endpoint are not shown to staff.

## Project files

- `app.py` — Streamlit application
- `requirements.txt` — Python dependencies
- `.streamlit/config.toml` — visual theme and runtime configuration
- `.streamlit/secrets.example.toml` — example secret configuration
- `google_sheet_receiver.gs` — Google Apps Script receiver

## Run locally

1. Install Python 3.12.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create `.streamlit/secrets.toml`:

   ```toml
   APPS_SCRIPT_URL = "https://script.google.com/macros/s/YOUR_DEPLOYMENT_ID/exec"
   ```

4. Start the application:

   ```bash
   streamlit run app.py
   ```

## Configure Google Sheets

1. Open the target Google Sheet.
2. Select **Extensions → Apps Script**.
3. Paste the contents of `google_sheet_receiver.gs` and save.
4. Select **Deploy → New deployment → Web app**.
5. Use **Execute as: Me** and **Who has access: Anyone**.
6. Deploy and copy the web-app URL ending in `/exec`.

The receiver creates two worksheet tabs automatically:

- `JC Facets Responses` — one row per staff submission
- `Family Members` — one row per enrolled family member

## Deploy on Streamlit Community Cloud

1. Upload this project to a GitHub repository.
2. In Streamlit Community Cloud, select **Create app**.
3. Choose the repository and branch, then set the entrypoint to `app.py`.
4. Open **Advanced settings** and select Python 3.12.
5. Add the secret:

   ```toml
   APPS_SCRIPT_URL = "https://script.google.com/macros/s/YOUR_DEPLOYMENT_ID/exec"
   ```

6. Save and deploy.

Never commit the real Apps Script URL to a public repository.
