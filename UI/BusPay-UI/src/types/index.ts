export interface MerchantMetrics {
  total_transactions: number;
  successful_transactions: number;
  failed_transactions: number;
  pending_transactions: number;
  refunded_transactions: number;
  pending_refund_approvals: number;
  gross_simulated_amount: string;
  refunded_amount: string;
  net_simulated_amount: string;
  currency: string;
}

export interface PaymentTx {
  payment_transaction_id: string;
  payment_reference: string;
  booking_id: string;
  booking_reference: string;
  amount: string;
  refunded_amount: string;
  currency: string;
  payment_method?: string | null;
  payment_status: string;
  checkout_expires_at: string;
  paid_at?: string | null;
  updated_at: string;
  attempts: Array<{
    payment_attempt_id: string;
    attempt_number: number;
    payment_method: string;
    test_instrument_ref?: string | null;
    simulated_scenario: string;
    attempt_status: string;
    gateway_message?: string | null;
    attempted_at: string;
  }>;
}

export interface RefundItem {
  refund_request_id: string;
  refund_reference: string;
  booking_reference: string;
  ticket_id?: string | null;
  passenger_name?: string | null;
  payment_reference?: string | null;
  eligible_amount: string;
  refund_percent_applied: string;
  policy_explanation: string;
  reason: string;
  refund_status: string;
  merchant_decision_reason?: string | null;
  requested_at: string;
  reviewed_at?: string | null;
}

export interface WebhookLog {
  webhook_log_id: string;
  idempotency_key: string;
  event_type: string;
  signature_valid: boolean;
  processing_status: string;
  http_status: number;
  error_message?: string | null;
  received_at: string;
}
