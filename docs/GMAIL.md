# Gmail review

Enable the Gmail API in your Google project and create a Desktop OAuth client. Set JARVIS_GMAIL_CLIENT_ID and JARVIS_GMAIL_CLIENT_SECRET in the ignored .env and restart. Open http://127.0.0.1:5173 or the packaged app at http://127.0.0.1:18080. Use **Connect Gmail** from the draft review and sign in to the intended account.

The server issues a three-minute state and PKCE verifier. The callback page removes the query and passes the authorization response to the review tab through a same-origin BroadcastChannel. The backend consumes state once and holds the send-only access token in RAM. Reconnect after expiry or restart. JARVIS_GMAIL_ACCESS_TOKEN can supply a short-lived token instead.

Review one recipient, the subject and body. An edit clears approval. Check approval and press **Send email** to issue and consume a five-minute ID for those exact fields. A fresh approval can send another copy. If a connection fails after submission, check Gmail Sent before trying again. Keep the form open until finished.

See [Google desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app) and [Gmail sending](https://developers.google.com/workspace/gmail/api/guides/sending).

## Local provider integration check

`GmailLocalProviderIntegrationTest` exercises `/connect`, `/callback`, approval, and `/send` through the backend HTTP handlers. Its OAuth token exchange and Gmail send endpoint are served by an in-process HTTP mock bound to `127.0.0.1` on an ephemeral port. The test asserts the PKCE exchange fields, bearer token, encoded message, and one-use approval. It does not contact Google or send a real email. Production OAuth and Gmail endpoints remain fixed to Google's hosts; the local base URL is available only through package-private constructors used by tests.

Run it from `backend` with `mvn -Dtest=GmailLocalProviderIntegrationTest test`.
