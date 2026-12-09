from pydantic import ValidationError

from schemas import RequirementResultCreate

# أسماء الحقول في النص، وبتتحول لأسماء الحقول عندنا
FIELD_MAP = {
    "requirement": "requirement_text",
    "status": "status",
    "evidence": "evidence_text",
    "source": "source_text",
    "confidence": "confidence",
}


class ParseResult:
    """نتيجة الـ Parser: النتايج السليمة + الأخطاء (لو فيه)."""

    def __init__(self):
        self.items: list[RequirementResultCreate] = []
        self.errors: list[dict] = []


def parse_ai_text(text: str) -> ParseResult:
    result = ParseResult()

    # نقسم النص لبلوكات على سطر ---
    blocks = [b.strip() for b in text.split("---") if b.strip()]

    for index, block in enumerate(blocks, start=1):
        data = {}
        for line in block.splitlines():
            if ":" not in line:
                continue
            key, _, value = line.partition(":")
            key = key.strip().lower()
            if key in FIELD_MAP:
                data[FIELD_MAP[key]] = value.strip()

        # confidence لازم رقم
        if "confidence" in data:
            try:
                data["confidence"] = float(data["confidence"])
            except ValueError:
                result.errors.append(
                    {"block": index, "error": "confidence must be a number"}
                )
                continue

        try:
            result.items.append(RequirementResultCreate(**data))
        except ValidationError as e:
            messages = [
                f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
                for err in e.errors()
            ]
            result.errors.append({"block": index, "error": "; ".join(messages)})

    return result