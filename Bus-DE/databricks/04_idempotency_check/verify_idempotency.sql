-- Verify no duplicate event_id or ingestion_seq in Silver event-history tables
SELECT 'booking_event_history' AS stream,
       COUNT(*) AS total_rows,
       COUNT(DISTINCT event_id) AS distinct_event_ids,
       COUNT(DISTINCT ingestion_seq) AS distinct_seqs
FROM bus_booking.silver.stg_booking_event_history
UNION ALL
SELECT 'payment_event_history', COUNT(*), COUNT(DISTINCT event_id), COUNT(DISTINCT ingestion_seq)
FROM bus_booking.silver.stg_payment_event_history
UNION ALL
SELECT 'refund_event_history', COUNT(*), COUNT(DISTINCT event_id), COUNT(DISTINCT ingestion_seq)
FROM bus_booking.silver.stg_refund_event_history;

-- Verify Bronze retains source_file and ingested_at audit columns
SELECT COUNT(*) AS missing_audit_cols
FROM bus_booking.bronze.br_bookings
WHERE source_file IS NULL OR ingested_at IS NULL;
