export const money = (value: number | null | undefined, currency = "INR") =>
  value === null || value === undefined
    ? "Unavailable"
    : new Intl.NumberFormat("en-IN", { style: "currency", currency, maximumFractionDigits: 0 }).format(value);

export const when = (iso: string | null | undefined) =>
  iso ? new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "never";

export function freshness(iso: string): string {
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000);
  return days <= 0 ? "today" : days === 1 ? "yesterday" : `${days} days ago`;
}

const SPEC_LABELS: Record<string, string> = {
  ram_gb: "RAM", ram_gb_min: "Minimum RAM", storage_gb: "Storage", storage_gb_min: "Minimum storage", gpu: "GPU",
  dedicated_gpu: "Dedicated GPU", upgradeable_ram: "Upgradeable RAM", good_battery: "Good battery",
  good_camera: "Good camera", good_display: "Good display", good_sound: "Good sound", anc: "Noise cancelling",
  five_g: "5G", usb_c: "USB-C", camera_mp: "Camera", battery_mah: "Battery", battery_hours: "Battery life",
  battery_wh: "Battery capacity", refresh_hz: "Refresh rate", display_inches: "Screen size",
  display_inches_min: "Minimum screen size", refresh_hz_min: "Minimum refresh rate",
  battery_mah_min: "Minimum battery", camera_mp_min: "Minimum camera", response_ms: "Response time",
  srgb_pct: "sRGB coverage", weight_kg: "Weight", ois: "Stabilisation", warranty_months: "Warranty",
};
const UNITS: Record<string, string> = {
  ram_gb: "GB", storage_gb: "GB", camera_mp: "MP", battery_mah: "mAh", battery_hours: "h", battery_wh: "Wh",
  refresh_hz: "Hz", display_inches: "in", response_ms: "ms", srgb_pct: "%", weight_kg: "kg", charging_w: "W",
  driver_mm: "mm", warranty_months: "months", gpu_vram_gb: "GB",
};

export const specLabel = (key: string) =>
  SPEC_LABELS[key] ?? key.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

export const specValue = (key: string, value: unknown) =>
  value === null || value === undefined ? "Not stated"
    : typeof value === "boolean" ? (value ? "Yes" : "No")
    : `${value}${UNITS[key.replace(/_(min|max)$/, "")] ? ` ${UNITS[key.replace(/_(min|max)$/, "")]}` : ""}`;

export const COMPONENT_LABELS: Record<string, string> = {
  spec_match: "Specification match", value: "Value for money", preference: "Preference match",
  review: "Review evidence", reliability: "Seller & source reliability",
};
