"""Export selected, explicitly typed check-ins for the reconciliation companion."""
import csv
import io
import re

import frappe
from frappe.utils import get_datetime


@frappe.whitelist()
def selected_punches(names):
    frappe.only_for("HR Manager")
    if not frappe.has_permission("Employee Checkin", ptype="export"):
        frappe.throw("Export permission required.", frappe.PermissionError)
    ids = frappe.parse_json(names)
    if not isinstance(ids, list) or not 1 <= len(ids) <= 1000:
        frappe.throw("Select between 1 and 1000 check-ins.")
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(["employee", "timestamp", "type"])
    for name in ids:
        doc = frappe.get_doc("Employee Checkin", name)
        doc.check_permission("read")
        if doc.log_type not in ("IN", "OUT") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,79}", doc.employee):
            frappe.throw("Each selected row needs an alphanumeric employee ID and explicit IN/OUT type.")
        writer.writerow([doc.employee, get_datetime(doc.time).strftime("%Y-%m-%d %H:%M:%S"), doc.log_type])
    return buffer.getvalue()
