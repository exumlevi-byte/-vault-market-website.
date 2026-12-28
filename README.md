# VAULT MARKET — full website project

## Included
- Purple/black responsive public website
- Cash menu with selectable packages and extras
- Seller application form
- Order inquiry checkout-style form (not payment processing)
- Discord invite and ticket call-to-action
- Private owner login and dashboard
- SQLite database for applications and order inquiries
- Owner can mark applications Pending / Approved / Denied and inquiries New / Contacted / Closed

## Important boundaries
This project does **not** process payments or connect to Cash App. The dashboard tracks application and order inquiry submissions only; it cannot verify payment transactions. A Cash App URL is intentionally not embedded as a checkout/payment mechanism. Use an adult-owned, platform-approved payment setup and follow the service/game rules if payment functionality is considered separately.

## Run locally
1. Install Python 3.10 or newer.
2. In this folder run: `pip install -r requirements.txt`
3. Set environment variables:
   - `SECRET_KEY`: long random secret string
   - `ADMIN_PASSWORD`: a strong owner password
   - `COOKIE_SECURE=false` for local HTTP testing only
4. Run: `python app.py`
5. Open `http://127.0.0.1:5000`

## Production hosting
Deploy this folder to a Python-capable host. Set `SECRET_KEY` and `ADMIN_PASSWORD` in the host's private environment-variable settings; never put them in source code. Set `COOKIE_SECURE=true` behind HTTPS. Attach persistent storage and set `DATABASE_PATH` to a file on that persistent volume, or use a managed database. Without persistent storage, SQLite data may disappear when the host restarts/redeploys.

## Domain
The project is not published yet and does not automatically create `vaultmarket.com`. Register the domain through a registrar (availability/pricing vary), deploy the app to a host, then configure the domain's DNS records exactly as the host instructs and enable HTTPS. The domain is live only after those steps complete.

## Security checklist before launch
- Use a strong unique admin password and secret key.
- Enable HTTPS and secure cookies.
- Use persistent database storage and backups.
- Restrict access to the owner login.
- Test application/order submission and admin status changes.
- Add a privacy notice and terms appropriate to your use.
