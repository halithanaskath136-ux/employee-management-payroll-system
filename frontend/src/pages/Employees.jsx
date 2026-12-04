import Badge from "../components/Badge";
import CrudPage from "../components/CrudPage";
import { useAuth } from "../auth";
import { formatDate } from "../lib/format";


export default function Employees() {
  const { isAdmin } = useAuth();

  const fields = [
    { name: "username", label: "Login username", showWhen: "create", required: true, hint: "Cannot be changed later." },
    { name: "password", label: "Password", type: "password", requiredOnCreate: true, hint: "At least 8 characters. When editing, leave blank to keep the current password." },
    { name: "first_name", label: "First name", required: true },
    { name: "last_name", label: "Last name", required: true },
    { name: "email", label: "Email", type: "email", required: true },
    { name: "phone", label: "Phone", type: "tel", required: true },
    { name: "date_of_birth", label: "Date of birth", type: "date", required: true },
    { name: "gender", label: "Gender", type: "select", required: true, options: [{ value: "M", label: "Male" }, { value: "F", label: "Female" }, { value: "O", label: "Other" }] },
    { name: "department", label: "Department", type: "select", required: true, optionsEndpoint: "/departments/?page_size=100", optionLabel: (d) => d.name },
    { name: "designation", label: "Designation", required: true },
    { name: "date_of_joining", label: "Date of joining", type: "date", required: true },
    { name: "status", label: "Status", type: "select", default: "ACTIVE", required: true, options: [{ value: "ACTIVE", label: "Active" }, { value: "INACTIVE", label: "Inactive (cannot log in)" }] },
    { name: "address", label: "Address", type: "textarea", wide: true },
  ];

  return (
    <CrudPage
      title={isAdmin ? "Employees" : "My profile"}
      subtitle={isAdmin ? "Register people, assign departments and keep their details up to date." : "Your details as held by HR."}
      endpoint="/employees/"
      searchPlaceholder="Search by name, ID, email or designation"
      addLabel="Add employee"
      canCreate={isAdmin}
      canEditRow={() => isAdmin}
      canDeleteRow={() => isAdmin}
      fields={fields}
      filters={[
        { name: "department", label: "Department", optionsEndpoint: "/departments/?page_size=100", optionLabel: (d) => d.name },
        { name: "status", label: "Status", type: "select", options: [{ value: "ACTIVE", label: "Active" }, { value: "INACTIVE", label: "Inactive" }] },
      ]}
      columns={[
        { key: "employee_id", label: "ID" },
        { label: "Name", render: (r) => (<><strong>{r.full_name}</strong><div className="muted small-text">{r.email}</div></>) },
        { key: "department_name", label: "Department" },
        { key: "designation", label: "Designation" },
        { label: "Joined", render: (r) => formatDate(r.date_of_joining) },
        { label: "Status", render: (r) => <Badge value={r.status} /> },
      ]}
    />
  );
}
