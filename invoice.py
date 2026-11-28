def make_invoice_html(row):
    invoice_no = f"INV-{int(row['id']):04d}"   # makes the number look like INV-0007
    return f"""<div style="font-family: Arial; max-width: 600px; margin: auto; border: 2px solid #333; padding: 24px; color: #000; background: #fff;">
<h2 style="text-align:center; margin:0;">🚗 Vehicle Service & Maintenance System</h2>
<p style="text-align:center; margin:4px 0 16px 0;">Service Invoice</p>
<hr>
<p><b>Invoice No:</b> {invoice_no}<br>
<b>Date:</b> {row['service_date']}<br>
<b>Customer:</b> {row['owner']}</p>
<p><b>Vehicle:</b> {row['make']} {row['model']} ({row['plate_number']})</p>
<table style="width:100%; border-collapse: collapse;" border="1" cellpadding="8">
<tr style="background:#eee;"><th align="left">Description</th><th align="right">Amount (Rs)</th></tr>
<tr><td>{row['service_type']}</td><td align="right">{row['cost']:,.0f}</td></tr>
<tr><td align="right"><b>Total</b></td><td align="right"><b>{row['cost']:,.0f}</b></td></tr>
</table>
<p><b>Next service due:</b> {row['next_service_date']}</p>
<p style="text-align:center; margin-top:24px;">Thank you for choosing us!</p>
</div>"""