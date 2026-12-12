// Executable reference model of CirclePost route assignment (informative).
// Not an implementation: every assigned /v1 route fails closed with 501, so
// design suites can exercise unassigned-route negatives (CP-0001, CP-DR-001)
// without storage, credentials or a platform.
function problem(status: number, code: string, title: string): Response {
  return new Response(JSON.stringify({ type: "about:blank", title, status, code }), {
    status,
    headers: { "content-type": "application/problem+json", "cache-control": "no-store" },
  });
}

const UNASSIGNED_DESCENDANTS = ["receipts","delivery-receipts","read-receipts","endpoint-receipts","acknowledgements","acks","cursors","read-markers"];

export default {
  async fetch(request: Request, _env?: unknown): Promise<Response> {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/healthz") {
      return Response.json({ service: "CirclePost Protocol", implementation: "reference route model", status: "not-conformant" });
    }
    // Welcome delivery is not a route: 404 before any Circle or key lookup, body unread.
    if (/^\/v1\/circles\/[^/]+\/welcomes\/?$/.test(url.pathname)) {
      return problem(404, "circlepost.resource_not_found", "Resource not found.");
    }
    // Receipt and shared-cursor path families are unassigned.
    const s = url.pathname.split("/");
    if (s[1] === "v1" && s[2] === "circles" && s[3] && s.slice(4).some(x => UNASSIGNED_DESCENDANTS.includes(x))) {
      return problem(404, "circlepost.resource_not_found", "Resource not found.");
    }
    if (url.pathname === "/v1" || url.pathname.startsWith("/v1/")) {
      return problem(501, "circlepost.reference_model_incomplete", "The reference route model does not implement operations; it fails closed.");
    }
    return problem(404, "circlepost.route_not_found", "Route not found.");
  },
};
