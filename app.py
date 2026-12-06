import streamlit as st
import sqlite3, json, re
from datetime import datetime
from pathlib import Path

DB = Path("procureflow.db")

st.set_page_config(page_title="ProcureFlow AI", page_icon="📦", layout="wide")

def db():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT, requester TEXT, department TEXT, item TEXT,
        quantity INTEGER, purpose TEXT, budget REAL, status TEXT,
        vendor TEXT, unit_price REAL, total REAL, notes TEXT, po_number TEXT
    )""")
    con.commit()
    return con

def parse_request(raw):
    # Transparent extraction for the MVP; an LLM can be added later.
    qty_match = re.search(r"\b(\d+)\b", raw)
    quantity = int(qty_match.group(1)) if qty_match else 1
    item = "laptops" if "laptop" in raw.lower() else "office supplies" if any(x in raw.lower() for x in ["pen", "paper", "stationery"]) else "equipment"
    purpose = raw.strip()
    return {"quantity": quantity, "item": item, "purpose": purpose}

VENDORS = {
    "laptops": [
        {"name":"TechNova Supplies","unit_price":52000,"delivery_days":5,"rating":4.6},
        {"name":"ByteBridge Systems","unit_price":49500,"delivery_days":9,"rating":4.4},
        {"name":"Apex Office Tech","unit_price":53500,"delivery_days":3,"rating":4.8},
    ],
    "office supplies": [
        {"name":"PaperNest Traders","unit_price":850,"delivery_days":2,"rating":4.5},
        {"name":"OfficeKart Business","unit_price":790,"delivery_days":4,"rating":4.2},
        {"name":"Metro Stationers","unit_price":920,"delivery_days":1,"rating":4.7},
    ],
    "equipment": [
        {"name":"General Business Supplies","unit_price":5000,"delivery_days":5,"rating":4.3},
        {"name":"Prime Enterprise Store","unit_price":4800,"delivery_days":7,"rating":4.1},
        {"name":"Swift Procurement Co.","unit_price":5250,"delivery_days":3,"rating":4.6},
    ]
}

def create_po(row):
    return f"PO-{datetime.now().strftime('%Y%m%d')}-{row}"

st.title("📦 ProcureFlow AI")
st.caption("Autonomous procurement workflow • B1: Replace a department, not a task")
st.info("Demo mode: vendor prices and company policies below are illustrative sample data, not live supplier quotes.")

tab1, tab2, tab3 = st.tabs(["📝 New purchase request", "📊 Approval dashboard", "📚 Audit trail"])

with tab1:
    st.subheader("1. Submit a purchase request")
    with st.form("request_form"):
        requester = st.text_input("Requester name", "Alex Morgan")
        department = st.selectbox("Department", ["Engineering", "Human Resources", "Operations", "Finance"])
        raw = st.text_area("Describe what you need", "We need 20 laptops for new engineering employees.")
        budget = st.number_input("Approved budget (₹)", min_value=0.0, value=1100000.0, step=10000.0)
        submitted = st.form_submit_button("Analyze request", type="primary")
    if submitted:
        parsed = parse_request(raw)
        vendors = VENDORS[parsed["item"]]
        ranked = sorted(vendors, key=lambda v: (v["unit_price"], v["delivery_days"]))
        chosen = ranked[0]
        total = chosen["unit_price"] * parsed["quantity"]
        # Human approval required for all purchases above ₹100,000 or over budget.
        over_budget = total > budget
        approval_needed = total >= 100000 or over_budget
        status = "Needs human approval" if approval_needed else "Ready for purchase order"
        notes = []
        if over_budget: notes.append("Estimated total exceeds the stated budget.")
        if total >= 100000: notes.append("High-value purchase: manager approval required.")
        if not notes: notes.append("Within demo policy threshold.")
        con = db()
        cur = con.cursor()
        cur.execute("""INSERT INTO requests
        (created_at, requester, department, item, quantity, purpose, budget, status, vendor, unit_price, total, notes)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (datetime.now().isoformat(timespec="seconds"), requester, department, parsed["item"], parsed["quantity"], raw, budget, status, chosen["name"], chosen["unit_price"], total, " ".join(notes)))
        rid = cur.lastrowid
        con.commit(); con.close()
        st.session_state["last_request"] = rid
        st.success(f"Request #{rid} analyzed and saved.")
        st.subheader("2. AI-assisted request analysis")
        c1,c2,c3 = st.columns(3)
        c1.metric("Detected item", parsed["item"].title())
        c2.metric("Quantity", parsed["quantity"])
        c3.metric("Recommended estimate", f"₹{total:,.0f}")
        st.write("**Vendor comparison**")
        st.dataframe([{"Vendor":v["name"],"Unit price (₹)":v["unit_price"],"Delivery (days)":v["delivery_days"],"Sample rating":v["rating"],"Total (₹)":v["unit_price"]*parsed["quantity"]} for v in ranked], use_container_width=True)
        st.write(f"**Recommended vendor:** {chosen['name']} — lowest sample unit price.")
        if approval_needed:
            st.warning("Human approval required before a purchase order can be generated. " + " ".join(notes))
        else:
            st.success("This request is within the illustrative demo policy threshold.")
        st.caption("MVP note: request parsing uses transparent rules; this is not yet an LLM-powered agent.")

