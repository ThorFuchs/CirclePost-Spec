import { DeliveryStore } from "./delivery-store.mjs";

/**
 * I01-C02 native SQLite Durable Object.
 * Schema initialization is atomic and version-pinned under the constructor
 * concurrency barrier. Private HTTP operations remain fail-closed until
 * C03/C04 actual authentication and execution/clock qualification are admitted.
 */
export interface CircleObjectEnv {}

export class CircleDurableObject {
  private readonly store: DeliveryStore;
  private readonly ready: Promise<void>;

  constructor(state: DurableObjectState, _env: CircleObjectEnv) {
    this.store = new DeliveryStore(state.storage);
    this.ready = typeof state.blockConcurrencyWhile === "function"
      ? state.blockConcurrencyWhile(async () => this.store.initialize())
      : Promise.resolve();
  }

  async fetch(_request: Request): Promise<Response> {
    await this.ready;
    return new Response(
      JSON.stringify({
        type: "about:blank",
        title: "CDA authenticated operations are not yet enabled",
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
