import { useAuth } from "../auth";
import CrudPage from "../components/CrudPage";
import { formatDate } from "../lib/format";

const RATINGS = [
  { value: 1, label: "1 - Needs improvement" },
  { value: 2, label: "2 - Below expectations" },
  { value: 3, label: "3 - Meets expectations" },
  { value: 4, label: "4 - Exceeds expectations" },
  { value: 5, label: "5 - Outstanding" },
];

export default function Performance() {
  const { isAdmin } = useAuth();
  const fields = [
    { name: "employee", label: "Employee", type: "select", required: true, optionsEndpoint: "/employees/?page_size=100&status=ACTIVE", optionLabel: (e) => `${e.employee_id} - ${e.full_name}` },
    { name: "rating", label: "Rating", type: "select", required: true, options: RATINGS },
    { name: "period_start", label: "Review period start", type: "date", required: true },
    { name: "period_end", label: "Review period end", type: "date", required: true },
    { name: "strengths", label: "Strengths", type: "textarea", wide: true },
    { name: "areas_to_improve", label: "Areas to improve", type: "textarea", wide: true },
    { name: "goals", label: "Goals for next period", type: "textarea", wide: true },
  ];

  return (
    <CrudPage
      title={isAdmin ? "Performance reviews" : "My reviews"}
      subtitle="Ratings are on a scale of 1 to 5."
      endpoint="/performance-reviews/"
      searchPlaceholder="Search by employee"
      addLabel="Add review"
      canCreate={isAdmin}
      canEditRow={() => isAdmin}
      canDeleteRow={() => isAdmin}
      fields={fields}
      filters={[{ name: "rating", label: "Rating", type: "select", options: RATINGS }]}
      columns={[
        ...(isAdmin ? [{ label: "Employee", render: (r) => `${r.employee_code} - ${r.employee_name}` }] : []),
        { label: "Period", render: (r) => `${formatDate(r.period_start)} to ${formatDate(r.period_end)}` },
        { label: "Rating", render: (r) => `${r.rating} / 5` },
        { key: "strengths", label: "Strengths" },
        { key: "goals", label: "Goals" },
        ...(isAdmin ? [{ key: "reviewer_name", label: "Reviewed by" }] : []),
      ]}
    />
  );
}