with tab2:
    st.subheader("Approval dashboard")
    con = db()
    rows = con.execute("SELECT id, created_at, requester, department, item, quantity, budget, status, vendor, unit_price, total, notes, po_number FROM requests ORDER BY id DESC").fetchall()
    con.close()
    if not rows:
        st.info("No requests yet. Create a request in the first tab.")
    else:
        for r in rows:
            rid, created, requester, dept, item, qty, budget, status, vendor, unit, total, notes, po = r
            with st.expander(f"Request #{rid} • {item.title()} × {qty} • ₹{total:,.0f} • {status}"):
                st.write(f"**Requester:** {requester} · **Department:** {dept}")
                st.write(f"**Recommended vendor:** {vendor} · **Budget:** ₹{budget:,.0f}")
                st.write(f"**Policy notes:** {notes}")
                if status == "Needs human approval":
                    if st.button("Approve and generate purchase order", key=f"approve_{rid}", type="primary"):
                        con = db()
                        po_num = create_po(rid)
                        con.execute("UPDATE requests SET status=?, po_number=? WHERE id=?", ("Approved — PO generated", po_num, rid))
                        con.commit(); con.close()
                        st.success(f"Approved. Purchase order generated: {po_num}")
                        st.rerun()
                    if st.button("Reject request", key=f"reject_{rid}"):
                        con = db()
                        con.execute("UPDATE requests SET status=? WHERE id=?", ("Rejected by human reviewer", rid))
                        con.commit(); con.close()
                        st.warning("Request rejected and recorded.")
                        st.rerun()
                elif po:
                    st.success(f"Purchase order: {po}")
                else:
                    st.write("No action required.")

with tab3:
    st.subheader("Audit trail")
    con = db()
    audit = con.execute("SELECT id, created_at, requester, item, quantity, status, vendor, total, po_number FROM requests ORDER BY id DESC").fetchall()
    con.close()
    if audit:
        st.dataframe([{"Request ID":x[0],"Created":x[1],"Requester":x[2],"Item":x[3],"Qty":x[4],"Status":x[5],"Vendor":x[6],"Total (₹)":x[7],"PO":x[8] or "—"} for x in audit], use_container_width=True)
        st.download_button("Download audit trail CSV", data="Request ID,Created,Requester,Item,Quantity,Status,Vendor,Total,PO\n"+"\n".join(",".join('"' + str(v).replace('"','""') + '"' for v in x) for x in audit), file_name="procureflow_audit.csv", mime="text/csv")
    else:
        st.info("The audit trail will appear here after requests are submitted.")

st.divider()
st.caption("ProcureFlow AI • Hackathon prototype by Team CodeStorm • Sample data only; human approval remains required for high-value or exceptional purchases.")
