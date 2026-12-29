# Data audit — Phase 0

Audit date: 2026-12-29
Workspace checked: `D:\College\Sem 6\Project\Project-AI` (recursive search for
`*.ipynb`, `airports.csv`, `yelp.csv`).

## 1. Result in one line

**None of the owner's four data files or three notebooks are in this workspace.**
No notebook was opened and no dataset statistics were computed. Nothing in
this report is guessed: the descriptions below come from the task brief and
must be confirmed when the owner supplies the files.

## 2. Owner files (PART C1)

| Expected file | What the brief says it contains | Status in workspace | Needed by |
|---|---|---|---|
| `01_Kaggle_noshow_eda_1.ipynb` | Cleaned EDA of Kaggle "Medical Appointment No Shows", about 110,500 rows | **Missing** | Phase 11, no-show model |
| `Airports.ipynb` | EDA/cleaning for the airports data | **Missing** | Phase 7, airports import |
| `Airports_data.ipynb` | Data preparation for airports | **Missing** | Phase 7, airports import |
| `airports.csv` | 6,393 airports; columns `AirportName, IATA, ICAO, TimeZone, City_Name, City_IATA, UTC_Offset_Hours, UTC_Offset_Seconds, Country_CodeA2, Country_CodeA3, Country_Name, GeoPointLat, GeoPointLong` | **Missing** | Phase 7, airports table and autocomplete |
| `Reviews_FAQs.ipynb` | Work on the Yelp review sample | **Missing** | Phase 12, FAQ generation tests |
| `yelp.csv` | 10,000 reviews; columns `business_id, date, review_id, stars, text, type, user_id, cool, useful, funny`. No business names or categories. | **Missing** | Phase 11/12, demo review summary, FAQ and RAG tests |

Consequence: the first action of Phase 7/11/12 data work is to re-run this
audit on the files and replace the "Missing" rows with real findings. The
owner's notebooks must be read before writing any replacement analysis.

## 3. Exact steps for the owner

### 3.1 Put owner files in one known place

Create `data/raw/owner/` and copy the files there unchanged:

```powershell
New-Item -ItemType Directory -Force data\raw\owner
Copy-Item <path-to-your-files>\01_Kaggle_noshow_eda_1.ipynb data\raw\owner\
Copy-Item <path-to-your-files>\Airports.ipynb data\raw\owner\
Copy-Item <path-to-your-files>\Airports_data.ipynb data\raw\owner\
Copy-Item <path-to-your-files>\airports.csv data\raw\owner\
Copy-Item <path-to-your-files>\Reviews_FAQs.ipynb data\raw\owner\
Copy-Item <path-to-your-files>\yelp.csv data\raw\owner\
```

`data/raw/` is git-ignored. Do not commit the data files. Keep the originals
outside the repo as backup. After copying, run:

```powershell
Get-FileHash data\raw\owner\* -Algorithm SHA256
```

Send the SHA-256 values (not the files unless asked) so they can be recorded in
`data/MANIFEST.json`.

### 3.2 If you no longer have a raw dataset

**No-show dataset (if `01_Kaggle_noshow_eda_1.ipynb` needs its CSV):**

1. Sign in to Kaggle and accept the dataset rules at
   <https://www.kaggle.com/datasets/joniarroba/noshowappointments>.
2. Configure Kaggle credentials locally (`~/.kaggle/kaggle.json` or
   `KAGGLE_USERNAME` / `KAGGLE_KEY`). Never commit them.
3. Download with the repeatable script pattern:

   ```powershell
   python -c "import kagglehub; print(kagglehub.dataset_download('joniarroba/noshowappointments'))"
   ```

   The dataset card at the time of this audit lists about 110,527 rows and 14
   columns. That is the raw size; the owner's notebook already cleans it.

**Yelp sample:** the 10,000-row `yelp.csv` with the ten columns above is the
owner's file. Copy it as shown in 3.1. It originated from the Kaggle "Yelp
Business Rating Prediction" / Yelp RecSys 2013 sample used in courses, not from
the full Yelp Open Dataset. If the original file is lost, do **not** substitute
a different Yelp dataset silently: its rows, columns and licence may differ.
Tell me and I will add a vetted download step and update `MANIFEST.json`.

**Airports files:** the notebooks and `airports.csv` are owner files. Copy them
as shown in 3.1. If `airports.csv` is lost, tell me before Phase 7 and I will
find and verify a current public source and record its licence in
`MANIFEST.json`; no source is guessed here.

## 4. Rules that will be applied when the files exist

### 4.1 No-show data (C3)

- Use only features known at booking time: lead days, same-day flag, booking
  hour and weekday, appointment weekday, bookings made earlier, finished
  earlier appointments, earlier no-shows, earlier no-show rate, first visit.
