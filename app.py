from __future__ import annotations

from flask import Flask, Response, jsonify, redirect, render_template, request, url_for

from failed_test_analyzer.analysis import analyze_pytest_html
from failed_test_analyzer.storage import store

app = Flask(__name__)


@app.get("/")
def index() -> str:
    return render_template("upload.html")


@app.post("/upload")
def upload_report() -> Response | tuple[str, int]:
    uploaded_file = request.files.get("report_file")
    if not uploaded_file or not uploaded_file.filename:
        return "Missing uploaded file.", 400

    html_text = uploaded_file.read().decode("utf-8", errors="replace")
    report = analyze_pytest_html(html_text, uploaded_file.filename)
    store.save(report)

    return redirect(url_for("results_page", analysis_id=report.analysis_id))


@app.get("/results/<analysis_id>")
def results_page(analysis_id: str) -> str | tuple[str, int]:
    report = store.get(analysis_id)
    if not report:
        return "Analysis not found.", 404

    categories = sorted({item.classification.category for item in report.failures})
    statuses = sorted({item.failure.status for item in report.failures})

    return render_template(
        "results.html",
        report=report,
        categories=categories,
        statuses=statuses,
    )


@app.get("/results/<analysis_id>/failure/<failure_id>")
def failure_detail(analysis_id: str, failure_id: str) -> str | tuple[str, int]:
    report = store.get(analysis_id)
    if not report:
        return "Analysis not found.", 404

    item = next(
        (entry for entry in report.failures if entry.failure.failure_id == failure_id),
        None,
    )
    if not item:
        return "Failure not found.", 404

    return render_template("detail.html", report=report, item=item)


@app.get("/results/<analysis_id>/export.json")
def export_full_analysis(analysis_id: str):
    report = store.get(analysis_id)
    if not report:
        return jsonify({"error": "Analysis not found."}), 404
    return jsonify(report.to_dict())


@app.get("/results/<analysis_id>/failure/<failure_id>.json")
def export_failure(analysis_id: str, failure_id: str):
    report = store.get(analysis_id)
    if not report:
        return jsonify({"error": "Analysis not found."}), 404

    item = next(
        (entry for entry in report.failures if entry.failure.failure_id == failure_id),
        None,
    )
    if not item:
        return jsonify({"error": "Failure not found."}), 404

    payload = {
        "analysis_id": report.analysis_id,
        "source_filename": report.source_filename,
        "failure": item.to_dict(),
    }
    return jsonify(payload)


if __name__ == "__main__":
    app.run(debug=True)
