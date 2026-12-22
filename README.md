<<<<<<< HEAD
# Sledge-Assignment
=======
# Change-Order Text Extraction

Python 3.11 project setup for extracting text from change-order documents. This project intentionally does not include LLM processing, validation, or scoring.

## Supported inputs

- PDF files (`.pdf`)
- UTF-8 text files (`.txt`, `.md`, `.csv`)

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
make install
```

## Extract text

Use a file:

```bash
python3.11 -m extractor.cli samples/CO-01.pdf -o outputs
```

Or all supported files in a directory:

```bash
make extract
```

Extracted `.txt` files and `outputs/manifest.json` are written to the output directory.

## Tests

```bash
make test
```

## Configuration

Copy `.env.example` to `.env` when adding environment-specific configuration. No environment variables are required for text extraction.
>>>>>>> a754a73 (initial push)
