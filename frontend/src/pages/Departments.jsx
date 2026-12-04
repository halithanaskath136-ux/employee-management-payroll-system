import CrudPage from "../components/CrudPage";

export default function Departments() {
  return (
    <CrudPage
      title="Departments"
      subtitle="A department can only be deleted once it has no employees."
      endpoint="/departments/"
      searchPlaceholder="Search departments"
      addLabel="Add department"
      canCreate
      canEditRow={() => true}
      canDeleteRow={() => true}
      fields={[
        { name: "name", label: "Name", required: true },
        { name: "description", label: "Description", type: "textarea", wide: true },
      ]}
      columns={[
        { key: "name", label: "Department" },
        { key: "description", label: "Description" },
        { key: "employee_count", label: "Employees", align: "right" },
      ]}
    />
  );
}
