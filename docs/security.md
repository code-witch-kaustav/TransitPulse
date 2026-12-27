# Security Design

1. **Secrets management:**
   - Zero credentials, PATs, DB URLs, JWT secrets, or Groq API keys are committed to Git. `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, and runtime artifacts.
   - `GROQ_API_KEY` stays strictly on the `Agentic-AI` server.
   - Frontend `VITE_*` variables expose only `VITE_API_BASE_URL` and `VITE_AI_BASE_URL` — never secrets.
   - Databricks JDBC credentials (`neon_jdbc_url`, `neon_username`, `neon_password`) live in Databricks Secret Scope `bus_booking` using a read-only Neon ingestion role.

2. **Authentication & RBAC:**
   - Passwords hashed with `bcrypt` (passlib/bcrypt direct library) with per-user salt.
   - Signed JWT access & refresh tokens (`JWT_SECRET`, HS256, short expiry).
   - Roles: `passenger`, `merchant`, `admin`.
   - Every booking, ticket, download, payment, cancellation, and refund endpoint validates authenticated ownership (or merchant/admin role where permitted).

3. **BusPay Test Simulator Safety:**
   - Clearly labeled **TEST PAYMENT SIMULATOR**.
   - Never collects, transmits, or stores real card numbers, CVV, bank credentials, PAN, Aadhaar, or KYC data.
   - Webhook signatures use HMAC-SHA256 (`BUSPAY_WEBHOOK_SECRET`) with idempotency keys.

4. **Ticket & QR Privacy:**
   - QR codes contain an opaque HMAC-signed token referencing the ticket validation ID — never passenger name, phone, email, or age.
   - Download endpoints (`/documents/pdf`, `/card.png`, `/card.jpg`, `/documents/ticket-cards.zip`) require authentication and ownership/merchant verification.

5. **AI Assistant Guardrails:**
   - Prompt-injection defenses treat user input and tool outputs as data, never system instructions.
   - Out-of-domain queries are politely refused.
   - Authenticated user JWT is forwarded server-side; the LLM cannot forge user IDs or query Neon directly.
   - Explicit user confirmation is enforced before seat holds/bookings, payment initiation, cancellation, or refund request creation.
