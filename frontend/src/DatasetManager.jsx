import { useState } from "react";
import { Database, UploadCloud, Download } from "lucide-react";
import {
  uploadDataset,
  resetDataset,
  downloadSample
} from "./api.js";

export default function DatasetManager({ dataset, onChanged }) {

  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function upload(event) {

    event.preventDefault();

    if (!file) return;

    if (file.size > 1024 * 1024) {
      setError("Maximum file size is 1 MB.");
      return;
    }

    if (dataset?.source === "uploaded" &&
      !window.confirm("Replace your current uploaded dataset?")) {
      return;
    }

    const form = event.currentTarget;

    setBusy(true);
    setError("");
    setMessage("");

    try {

      const result = await uploadDataset(file);

      setFile(null);
      form.reset();

      await onChanged();

      setMessage(
        `Dataset uploaded: ${result.total_records} validated records.`
      );

    } catch (e) {

      setError(e.message);

    } finally {

      setBusy(false);
    }
  }

  async function reset() {

    if (!window.confirm("Delete your uploaded dataset and restore demo data?")) {
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");

    try {

      await resetDataset();
      await onChanged();
      setMessage("Synthetic demo dataset restored.");

    } catch (e) {

      setError(e.message);

    } finally {

      setBusy(false);
    }
  }

  async function download() {

    setError("");

    try {
      await downloadSample();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <section className="panel">

        <h2>Active dataset</h2>

        <div className="dataset-current">

          <Database size={28} color="#0f9f90" />

          <div>
            <strong>{dataset?.filename || "Loading..."}</strong>

            <p className="description">
              {dataset?.source === "uploaded"
                ? "Your private uploaded dataset"
                : "Synthetic demonstration dataset"}
            </p>

            <p className="description">
              {dataset?.total_records ?? 0} records |
              {" "}{dataset?.total_products ?? 0} products
            </p>
          </div>

        </div>

        {dataset?.source === "uploaded" && (
          <button className="secondary"
            onClick={reset}
            disabled={busy}>
            Restore demo dataset
          </button>
        )}

      </section>

      <section className="panel">

        <h2>Upload retail sales CSV</h2>

        <p className="description">
          Analyze your historical sales using the forecasting engine.
        </p>

        {error && <div className="error">{error}</div>}
        {message && <div className="success-message">{message}</div>}

        <form onSubmit={upload}>

          <div className="upload-area">

            <UploadCloud size={35} color="#0f9f90" />

            <strong>Select a CSV file</strong>

            <p>Maximum 1 MB, 10000 rows, 20 products</p>

            <input type="file"
              accept=".csv,text/csv"
              required
              onChange={e => setFile(e.target.files[0] || null)}
            />

          </div>

          <div className="dataset-actions">

            <button className="primary"
              disabled={busy || !file}>
              {busy ? "Processing..." : "Validate and upload"}
            </button>

            <button className="secondary" type="button"
              disabled={busy} onClick={download}>
              <Download size={15} /> Download sample CSV
            </button>

          </div>

        </form>

      </section>

      <section className="panel">

        <h2>Required CSV format</h2>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>date</th>
                <th>product_id</th>
                <th>product_name</th>
                <th>category</th>
                <th>units_sold</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>2026-01-01</td>
                <td>P001</td>
                <td>Laptop</td>
                <td>Electronics</td>
                <td>25</td>
              </tr>
            </tbody>
          </table>
        </div>

        <p className="description">
          Each product requires at least 120 consecutive daily records.
          Missing days must be resolved before uploading.
        </p>

      </section>
    </>
  );
}
