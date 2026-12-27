"""PySpark verification snippet for Raw Volume landing files and checkpoints."""

VOLUME_ROOT = "/Volumes/bus_booking/raw/landing_files"
entities = [
    "cities", "stops", "operators", "routes", "buses", "trips", "trip_seats",
    "bookings", "booking_passengers", "booking_seats",
    "payment_transactions", "payment_attempts", "refund_requests", "refund_transactions",
    "booking_event_history", "passenger_event_history", "seat_allocation_history",
    "payment_event_history", "refund_event_history", "trip_event_history",
]

for entity in entities:
    path = f"{VOLUME_ROOT}/{entity}/*/*.csv"
    try:
        cnt = spark.read.option("header", "true").csv(path).count()  # noqa: F821
        print(f"OK   {entity}: {cnt} landed rows")
    except Exception as exc:
        print(f"WARN {entity}: no files or read error ({exc})")
