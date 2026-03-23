# 📚 Ayurvedic Corpus — Data Directory

Place your Ayurvedic source texts (PDF or TXT) in this folder.
The ingestion pipeline will automatically process them.

## Supported Formats

| Format | Extensions |
|--------|-----------|
| PDF    | `.pdf`    |
| Text   | `.txt`, `.text`, `.md` |

## File Naming Convention

Name your files descriptively — the system auto-detects source metadata from filenames:

```
charaka_samhita_sutra_sthana.pdf        → detected as "Charaka Samhita" (classical)
sushruta_samhita_vol1.pdf               → detected as "Sushruta Samhita" (classical)
ashtanga_hridayam_full.pdf              → detected as "Ashtanga Hridayam" (classical)
bhavaprakasha_nighantu.txt              → detected as "Bhavaprakasha Nighantu" (classical)
ashwagandha_clinical_trial_2023.pdf     → detected as modern research
turmeric_pubmed_review.pdf             → detected as modern research
```

## Where to Download Free Ayurvedic Texts

### Classical Texts (Public Domain)

1. **Charaka Samhita** (English translation)
   - https://archive.org/search?query=charaka+samhita
   - Search for "Charaka Samhita" on Internet Archive

2. **Sushruta Samhita** (English translation)
   - https://archive.org/search?query=sushruta+samhita
   - Kaviraj Kunja Lal Bhishagratna's translation is freely available

3. **Ashtanga Hridayam**
   - https://archive.org/search?query=ashtanga+hridaya
   - Prof. K.R. Srikantha Murthy's translation

4. **Bhavaprakasha Nighantu**
   - https://archive.org/search?query=bhavaprakasha

### Modern Research (Open Access)

1. **PubMed Central** — search for Ayurvedic herbs:
   - https://www.ncbi.nlm.nih.gov/pmc/?term=ayurveda
   - https://www.ncbi.nlm.nih.gov/pmc/?term=ashwagandha
   - https://www.ncbi.nlm.nih.gov/pmc/?term=curcumin+clinical+trial

2. **AYUSH Research Portal**:
   - https://ayushportal.nic.in/

3. **Google Scholar** (filter by open access):
   - https://scholar.google.com/ — search "ayurveda" + herb name

## How to Trigger Ingestion

Once you've placed files here, trigger ingestion via the API:

```bash
curl -X POST http://localhost:8000/ingest
```

Or in PowerShell:
```powershell
Invoke-RestMethod -Uri http://localhost:8000/ingest -Method Post
```

The system will:
1. Extract text from all files (with OCR fallback for scanned PDFs)
2. Split into 400-character chunks with 80-character overlap
3. Embed using the multilingual MiniLM model
4. Store in the FAISS vector index
5. Return a summary of what was processed
