import csv
from redactor import redact_text

def test_redaction():
    """Verify that no original PHI appears in the redacted text."""
    with open("data/phi_fuzzer.csv", newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sample = f"Name: {row['Name']}, Phone: {row['Phone']}, Address: {row['Address']}, Birthdate: {row['Birthdate']}, MRN: {row['MRN']}."
            result = redact_text(sample)
            for field, original in row.items():
                assert original not in result, f"{field} was not redacted properly!"
    print("All PHI fields were redacted successfully.")