- **Leakage fix:** previous no-shows and finished appointments count only
  appointments whose **appointment date is before** the new appointment's date.
  Counting by booking order leaks future outcomes. Train the same model with
  the leaky and fixed feature and report both.
- Do not use health columns, age, gender or neighbourhood.
- `SMS_received` is not known at booking time. It may only appear in an
  optional second model scored shortly before the visit.
- Split by time: older bookings for train/validation, newest 20% for test.
- Report ROC-AUC, PR-AUC, precision, recall, F1, Brier score, calibration curve
  and decile lift against three baselines: constant rate, lead-time rule and
  logistic regression.
- Report real-data and synthetic-data results separately. Synthetic data is
  always labelled synthetic.

### 4.2 Airports (C4)

- Trim every text field (the brief warns names have trailing spaces).
- Validate IATA: exactly three uppercase letters and unique. Drop and log rows
  without a valid IATA.
- Keep ICAO nullable. Validate timezone with Luxon; log invalid zones.
- Keep the cleaning repeatable in `scripts/data/` and write a data-quality
  report with counts removed for each rule.

### 4.3 Yelp reviews (C5)

- The file is a **development sample**, not reviews of real BookAnything
  businesses. Any seeded use is labelled `source = 'demo_dataset'`, and demo
  businesses are named `Demo: ...`.
- Yelp's licence is for academic/non-commercial use. That restriction will be
  stated in every report that uses the data.
- The file has no business names or categories. Most reviews look like
  restaurant/general-business reviews; they will not be presented as salon or
  clinic reviews.
- FAQ generation: group by `business_id`, choose up to 20 businesses with at
  least 15 reviews each; answers must be grounded in the reviews, cite
  `review_id`s and say "unknown" when evidence is missing. Print 30 generated
  items for a manual check. Maximum **100 LLM calls** unless the owner approves
  more in writing.

## 5. Data we must fetch ourselves (C2, later phases)

No C2 download has been run in Phase 0. Scripts will live in `scripts/data/`,
raw files in `data/raw/`, cleaned derived files in `data/processed/`, and only
`data/MANIFEST.json` is committed.

| Need | Source | Licence / note to verify | Planned phase |
|---|---|---|---|
| Hotel cancellations | Kaggle `jessemostipak/hotel-booking-demand` | Check dataset card before download | 11 |
| Hourly demand | UCI Bike Sharing (`ucimlrepo` id 275) | UCI dataset licence | 11 |
| Fraud practice (stretch) | Kaggle `mlg-ulb/creditcardfraud` | Check dataset card; only if stretch approved | 11+ |
| Agent evaluation sentences | Schema-Guided Dialogue, MultiWOZ 2.2, MASSIVE, FLORES-200 via Hugging Face `datasets` | Each dataset has its own licence; record it | 12 |
| Cities | GeoNames `cities15000.zip` from geonames.org | CC BY 4.0, attribution required | 7 |
| Demo listings | OpenStreetMap Overpass API for London, New York, Bengaluru | ODbL, attribution "© OpenStreetMap contributors"; polite delays and caching | 7 |
| Holidays | Python `holidays` library | Library licence; per-country holiday data | 11 |
| Exchange rates | Frankfurter API | Free/no key; display-only conversion | 7+ |
| Embedding model | `intfloat/multilingual-e5-small` via `sentence-transformers` | Model card licence | 11/12 |
| Demo reviews | Owner's `yelp.csv` sample | Academic/non-commercial; never presented as real BookAnything reviews | 12 |

## 6. Toolchain status for data work (2026-12-29)

- Python 3.13.2 is the only runtime needed for the backend and later data work.
  Data/ML packages are pinned in `requirements-ml.txt` and installed locally:
  pandas 2.2.3, numpy 2.1.3, scikit-learn 1.9.1, xgboost 3.5.0,
  lightgbm 4.7.0, onnx 1.24.0, onnxmltools 1.17.0, skl2onnx 1.21.0,
  onnxruntime 1.32.0, sentence-transformers 6.3.0, kagglehub 1.0.0, datasets
  5.2.0, ucimlrepo 0.0.7, matplotlib 3.10.8, reportlab 4.5.1, holidays 0.111,
  pyarrow 24.0.0, pyyaml 6.0.3.
- PostgreSQL 15.20 local test server. `btree_gist`, `pg_trgm`, `pgcrypto`
  available; `pgvector` **not available** on this local server.
- Kaggle and Hugging Face credentials are not configured; no C2 downloads were
  attempted.

## 7. Status

- **Real data used so far:** none.
- **Synthetic data used so far:** none.
- **Demo data used so far:** none.
- **Not tested:** all data cleaning, imports and ML results, because the input
  files are missing.
