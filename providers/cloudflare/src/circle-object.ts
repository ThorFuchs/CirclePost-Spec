/**
 * Design scaffold for one SQLite-backed Durable Object per Circle.
 *
 * No private operation is enabled until CDA authentication (OI-01),
 * formation binding (OI-02), and the corresponding conformance tests
 * have been implemented. This class intentionally fails closed.
 */
export interface CircleObjectEnv {}

export class CircleDurableObject {
  constructor(
    private readonly state: DurableObjectState,
    private readonly _env: CircleObjectEnv,
  ) {}

  async fetch(_request: Request): Promise<Response> {
    return new Response(
      JSON.stringify({
        type: "about:blank",
        title: "Circle Durable Object scaffold is not operational",
        status: 501,
        code: "cda.reference_provider_incomplete",
      }),
      {
        status: 501,
        headers: { "content-type": "application/problem+json", "cache-control": "no-store" },
      },
    );
  }
}
