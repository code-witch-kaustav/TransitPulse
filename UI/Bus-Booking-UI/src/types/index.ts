export interface UserSummary {
  user_id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  role: 'passenger' | 'merchant' | 'admin';
}

export interface City {
  city_id: string;
  city_name: string;
  state: string;
  is_hub: boolean;
}

export interface Operator {
  operator_id: string;
  operator_code: string;
  operator_name: string;
  rating: string;
}

export interface RouteItem {
  route_id: string;
  route_code: string;
  source_city_id: string;
  source_city_name: string;
  destination_city_id: string;
  destination_city_name: string;
  distance_km: string;
  estimated_duration_minutes: number;
  min_fare: string | null;
  upcoming_trips_count: number;
}

export interface BoardingPoint {
  stop_id: string;
  name: string;
  time: string;
}

export interface TripSummary {
  trip_id: string;
  route_id: string;
  source_city_id: string;
  source_city_name: string;
  destination_city_id: string;
  destination_city_name: string;
  operator_id: string;
  operator_name: string;
  operator_rating: string;
  bus_id: string;
  bus_name: string;
  bus_type: string;
  layout_template: string;
  has_upper_deck: boolean;
  amenities: string[];
  journey_date: string;
  departure_time: string;
  arrival_time: string;
  duration_minutes: number;
  base_fare: string;
  min_seat_fare: string;
  max_seat_fare: string;
  currency: string;
  trip_status: string;
  total_seats: number;
  available_seats: number;
  boarding_points: BoardingPoint[];
  dropping_points: BoardingPoint[];
}

export interface SeatItem {
  trip_seat_id: string;
  seat_label: string;
  seat_type: string;
  deck: 'LOWER' | 'UPPER';
  row_num: number;
  col_num: number;
  is_window: boolean;
  is_aisle: boolean;
  is_ladies_reserved: boolean;
  fare_amount: string;
  currency: string;
  seat_status: 'AVAILABLE' | 'HELD' | 'BOOKED' | 'BLOCKED';
  hold_expires_at?: string | null;
  held_by_me: boolean;
}

export interface TripSeatMap {
  trip_id: string;
  bus_name: string;
  bus_type: string;
  layout_template: string;
  has_upper_deck: boolean;
  total_seats: number;
  available_seats: number;
  lower_deck: SeatItem[];
  upper_deck: SeatItem[];
  adjacent_suggestions: string[][];
}

export interface SeatHold {
  hold_id: string;
  trip_id: string;
  seat_ids: string[];
  seat_labels: string[];
  total_fare: string;
  currency: string;
  status: string;
  expires_at: string;
}

export interface BookingPassenger {
  booking_passenger_id: string;
  ticket_id: string;
  trip_seat_id: string;
  seat_label: string;
  passenger_name: string;
  passenger_age: number;
  passenger_gender?: string | null;
  contact_phone?: string | null;
  fare_amount: string;
  currency: string;
  passenger_status: string;
  cancelled_at?: string | null;
}

export interface BookingEvent {
  event_id: string;
  ingestion_seq: number;
  event_type: string;
  previous_status: string | null;
  new_status: string;
  event_timestamp: string;
  actor_type: string;
  reason?: string | null;
}

export interface BookingDetail {
  booking_id: string;
  booking_reference: string;
  trip_id: string;
  route_label: string;
  source_city_name: string;
  destination_city_name: string;
  operator_name: string;
  bus_name: string;
  bus_type: string;
  departure_time: string;
  arrival_time: string;
  boarding_point_name?: string | null;
  dropping_point_name?: string | null;
  booking_status: string;
  passenger_count: number;
  gross_amount: string;
  discount_amount: string;
  net_amount: string;
  refunded_amount: string;
  currency: string;
  contact_email: string;
  contact_phone?: string | null;
  confirmed_at?: string | null;
  cancelled_at?: string | null;
  created_at: string;
  updated_at: string;
  payment_transaction_id?: string | null;
  payment_reference?: string | null;
  payment_status?: string | null;
  passengers: BookingPassenger[];
  event_history: BookingEvent[];
}

export interface PaymentOut {
  payment_transaction_id: string;
  payment_reference: string;
  booking_id: string;
  booking_reference: string;
  amount: string;
  refunded_amount: string;
  currency: string;
  payment_method?: string | null;
  payment_status: string;
  simulator_provider: string;
  checkout_expires_at: string;
  paid_at?: string | null;
  attempts: Array<{
    payment_attempt_id: string;
    attempt_number: number;
    payment_method: string;
    simulated_scenario: string;
    attempt_status: string;
    gateway_message?: string | null;
    attempted_at: string;
  }>;
}

export interface RefundEligibility {
  booking_id: string;
  booking_reference: string;
  booking_passenger_id: string;
  ticket_id: string;
  passenger_name: string;
  seat_label: string;
  fare_amount: string;
  eligible: boolean;
  reason: string;
  hours_before_departure: string;
  refund_percent: string;
  eligible_amount: string;
  policy_explanation: string;
  is_provisional: boolean;
}
