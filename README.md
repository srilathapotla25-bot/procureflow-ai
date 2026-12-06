# ProcureFlow AI

**B1 – Automation: Replace a department, not a task**

ProcureFlow AI is a hackathon MVP demonstrating an end-to-end procurement workflow:
1. Capture an employee purchase request.
2. Extract item and quantity.
3. Compare illustrative vendor options.
4. Check a stated budget and a demo approval threshold.
5. Route high-value or over-budget requests to a human.
6. Generate a purchase-order reference after approval.
7. Keep an audit trail and allow CSV export.

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy

You can deploy on Streamlit Community Cloud by connecting this public GitHub repository and selecting `app.py` as the main file.

## Important prototype limitations

- Vendor names, prices, delivery times and ratings are illustrative sample data, not real quotes.
- Request parsing currently uses transparent rules, not a connected LLM.
- Budget and approval rules are demo assumptions, not legal or financial advice.
- No real purchase, payment, email, or vendor integration is performed.
- Human approval is required for high-value or over-budget requests.

## Demo scenario

Enter: `We need 20 laptops for new engineering employees.`  
Set a budget such as ₹11,00,000. Review vendor comparison, then approve in the Approval dashboard to generate a demo PO number.
