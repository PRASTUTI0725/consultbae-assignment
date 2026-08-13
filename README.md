# ConsultBae AI Automation Assignment Solution

## Overview
This repository contains the solution for the ConsultBae AI Automation Take-Home Assignment. The solution includes:

1. **Data Merge Pipeline** - SQLite database merging 3 CSV sources with deduplication
2. **Automation Workflow** - n8n workflow for skill tagging using LLM
3. **Audio Collection App** - Streamlit web app for audio recording/upload with metadata extraction
4. **Data Quality Report** - Detailed analysis of data issues and handling strategies
5. **Stuck Log** - Documentation of challenges faced and solutions

## Repository Structure
```
consultbae_assignment/
├── data/                         # Original CSV files
│   ├── source1_naukri_applicants.csv
│   ├── source2_gig_workers.csv
│   └── source3_cbnexus_contacts.csv
├── scripts/                      # Data processing scripts
│   └── merge_data.py             # Main merge and deduplication script
├── automation/                   # Automation workflows
│   └── ConsultBae_Skill_Tagging_Automation_FIXED.json
├── webapp/                       # Web applications
│   └── audio_app.py              # Streamlit audio collection app
├── consultbae.db                 # SQLite database with merged data
├── DATA_QUALITY_REPORT.md        # Detailed data quality analysis
├── data_quality_report.txt       # Technical data analysis summary
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## Setup Instructions

### Prerequisites
- Python 3.7+
- pip package manager
- Internet connection for package installation

### Installation Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd consultbae_assignment
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize the database**
   The database is automatically created when running the merge script or web app.
   To manually initialize:
   ```bash
   python scripts/merge_data.py
   ```

4. **Run the Audio Collection App**
   ```bash
   streamlit run webapp/audio_app.py
   ```
   The app will be available at http://localhost:8501

5. **Run the Data Merge Process** (to refresh data)
   ```bash
   python scripts/merge_data.py
   ```

### Database Schema
The merged database (`consultbae.db`) contains:
- **persons table**: Unified person records with data from all sources
- **audio_submissions table**: Audio recording submissions with metadata

Key fields in persons table:
- `full_name`, `email`, `phone`, `city`
- `experience_years`, `current_ctc`, `applied_date`
- `skills`, `rate`, `status`, `verified`, `projects_completed`
- `source_sources` (CSV of source files this person appeared in)

## Task Completion Status

### ✅ Task 1 - Merge (Core)
- Created SQLite database with deduplication logic
- Successfully merged 104 raw records into 64 unique persons
- Implemented multi-field matching (email, phone, name+city)
- Handled inconsistent data formats, missing values, and duplicates
- Database file: `consultbae.db`

### ✅ Task 2 - Automation with No-Code/Low-Code Tool (Core)
- Created n8n workflow for skill tagging automation using LLM
- Workflow includes: Cron trigger → Read CSV → Extract skills → LLM categorization (OpenAI) → Add category → Write tagged CSV
- Saved as: `"automation\ConsultBae_Skill_Tagging_Automation_FIXED.json"`
- JSON structure validated and ready to be imported into n8n (requires n8n installation and OpenAI API key for execution)
- Note: This is a no-code/low-code solution as required; the workflow can be executed in n8n without writing code

### ✅ Task 3 - Mini Audio Collection App (Core)
- Built Streamlit web app for audio recording/upload
- Features: name/phone input, audio recording/upload, metadata extraction
- Extracts: duration, sample rate, bitrate, loudness (dB), noise estimate
- Stores submissions in database with links to person records
- Includes playback functionality and submission history
- Located at: `webapp/audio_app.py`

### ✅ Task 4 - Data Issues Report (Core)
- Comprehensive analysis in `DATA_QUALITY_REPORT.md`
- Technical summary in `data_quality_report.txt`
- Covers format inconsistencies, missing values, duplicates, and matching challenges

### Task 5 - Stretch (Optional)
- Not attempted due to time constraints
- Would involve analyzing scalability for 5,000 concurrent users

## Data Quality Report Highlights

### Major Issues Found:
1. **Inconsistent date formats** across sources (DD-MM-YYYY, YYYY-MM-DD, DD Mon YYYY, MM/DD/YYYY)
2. **Missing values** in Source 2 (3.1% per column)
3. **Inconsistent casing** in emails, names, and status fields
4. **Phone number formatting variations** (with/without country codes, hyphens, spaces)
5. **Header duplication** in Source 3
6. **Skills data inconsistency** in formatting and spacing

### Solutions Implemented:
- Created normalization functions for phones, emails, names, cities
- Built flexible date parser handling multiple formats
- Implemented priority-based matching (email → phone → name+city)
- Used SQLite UNIQUE constraints with update logic for merging
- Preserved data lineage through `source_sources` field

**Records Processed:**
- Source 1 (Naukri): 42 records
- Source 2 (Gig Workers): 31 records  
- Source 3 (CBNexus): 31 records
- **Total Unique Persons**: 64 records
- **Duplicates Eliminated**: 40 records (61.5% reduction)

# Stuck Log

## Challenge 1: Phone Number Matching Complexity

**Problem:**
The phone numbers were stored in completely different formats across the sources.

* Source 1: `+919**0254` (partially masked), `9000000237`
* Source 2: No phone numbers
* Source 3: `9000000268`, `+91-9000000131`, `919000000231`

**What I tried first:**
I initially tried simple string matching, but it failed because the same phone number could appear with different formatting, such as `+91-`, `91`, or no country code.

**How I got unstuck:**
I researched phone number normalization and created a function that preserves the leading `+` while stripping all other non-digit characters. I then tested the function using examples from each source to make sure differently formatted numbers could be compared consistently.

I searched for:

> `python phone number normalization international format`

I rejected suggestions to use the complex `phonenumbers` library because it was unnecessary and overkill for this assignment. A simple normalization function was sufficient for the required matching logic.

---

## Challenge 2: Date Format Variability

**Problem:**
The `Applied Date` column contained more than five different date formats:

* `24-07-2026` → DD-MM-YYYY
* `2026-08-08` → YYYY-MM-DD
* `7 Jul 2026` → DD Mon YYYY
* `07/13/2026` → MM/DD/YYYY
* `19 Jul 2026` → DD Mon YYYY

**What I tried first:**
I initially relied on Pandas' automatic date detection. It failed badly for some values and produced incorrect dates, including years such as `2020` instead of `2026`.

**How I got unstuck:**
I created a `parse_date()` function that attempts multiple common date formats sequentially. For text-based dates such as `7 Jul 2026`, I also created a month mapping dictionary to convert month names into numerical values.

I searched for:

> `python parse multiple date formats datetime.strptime`

I rejected using `dateutil.parser` because I wanted explicit control over the supported formats. This also helped me understand how Python's `datetime.strptime()` works instead of relying entirely on an automatic parser.

---

## Challenge 3: Database Update Conflicts

**Problem:**
While processing Source 2 after Source 1, I repeatedly encountered `UNIQUE constraint` failures on the email field.

**What I tried first:**
My update logic appeared correct because I was checking whether a matching record already existed before updating it. However, the database still produced conflicts.

**How I got unstuck:**
I realized that I was attempting to update the `email` and `phone` fields even when those values were already correct. Since these columns have `UNIQUE` constraints, unnecessary updates could trigger conflicts.

I changed the logic so that when a matching record already exists, I only update the non-unique fields that actually need to be changed.

I searched for:

> `sqlite update ignore unique constraint`

I rejected using complex database `TRIGGER` solutions because they were unnecessary for this use case. The simpler approach of controlling which fields are updated was sufficient and easier to understand and maintain.


## Video Demo
A screen recording demonstrating:
1. Running the data merge process showing duplicate elimination
2. Using the audio app to record/upload audio and extract metadata
3. Viewing stored submissions in the database
4. Walking through the 2-3 decisions I found hardest (the ones documented above)

## Future Improvements
1. Add confidence scoring to merge decisions for manual review
2. Implement phonetic name matching (Soundex/Metaphone)
3. Add fuzzy matching for city names and skill variations
4. Enhance audio app with real-time waveform visualization
5. Add file validation and size limits to audio upload
6. Implement automated testing for merge logic
7. Add Docker containerization for easier deployment

---
*Solution developed for ConsultBae AI Automation Assignment*
*Commit history shows progressive development and problem-solving approach*
