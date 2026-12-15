export type UserRole = "CUSTOMER" | "ADMIN";

export interface UserProfile {
  phone: string;
  preferred_city: number | null;
  preferred_city_name: string | null;
  avatar_url: string;
  loyalty_points: number;
  date_of_birth: string | null;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  date_joined: string;
  profile: UserProfile;
}

export interface Genre {
  id: number;
  tmdb_id: number | null;
  name: string;
  slug: string;
}

export interface Movie {
  id: number;
  tmdb_id: number | null;
  title: string;
  slug: string;
  tagline: string;
  synopsis?: string;
  runtime_mins: number;
  release_date: string;
  language: string;
  certification: string;
  director?: string;
  cast_list?: string[];
  poster_url: string;
  backdrop_url: string;
  trailer_url?: string;
  rating_avg: string | number;
  rating_count: number;
  popularity_score: number;
  status: "NOW_SHOWING" | "UPCOMING" | "ARCHIVED";
  is_featured: boolean;
  genres: Genre[];
}

export interface City {
  id: number;
  name: string;
  state: string;
  country: string;
  is_active: boolean;
  theatres_count: number;
}

export interface Screen {
  id: number;
  theatre: number;
  theatre_name: string;
  name: string;
  screen_type: "2D" | "3D" | "IMAX" | "DOLBY" | "4DX";
  total_rows: number;
  total_cols: number;
  seat_capacity: number;
  sound_system: string;
  is_active: boolean;
}

export interface Theatre {
  id: number;
  city: number;
  city_name: string;
  name: string;
  slug: string;
  address: string;
  pincode: string;
  amenities: string[];
  contact_phone: string;
  is_active: boolean;
  screens: Screen[];
}

export interface Show {
  id: number;
  movie: number;
  movie_title: string;
  movie_slug: string;
  movie_poster: string;
  screen: number;
  screen_name: string;
  screen_type: string;
  theatre_id: number;
  theatre_name: string;
  theatre_address: string;
  city_id: number;
  city_name: string;
  start_time: string;
  end_time: string;
  base_price: string;
  language: string;
  format: string;
  status: "SCHEDULED" | "CANCELLED" | "COMPLETED";
  available_seats: number;
  total_seats: number;
}

export interface ShowSeat {
  id: number;
  seat_id: number;
  row_label: string;
  seat_number: number;
  grid_row: number;
  grid_col: number;
  category_id: number;
  category_name: "STANDARD" | "PREMIUM" | "RECLINER";
  category_display: string;
  category_color: string;
  is_accessible: boolean;
  status: "AVAILABLE" | "HELD" | "BOOKED" | "BLOCKED";
  final_price: string;
  hold_expires_at: string | null;
  is_held_by_me: boolean;
}

export interface SeatPricingTier {
  category_id: number;
  category_name: string;
  display_name: string;
  color_hex: string;
  final_price: string;
  is_override: boolean;
  breakdown: Array<{ factor: string; multiplier?: string; value?: string }>;
}

export interface SeatHold {
  hold_token: string;
  show: number;
  seat_ids: number[];
  expires_at: string;
  remaining_seconds: number;
  status: "ACTIVE" | "CONVERTED" | "EXPIRED" | "RELEASED";
  seats: Array<{
    show_seat_id: number;
    label: string;
    category: string;
    category_display: string;
    price: string;
  }>;
}

export interface FoodItem {
  id: number;
  theatre: number;
  theatre_name: string;
  category: number;
  category_name: string;
  name: string;
  description: string;
  price: string;
  is_combo: boolean;
  is_veg: boolean;
  stock_qty: number;
  low_stock_threshold: number;
  is_low_stock: boolean;
  image_url: string;
  is_available: boolean;
}

export interface Booking {
  id: number;
  booking_code: string;
  customer_email: string;
  customer_name: string;
  show: number;
  movie_id: number;
  movie_title: string;
  movie_poster: string;
  theatre_name: string;
  city_name: string;
  screen_name: string;
  show_start_time: string;
  show_format: string;
  show_language: string;
  ticket_subtotal: string;
  food_subtotal: string;
  convenience_fee: string;
  tax_amount: string;
  discount_amount: string;
  total_amount: string;
  status: "PENDING" | "CONFIRMED" | "CANCELLED" | "EXPIRED" | "FAILED";
  qr_payload: string;
  qr_signature: string;
  checked_in_at: string | null;
  cancellation_reason: string;
  seats: Array<{
    id: number;
    row_label: string;
    seat_number: number;
    category_name: string;
    unit_price: string;
    status: string;
  }>;
  food_orders: Array<{
    id: number;
    order_code: string;
    total_amount: string;
    status: string;
    items: Array<{
      id: number;
      food_item_name: string;
      quantity: number;
      unit_price: string;
    }>;
  }>;
  created_at: string;
}

export interface RecommendationItem {
  movie: Movie;
  score: number;
  breakdown: {
    genre_similarity: number;
    rating_score: number;
    popularity_score: number;
    affinity_score: number;
  };
  reason_tags: string[];
}

export interface ReviewItem {
  id: number;
  user: string;
  user_name: string;
  movie: number;
  movie_title: string;
  rating: number;
  title: string;
  comment: string;
  is_verified_booking: boolean;
  moderation_status: "APPROVED" | "PENDING" | "HIDDEN";
  created_at: string;
}

export interface NotificationItem {
  id: number;
  channel: string;
  title: string;
  message: string;
  metadata: Record<string, unknown>;
  is_read: boolean;
  created_at: string;
}
