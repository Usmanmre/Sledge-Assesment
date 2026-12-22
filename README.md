# Sledge Change Order Extraction

An AI-powered pipeline for extracting structured data from construction change order documents using an LLM, followed by deterministic validation.

## Overview

The pipeline processes PDF and text-based documents and extracts change order information into structured JSON.

It combines LLM-based extraction with rule-based validation to improve reliability and identify documents requiring human review.

## Pipeline

1. **Ingestion:** Extract text from input documents.
2. **Extraction:** Use an LLM to extract structured fields.
3. **Validation:** Verify extracted values against source evidence and business rules.
4. **Output:** Return structured JSON with confidence scores and review flags.

## Extracted Fields

| Field | Description |
|---|---|
| project_name | Name of the construction project |
| contract_number | Associated contract identifier |
| change_order_number | Change order identifier |
| date | Change order date |
| requested_by | Person or organization requesting the change |
| description | Description of the requested change |
| amount | Financial impact of the change order |
| schedule_impact_days | Impact on the project schedule in days |
| approval_status | Current approval status |

Each field includes:

- `value`: Extracted value.
- `confidence`: Model-generated confidence score between 0 and 1.

Missing information is represented as `null` rather than inferred.

## Validation

The validation layer checks:

- Whether extracted values appear in the source document.
- Whether supporting evidence exists on the specified page.
- Whether financial amounts have the correct sign.
- Whether prior and revised totals reconcile with the extracted change amount.
- Whether dates and other field values are consistent with source evidence.
- Whether missing or low-confidence fields require review.

Financial reconciliation is performed when sufficient financial information is available.

Validation failures are preserved in the output and flagged for human review rather than silently corrected.

## Project Structure

```text
.
Sledge-Assignment/
├── extractor/
│   ├── __init__.py
│   ├── cli.py
│   ├── evaluate.py
│   ├── ingest.py
│   ├── llm.py
│   ├── schemas.py
│   └── validation.py
├── outputs/
│   ├── test_results/
│   ├── CO-01.json
│   ├── CO-02.json
│   ├── CO-03.json
│   ├── CO-04.json
│   ├── CO-05.json
│   └── CO-06.json
├── tests/
│   ├── conftest.py
│   ├── test_ingest.py
│   └── test_validation.py
├── .env
├── .env.example
├── .gitignore
├── Makefile
├── README.md
└── requirements.txt
```

## Requirements

- Python 3.11+
- An OpenAI-compatible LLM API

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Usmanmre/Sledge-Assignment.git
cd Sledge-Assignment
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Linux/macOS**

```bash
source .venv/bin/activate
```

**Windows**

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Set the following variables:

```bash
export LLM_API_KEY="your-api-key"
export LLM_BASE_URL="https://api.openai.com/v1"
export LLM_MODEL="your-model-name"
```

For Windows PowerShell:

```powershell
$env:LLM_API_KEY="your-api-key"
$env:LLM_BASE_URL="https://api.openai.com/v1"
$env:LLM_MODEL="your-model-name"
```

The base URL and model can be changed to support other OpenAI-compatible providers.

## Usage

### Process a single document

```bash
python -m extractor.cli path/to/change_order.pdf
```

### Process a directory

```bash
python -m extractor.cli path/to/documents/
```

Supported input formats:

- PDF
- TXT
- Markdown

PDF ingestion uses `pypdf` for text extraction. Scanned PDFs requiring OCR are not currently supported.

## Example Output

```json
{
  "amount": {
    "value": 2500.00,
    "confidence": 0.95,
  },
  "needs_review": false,
}
```

The example above shows a subset of the complete output.

## Running Tests

Install pytest if it is not already installed:

```bash
pip install pytest
```

Run the full test suite from the project root:

```bash
python -m pytest -v
```

Run ingestion tests:

```bash
python -m pytest tests/test_ingest.py -v
```

Run validation tests:

```bash
python -m pytest tests/test_validation.py -v
```

The tests use local fixtures and do not require an LLM API key or external API calls.

## Design Decisions

### Structured LLM Output

Pydantic schemas enforce a consistent output structure and reduce malformed responses.

### Evidence-Based Extraction

Each extracted field includes supporting source evidence, allowing validation against the original document.

### Deterministic Validation

Business rules are implemented in Python rather than relying entirely on the LLM to verify its own output.

### Human-in-the-Loop Review

Documents with missing information, inconsistent values, or low-confidence fields are flagged for review.

### Confidence Scores

Confidence scores are generated by the LLM and should be treated as heuristic indicators, not calibrated probabilities of correctness.

## Limitations

- Scanned PDFs require an additional OCR layer.
- Complex tables may lose formatting during text extraction.
- Evidence matching does not guarantee semantic correctness.
- LLM confidence scores require further calibration.
- Financial reconciliation depends on the availability of relevant totals.

## Future Improvements

- OCR support for scanned documents.
- Improved table extraction.
- Evaluation against a larger labeled dataset.
- Confidence calibration.
- Additional domain-specific validation rules.
- Batch processing and performance optimization.