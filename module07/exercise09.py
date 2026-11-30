"""Round-trip BSON types and inspect ObjectId without connecting to a server."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from bson import BSON, Decimal128, ObjectId, json_util
from bson.codec_options import CodecOptions


def round_trip() -> tuple[dict, dict]:
    original = {
        "_id": ObjectId("5392b9aba8b5a76657943b78"),
        "price": Decimal128(Decimal("19.99")),
        "views": 2 ** 40,
        "tags": ("mongo", "python"),
        "created": datetime(2024, 3, 1, 12, 30, 15, 123456,
                            tzinfo=timezone(timedelta(hours=3))),
        "avatar": b"\x00\xff",
    }
    restored = BSON.encode(original).decode(CodecOptions(tz_aware=True))
    return original, restored


def parse_object_id(text: str) -> ObjectId:
    if not ObjectId.is_valid(text):
        raise ValueError("ObjectId requires 24 hexadecimal characters")
    return ObjectId(text)


def main() -> None:
    original, restored = round_trip()
    for key, value in restored.items():
        print(f"{key}: {type(value).__name__} = {value}")
    print(f"ObjectId creation time: {restored['_id'].generation_time}")
    print(f"String equals ObjectId: {str(restored['_id']) == restored['_id']}")
    print(f"Tuple became: {type(restored['tags']).__name__}")
    print(f"Datetime microseconds: {original['created'].microsecond} -> {restored['created'].microsecond}")
    print(json_util.dumps(restored))  # Extended JSON can represent BSON-specific values.


if __name__ == "__main__":
    main()
