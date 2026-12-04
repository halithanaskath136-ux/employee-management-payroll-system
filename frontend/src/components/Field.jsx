export default function Field({ field, value, onChange, error, options = [], disabled }) {
  const id = `f-${field.name}`;
  const common = {
    id,
    name: field.name,
    value: value ?? "",
    disabled,
    "aria-invalid": error ? "true" : undefined,
    onChange: (e) => onChange(field.name, e.target.value),
  };

  let input;
  if (field.type === "select") {
    input = (
      <select {...common}>
        <option value="">Select...</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    );
  } else if (field.type === "textarea") {
    input = <textarea rows={3} {...common} />;
  } else {
    input = (
      <input
        type={field.type || "text"}
        step={field.type === "number" ? field.step || "0.01" : undefined}
        min={field.min}
        max={field.max}
        autoComplete={field.type === "password" ? "new-password" : "off"}
        {...common}
      />
    );
  }

  return (
    <div className={`field ${field.wide ? "wide" : ""}`}>
      <label htmlFor={id}>
        {field.label}
        {field.required && <span className="req"> *</span>}
      </label>
      {input}
      {field.hint && !error && <small className="hint">{field.hint}</small>}
      {error && <small className="error-text">{error}</small>}
    </div>
  );
}
