import { label } from "../lib/format";

const TONES = {
  ACTIVE: "good", PRESENT: "good", APPROVED: "good", PAID: "good",
  PENDING: "warn", HALF_DAY: "warn", DRAFT: "warn", ON_LEAVE: "info",
  INACTIVE: "bad", ABSENT: "bad", REJECTED: "bad",
};

export default function Badge({ value }) {
  return <span className={`badge ${TONES[value] || "info"}`}>{label(value)}</span>;
}
