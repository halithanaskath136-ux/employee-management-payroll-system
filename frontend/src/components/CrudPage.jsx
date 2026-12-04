import { useCallback, useEffect, useMemo, useState } from "react";
import api, { parseError } from "../api";
import Field from "./Field";
import Modal from "./Modal";
import Pagination from "./Pagination";

/**
 * A reusable "table + search + filters + pagination + add/edit form" page.
 * Most screens in this app are just a configuration of this component.
 */
export default function CrudPage({
  title, subtitle, endpoint, columns, fields = [], filters = [],
  searchPlaceholder = "Search...", canCreate = false, addLabel = "Add new",
  canEditRow = () => false, canDeleteRow = () => false, deleteLabel = "Delete",
  rowActions, headerActions, emptyText = "Nothing here yet.", ordering,
}) {
  const [rows, setRows] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [filterValues, setFilterValues] = useState({});
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState(null); // { type: "error" | "ok", text }
  const [options, setOptions] = useState({});
  const [modal, setModal] = useState(null); // { mode: "create" | "edit", row }
  const [values, setValues] = useState({});
  const [errors, setErrors] = useState({});
  const [formMessage, setFormMessage] = useState("");
  const [saving, setSaving] = useState(false);

  // Wait 300 ms after typing before searching.
  useEffect(() => {
    const t = setTimeout(() => {
      setQuery(search);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [search]);

  // Load the choices for drop-downs that come from the API (departments, employees...).
  useEffect(() => {
    [...fields, ...filters].forEach((f) => {
      if (!f.optionsEndpoint) return;
      api.get(f.optionsEndpoint).then((res) => {
        const list = res.data.results || res.data;
        setOptions((prev) => ({ ...prev, [f.name]: list.map((item) => ({ value: item.id, label: f.optionLabel(item) })) }));
      });
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    const params = { page, page_size: pageSize };
    if (query) params.search = query;
    if (ordering) params.ordering = ordering;
    Object.entries(filterValues).forEach(([k, v]) => v !== "" && v !== undefined && (params[k] = v));
    try {
      const res = await api.get(endpoint, { params });
      setRows(res.data.results);
      setCount(res.data.count);
      setBanner((b) => (b?.type === "error" ? null : b));
    } catch (err) {
      setBanner({ type: "error", text: parseError(err).message });
    } finally {
      setLoading(false);
    }
  }, [endpoint, page, pageSize, query, filterValues, ordering]);

  useEffect(() => {
    load();
  }, [load]);

  const notify = useCallback((text, type = "ok") => setBanner({ type, text }), []);

  const visibleFields = useMemo(
    () => fields.filter((f) => !f.showWhen || f.showWhen === modal?.mode),
    [fields, modal]
  );

  const openForm = (mode, row) => {
    const initial = {};
    fields.forEach((f) => {
      initial[f.name] = mode === "edit" ? row[f.name] ?? "" : f.default ?? "";
    });
    setValues(initial);
    setErrors({});
    setFormMessage("");
    setModal({ mode, row });
  };

  const onChange = (name, value) => {
    setValues((v) => ({ ...v, [name]: value }));
    setErrors((e) => ({ ...e, [name]: undefined }));
  };

  const submit = async (e) => {
    e.preventDefault();
    const clientErrors = {};
    visibleFields.forEach((f) => {
      const needed = f.required || (f.requiredOnCreate && modal.mode === "create");
      if (needed && String(values[f.name] ?? "").trim() === "") clientErrors[f.name] = "This field is required.";
    });
    if (Object.keys(clientErrors).length) {
      setErrors(clientErrors);
      setFormMessage("Please fix the highlighted fields.");
      return;
    }
    const payload = {};
    visibleFields.forEach((f) => {
      let v = values[f.name];
      if (v === "" && ["time", "date", "number"].includes(f.type) && !f.required) v = null;
      if (f.type === "password" && v === "") return; // blank password = keep the current one
      payload[f.name] = v;
    });
    setSaving(true);
    try {
      if (modal.mode === "create") await api.post(endpoint, payload);
      else await api.patch(`${endpoint}${modal.row.id}/`, payload);
      setModal(null);
      notify(modal.mode === "create" ? "Saved successfully." : "Changes saved.");
      load();
    } catch (err) {
      const parsed = parseError(err);
      setErrors(parsed.fields);
      setFormMessage(parsed.message);
    } finally {
      setSaving(false);
    }
  };

  const remove = async (row) => {
    if (!window.confirm(`${deleteLabel} this record? This cannot be undone.`)) return;
    try {
      await api.delete(`${endpoint}${row.id}/`);
      notify("Done.");
      if (rows.length === 1 && page > 1) setPage(page - 1);
      else load();
    } catch (err) {
      notify(parseError(err).message, "error");
    }
  };

  const hasActions = Boolean(rowActions) || rows.some((r) => canEditRow(r) || canDeleteRow(r));

  return (
    <section>
      <div className="page-head">
        <div>
          <h1>{title}</h1>
          {subtitle && <p className="muted">{subtitle}</p>}
        </div>
        <div className="page-actions">
          {headerActions && headerActions({ reload: load, notify })}
          {canCreate && (
            <button className="btn primary" onClick={() => openForm("create")}>
              {addLabel}
            </button>
          )}
        </div>
      </div>

      {banner && (
        <div className={`banner ${banner.type}`} role="status">
          {banner.text}
        </div>
      )}

      <div className="toolbar">
        <input
          type="search"
          placeholder={searchPlaceholder}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          aria-label="Search"
        />
        {filters.map((f) =>
          f.type === "select" || f.optionsEndpoint ? (
            <select
              key={f.name}
              aria-label={f.label}
              value={filterValues[f.name] ?? ""}
              onChange={(e) => {
                setFilterValues((v) => ({ ...v, [f.name]: e.target.value }));
                setPage(1);
              }}
            >
              <option value="">{f.label}: all</option>
              {(f.options || options[f.name] || []).map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          ) : (
            <input
              key={f.name}
              type={f.type || "text"}
              aria-label={f.label}
              placeholder={f.label}
              title={f.label}
              value={filterValues[f.name] ?? ""}
              onChange={(e) => {
                setFilterValues((v) => ({ ...v, [f.name]: e.target.value }));
                setPage(1);
              }}
            />
          )
        )}
        {(search || Object.values(filterValues).some(Boolean)) && (
          <button
            className="btn ghost small"
            onClick={() => {
              setSearch("");
              setFilterValues({});
            }}
          >
            Clear filters
          </button>
        )}
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c.key || c.label} className={c.align === "right" ? "right" : ""}>
                  {c.label}
                </th>
              ))}
              {hasActions && <th className="right">Actions</th>}
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={columns.length + 1} className="empty">Loading...</td>
              </tr>
            )}
            {!loading && rows.length === 0 && (
              <tr>
                <td colSpan={columns.length + 1} className="empty">
                  {query || Object.values(filterValues).some(Boolean) ? "No records match your search or filters." : emptyText}
                </td>
              </tr>
            )}
            {!loading &&
              rows.map((row) => (
                <tr key={row.id}>
                  {columns.map((c) => (
                    <td key={c.key || c.label} className={c.align === "right" ? "right" : ""} data-label={c.label}>
                      {c.render ? c.render(row) : row[c.key] ?? "-"}
                    </td>
                  ))}
                  {hasActions && (
                    <td className="right actions">
                      {rowActions && rowActions(row, { reload: load, notify })}
                      {canEditRow(row) && (
                        <button className="btn ghost small" onClick={() => openForm("edit", row)}>
                          Edit
                        </button>
                      )}
                      {canDeleteRow(row) && (
                        <button className="btn danger small" onClick={() => remove(row)}>
                          {deleteLabel}
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
          </tbody>
        </table>
      </div>

      <Pagination
        page={page}
        pageSize={pageSize}
        count={count}
        onPage={setPage}
        onPageSize={(n) => {
          setPageSize(n);
          setPage(1);
        }}
      />

      {modal && (
        <Modal title={modal.mode === "create" ? addLabel : "Edit record"} onClose={() => setModal(null)}>
          <form onSubmit={submit} noValidate>
            {formMessage && <div className="banner error">{formMessage}</div>}
            <div className="form-grid">
              {visibleFields.map((f) => (
                <Field
                  key={f.name}
                  field={{ ...f, required: f.required || (f.requiredOnCreate && modal.mode === "create") }}
                  value={values[f.name]}
                  onChange={onChange}
                  error={errors[f.name]}
                  options={f.options || options[f.name]}
                />
              ))}
            </div>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setModal(null)}>
                Cancel
              </button>
              <button type="submit" className="btn primary" disabled={saving}>
                {saving ? "Saving..." : "Save"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </section>
  );
}
