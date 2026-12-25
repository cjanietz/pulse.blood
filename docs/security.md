# Reference host threat model

The application trusts its local storage directory, authenticated
identity provider, operator and dedicated TLS proxy. Browsers, query
strings, form fields, forwarding headers and mount identifiers are
untrusted. A compromised server, proxy, origin script or database
administrator is outside this model. Use separate private directories
and keys for deployments with different trust boundaries.

## Before routing traffic

- Run the production profile with a canonical lower-case HTTPS origin.
  The example supports DNS host labels and an optional nondefault port.
  Disable demo login. Supply independent high-entropy signing and proxy
  secrets of at least 32 bytes. Keep them out of source, logs and URLs.
- Bind the application to loopback. Restrict upstream access to the
  designated terminator. Strip all inbound Pulse-Proxy and forwarding
  headers, then set the private Pulse-Proxy credential. Never expose
  the credential in client responses. The application ignores forwarded
  host and scheme and compares Origin to its configured value.
- Rebuild with the reviewed asset digests in the
  [manifest](../examples/durable/manifest.blood.example). Startup
  checks the exact runtime and stylesheet bytes before binding.
  Deploy the binary and both assets together.
- Verify [session issuance](sessions.md) and authorization at every
  protected boundary. Require a signed CSRF proof, a matching live
  mount and the signed operation token. A request identifier is for
  correlation only. Use fixed application routes and canonical local
  redirects. Never use a supplied URL as a redirect destination.
- Preserve private no-store, nosniff, same-origin script and form
  restrictions and frame-ancestors none through the proxy. Use checked
  HTML builders for text and attributes. The browser checks the
  envelope, target, revision and markup before installing a root.
  Keep scripts external and avoid untrusted raw HTML.
- Disable access logs that include raw URLs, headers, bodies, frame
  data or rendered pages. Inspect only [aggregate signals](observability.md).

## Evidence

The [production fixture](../tests/storage/production.py) rejects insecure
configuration, a forged proxy header, a foreign Origin, an invalid CSRF
proof and a modified asset. It tests a real loopback TLS connection
with a disposable self-signed certificate. The fixture client accepts
that certificate for this test alone. Use a valid verified certificate
in deployment. The same suite checks private corrective documents,
escaped script text and stream headers. The [HTTP tests](../tests/http/native.py)
cover duplicate fields, destinations and direct request failures.
The [browser tests](../tests/http/browser_cases.py) inject malformed
frames and incompatible builds. These tests cover the reference
configuration and do not constitute an independent security audit.
