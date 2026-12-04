import { useAuth } from "../auth";
import CrudPage from "../components/CrudPage";
import { formatDate, formatMoney } from "../lib/format";

export default function SalaryStructures() {
  const { isAdmin } = useAuth();
  const fields = [
    { name: "employee", label: "Employee", type: "select", required: true, showWhen: "create", optionsEndpoint: "/employees/?page_size=100&status=ACTIVE", optionLabel: (e) => `${e.employee_id} - ${e.full_name}`, hint: "One structure per employee." },
    { name: "effective_from", label: "Effective from", type: "date", required: true },
    { name: "basic_salary", label: "Basic salary (monthly)", type: "number", required: true, min: 0 },
    { name: "hra", label: "House rent allowance", type: "number", default: 0, min: 0 },
    { name: "conveyance_allowance", label: "Conveyance allowance", type: "number", default: 0, min: 0 },
    { name: "other_allowances", label: "Other allowances", type: "number", default: 0, min: 0 },
    { name: "pf_percent", label: "Provident fund (% of basic)", type: "number", default: 12, min: 0, max: 100 },
    { name: "tax_percent", label: "Income tax (% of gross)", type: "number", default: 0, min: 0, max: 100 },
    { name: "professional_tax", label: "Professional tax (fixed)", type: "number", default: 0, min: 0 },
    { name: "other_deductions", label: "Other deductions (fixed)", type: "number", default: 0, min: 0 },
  ];

  return (
    <CrudPage
      title={isAdmin ? "Salary structures" : "My salary"}
      subtitle="Monthly components and the deductions applied by payroll."
      endpoint="/salary-structures/"
      searchPlaceholder="Search by employee"
      addLabel="Add salary structure"
      canCreate={isAdmin}
      canEditRow={() => isAdmin}
      canDeleteRow={() => isAdmin}
      fields={fields}
      columns={[
        ...(isAdmin ? [{ label: "Employee", render: (r) => `${r.employee_code} - ${r.employee_name}` }] : []),
        { label: "Basic", render: (r) => formatMoney(r.basic_salary), align: "right" },
        { label: "Gross", render: (r) => formatMoney(r.gross_salary), align: "right" },
        { label: "PF %", render: (r) => `${Number(r.pf_percent)}%`, align: "right" },
        { label: "Tax %", render: (r) => `${Number(r.tax_percent)}%`, align: "right" },
        { label: "Effective from", render: (r) => formatDate(r.effective_from) },
      ]}
    />
  );
}
