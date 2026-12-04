import pymupdf

FICTIONAL_CORPUS_SPECS = [
    {
        "title": "[FICTIONAL DEMO] Aethelgard Data Sovereignty & Erasure Act (ADSEA-2026)",
        "regulation_code": "ADSEA-2026",
        "jurisdiction": "Republic of Aethelgard (Fictional)",
        "source_filename": "fictional_adsea_2026.pdf",
        "pages": [
            (
                "FICTIONAL DEMONSTRATION STATUTE — FOR COMPLIANCE ENGINEERING TESTING ONLY\n"
                "Section 12(a): Right to Complete Erasure\n"
                "Every data controller shall permanently erase all personal identifiers and linked behavioral telemetry "
                "within 72 hours of receiving a verified erasure request from a data subject, without retaining shadow copies.\n\n"
                "Section 14(b): Mandatory Breach Notification\n"
                "Upon discovering a confirmed unauthorized disclosure of personal records, the controller shall notify the "
                "Supervisory Authority and affected individuals within 24 hours of awareness."
            ),
            (
                "FICTIONAL DEMONSTRATION STATUTE — FOR COMPLIANCE ENGINEERING TESTING ONLY\n"
                "Section 19(c): Explicit Granular Consent\n"
                "Processing sensitive biometric or AI-profiling records requires prior, affirmative, unbundled opt-in consent. "
                "Pre-checked consent boxes and silent opt-out defaults are strictly prohibited, and withdrawal of consent must "
                "halt profiling immediately."
            ),
        ],
    },
    {
        "title": "[FICTIONAL DEMO] Veridian Financial Audit Retention Mandate (VFARM-2025)",
        "regulation_code": "VFARM-2025",
        "jurisdiction": "Veridian Financial Authority (Fictional)",
        "source_filename": "fictional_vfarm_2025.pdf",
        "pages": [
            (
                "FICTIONAL DEMONSTRATION STATUTE — FOR COMPLIANCE ENGINEERING TESTING ONLY\n"
                "Section 4(1): Immutable 7-Year Transaction Audit Retention\n"
                "Licensed payment processors must preserve immutable, append-only transaction audit ledgers including "
                "originating user identity hashes, IP addresses, and settlement metadata for exactly 7 years from settlement.\n\n"
                "Section 7(2): Fraud Investigation Preservation Hold\n"
                "During an active anti-fraud inquiry, automated deletion workflows targeting flagged customer ledgers "
                "must be suspended until the Veridian Financial Authority issues written closure."
            ),
        ],
    },
    {
        "title": "[FICTIONAL DEMO] Solara AI Transparency & Consent Code (SATCC-2026)",
        "regulation_code": "SATCC-2026",
        "jurisdiction": "Solara Federation (Fictional)",
        "source_filename": "fictional_satcc_2026.pdf",
        "pages": [
            (
                "FICTIONAL DEMONSTRATION STATUTE — FOR COMPLIANCE ENGINEERING TESTING ONLY\n"
                "Section 9(a): Automated Decision Human Review\n"
                "No subject shall be bound by a high-impact automated compliance or credit decision without meaningful "
                "explanation of logic and an accessible human-review escalation channel within 48 hours.\n\n"
                "Section 11(d): Training Lineage vs Data Minimization\n"
                "Operators deploying high-risk classifiers shall maintain training-cohort provenance logs for 36 months, "
                "while minimizing direct personal identifiers stored in model evaluation tables."
            ),
        ],
    },
]


def build_pdf_bytes_from_pages(pages: list[str]) -> bytes:
    """Create a real multi-page PDF byte stream via PyMuPDF for demo & test verification."""
    doc = pymupdf.open()
    rect = pymupdf.Rect(48, 48, 548, 790)
    for page_text in pages:
        page = doc.new_page()
        page.insert_textbox(rect, page_text, fontsize=10.0)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
