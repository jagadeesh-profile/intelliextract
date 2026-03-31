import boto3
import json
from typing import Any


EXTRACTION_PROMPT = """You are a precise document data extraction assistant.

Extract the following fields from the document text below. Return ONLY valid JSON — no explanation, no markdown.

Document text:
{text}

Document type: {doc_type}

Required fields to extract:
{fields}

Return format:
{{
  "extracted_fields": {{...}},
  "confidence_score": 0.0-1.0,
  "missing_fields": [...]
}}"""

DOC_FIELDS = {
    "invoice": ["invoice_number", "vendor_name", "total_amount", "due_date", "line_items"],
    "contract": ["parties", "effective_date", "expiry_date", "key_clauses"],
    "form": ["form_type", "submitted_by", "date", "fields"]
}


class BedrockExtractor:
    def __init__(self, model_id: str = "anthropic.claude-3-haiku-20240307-v1:0"):
        self.client = boto3.client("bedrock-runtime", region_name="us-east-1")
        self.model_id = model_id

    def extract(self, text: str, doc_type: str = "invoice") -> dict[str, Any]:
        fields = DOC_FIELDS.get(doc_type, DOC_FIELDS["invoice"])
        prompt = EXTRACTION_PROMPT.format(
            text=text[:4000],
            doc_type=doc_type,
            fields=json.dumps(fields, indent=2)
        )

        response = self.client.invoke_model(
            modelId=self.model_id,
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1024,
                "messages": [{"role": "user", "content": prompt}]
            }),
            contentType="application/json",
            accept="application/json"
        )

        body = json.loads(response["body"].read())
        raw = body["content"][0]["text"].strip()

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"error": "Failed to parse extraction output", "raw": raw}
